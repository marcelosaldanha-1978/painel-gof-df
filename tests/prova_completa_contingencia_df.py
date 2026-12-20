"""Rodada no Actions: coleta real, API principal 404 simulada, HTML temporário."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

from contingencia_df_previa import montar, numero, decimal_centavos
from descoberta_csv_df import coletar_pncp, identificar
from prova_csv_contratos_df import BASE, EXPECTED, exportar

# Lote revisado com o usuário. Não autoriza novas inclusões fora da prova.
REGISTROS = (
    ("160336", "00003/2026", "00394452000103", 2026, 10552, "incluir", "Serviços de engenharia"),
    ("160285", "00043/2026", "00394452000103", 2026, 10443, "incluir", "Manutenção de refrigeração"),
    ("160285", "00044/2026", "00394452000103", 2026, 10442, "incluir", "Confecção de busto em bronze"),
    ("160285", "00040/2025", "21744847000150", 2025, 1692, "indeterminado", "Abastecimento de água e esgotamento"),
    ("160529", "00040/2026", "00394452000103", 2026, 10701, "sobreposicao", "Abastecimento de água e esgotamento"),
)


def consultar_evidencias():
    out = {}
    for ug, contrato, orgao, ano, seq, tratamento, rotulo in REGISTROS:
        url = f"https://pncp.gov.br/api/pncp/v1/orgaos/{orgao}/contratos/{ano}/{seq}"
        try:
            with urlopen(url, timeout=12) as resp:
                a = json.load(resp)
            id_esperado = f"{orgao}-2-{seq:06d}/{ano}"
            n_api = f"{a['numeroContratoEmpenho']}/{a['anoContrato']}"
            if (numero(n_api) != numero(contrato) or a["unidadeOrgao"]["codigoUnidade"] != ug
                    or a["numeroControlePNCP"] != id_esperado):
                print(f"Evidência fora do recorte: UG {ug}, contrato {contrato}", flush=True)
                continue
            out[(ug, numero(contrato))] = {
                "numero": contrato, "cnpj": a["niFornecedor"], "inicio": a["dataVigenciaInicio"],
                "fim": a["dataVigenciaFim"], "centavos": decimal_centavos(a["valorGlobal"]),
                "id_pncp": id_esperado, "tratamento": tratamento, "rotulo_publico": rotulo,
                "inicio_instrumento": "2021-11-01" if tratamento == "indeterminado" else None,
            }
        except (URLError, OSError, ValueError, KeyError, TypeError) as e:
            print(f"Sem confirmação PNCP na rodada: UG {ug}, contrato {contrato} ({type(e).__name__})", flush=True)
    return out


def main():
    hoje = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date().isoformat()
    base = json.loads(BASE.read_text(encoding="utf-8"))
    indices = {str(o["ug"]): {numero(c["numero"]) for c in o["contratos"]} for o in base["por_omds"]}
    coletas, resultados = {}, {}
    descoberta = '--descoberta' in sys.argv[1:]
    evidencias = {} if descoberta else consultar_evidencias()
    with sync_playwright() as p:
        nav = p.chromium.launch(headless=True)
        for ug in EXPECTED:
            ctx = nav.new_context(locale="pt-BR", accept_downloads=True)
            try:
                status = exportar(ctx.new_page(), ug, indices.get(ug, set()), captura=coletas,
                                  identidade_ampliada=descoberta)
            except Exception as erro:
                status = {"ug": ug, "situacao": "falha_de_coleta_ou_validacao", "erro": type(erro).__name__}
                coletas.pop(ug, None)
            finally:
                ctx.close()
            resultados[ug] = status
            print(json.dumps(status, ensure_ascii=False), flush=True)
        retencoes = {}
        if descoberta:
            for unidade in base["por_omds"]:
                ug = str(unidade["ug"])
                if not coletas.get(ug):
                    continue
                pncp, completo = coletar_pncp(ug, hoje)
                novas, espera = identificar(ug, coletas[ug], pncp, unidade["contratos"], hoje)
                if completo:
                    evidencias.update(novas)
                retencoes.update({(ug, n): m for n, m in espera.items()})
                print(json.dumps({"descoberta_ug": ug, "pncp_recorte_completo": completo,
                                  "elegiveis_sem_lista": len(novas) if completo else 0,
                                  "retidos_por_motivo": {m: list(espera.values()).count(m)
                                                         for m in sorted(set(espera.values()))}}, ensure_ascii=False), flush=True)
        dados = montar(base, coletas, resultados, evidencias, hoje, "http_404_simulado", retencoes=retencoes)
        meta = dados["contingencia_previa"]
        for o in meta["resumo_ugs"]:
            print(json.dumps({"ug": o["ug"], "situacao": o["situacao"], "reconfirmados": o["reconfirmados"],
                              "novos": o["novos"], "pendencias": len(o["pendencias"])}, ensure_ascii=False), flush=True)
        contagens = [len(o["contratos"]) for o in base["por_omds"]]
        print(json.dumps({"base_preservada": sum(contagens), "novos_na_previa": meta["adicoes"],
                          "pendencias": meta["pendencias"], "api_404_simulada": True}, ensure_ascii=False), flush=True)
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            arq = temp / "contratos.json"
            arq.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
            extrato = Path("dados/execucao/ultimo.json")
            if not extrato.exists():
                extrato = Path("tests/dados/extrato_vazio.json")
            saiu = temp / "saida"
            subprocess.run([sys.executable, "motor/gof_painel.py", "--extrato", str(extrato), "--contratos", str(arq),
                            "--saida", str(saiu), "--hoje", hoje], check=True)
            prova = json.loads((saiu / "dados.json").read_text(encoding="utf-8"))["contratos"]
            assert prova == dados
            for anterior, atual in zip(base["por_omds"], prova["por_omds"], strict=True):
                assert anterior["ug"] == atual["ug"]
                a = {str(c["id_api"]) for c in anterior["contratos"] if c["id_api"] is not None}
                b = {str(c["id_api"]) for c in atual["contratos"] if c["id_api"] is not None}
                assert a == b
            ctx = nav.new_context(viewport={"width": 390, "height": 844}, locale="pt-BR", offline=True)
            page = ctx.new_page()
            erros = []
            page.on("pageerror", lambda err: erros.append(str(err)))
            page.goto((saiu / "index.html").as_uri(), wait_until="load", timeout=15000)
            bloco = page.locator("#contratos")
            bloco.get_by_text("PRÉVIA DE CONTINGÊNCIA", exact=False).first.wait_for(timeout=8000)
            texto = bloco.text_content()
            assert "Cobertura 167 não homologada" in texto
            assert "contado nos indicadores" in texto or "prévia preserva a base" in texto
            assert "00002/2022" in texto, "contrato anterior do AGSP desapareceu"
            assert not erros, "Erro JS na prévia"
            if meta["adicoes"]:
                assert "CSV público do Contratos.gov.br + PNCP" in texto
                assert any(c["numero"] in texto for o in prova["por_omds"] for c in o["contratos"] if c.get("id_pncp"))
            rio = bloco.locator("details.ctc").filter(has_text="00040/2025")
            if rio.count():
                assert rio.count() == 1
                assert "Prazo indeterminado" in rio.text_content()
                assert "fora do teto" in rio.text_content()
            if any(q["motivo"] == "sobreposicao_sabesp" for o in meta["resumo_ugs"] for q in o["pendencias"]):
                assert "Sobreposição em revisão: 00040/2026" in texto, "aviso de sobreposição sem número canônico"
            ctx.close()
        nav.close()
    ok = all(resultados[ug].get("situacao") == "csv_integro_no_recorte" for ug in indices)
    print(f"PRÉVIA E2E: renderização conferida, descoberta sem lista={descoberta}, cobertura CSV 160 {'completa' if ok else 'parcial'}, "
          f"{meta['adicoes']} adições sem publicação.", flush=True)
    return 0 if ok and meta["adicoes"] else 2


if __name__ == "__main__":
    sys.exit(main())
