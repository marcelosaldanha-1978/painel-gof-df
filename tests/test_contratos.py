# -*- coding: utf-8 -*-
"""Testes do bloco contratos (motor/gof_contratos.py) com registros FICTÍCIOS do Compras.gov.br e do PNCP, sem pessoa."""
import datetime as dt
import json

import gof_config as cfg
import gof_contratos as C
import gof_http as cap
import pytest
import recalculo_independente as ri

HOJE = dt.date(2026, 12, 24)
BASE = "2026-12-09"
CNPJ = "00000000000100"
SEM = {"fora": {}, "a_conferir": {}, "liberados": {}}


def linha(numero, fim, ug="160285", ni=CNPJ, valor=1000.0, forn="EMPRESA FICTICIA LTDA", objeto="AQUISICAO FICTICIA", **k):
    """Registro do Compras.gov.br (dados abertos, modulo-contratos)."""
    r = {"codigoUnidadeGestora": ug, "codigoUnidadeGestoraOrigemContrato": ug, "receitaDespesa": "D", "numeroContrato": numero,
         "nomeTipo": "Contrato", "nomeCategoria": "Compras", "nomeModalidadeCompra": "Pregão", "idCompra": "16028505000012026",
         "niFornecedor": ni, "nomeRazaoSocialFornecedor": forn, "objeto": objeto,
         "dataVigenciaInicial": "2026-01-01T00:00:00", "dataVigenciaFinal": fim and fim + "T00:00:00", "valorGlobal": valor,
         "dataHoraInclusao": "2026-12-15T10:00:00", "numeroControlePncpContrato": None, "numeroControlePncpCompra": None,
         "contratoExcluido": False}
    return dict(r, **k)


def antigo(numero, fim, valor=1000.0, natureza="escopo", **k):
    """Contrato da base congelada (última leitura pública do Contratos.gov.br)."""
    c = {"numero": numero, "tipo": "Contrato", "objeto": "OBJETO", "vigencia_inicio": "2026-01-01", "vigencia_fim": fim,
         "dias_para_vencer": 1, "faixa": "até 90 dias", "valor_global_teto": valor, "situacao_api": "Ativo", "id_api": 1,
         "fornecedor": "EMPRESA FICTICIA LTDA", "documento": "00.000.000/0001-00",
         "responsaveis": [{"papel": "Gestor", "nome": "Fulano de Tal", "subst": [], "bi": ""}], "alertas_resp": [],
         "vigencia": {"lei": "Lei 14.133/21", "lei_como": "amparo: art. 75, II", "inicio": "01/01/2026", "meses_total": 12,
                      "meses_corridos": 11, "termo": "contrato original", "natureza": natureza}}
    return dict(c, **k)


def base(por_ug):
    return {"data_coleta": BASE, "por_omds": [
        {"omds": o["chave"], "rotulo": o["rotulo"], "ug": o["ug160"], "indisponivel": False,
         "contratos": por_ug.get(o["ug160"], [])} for o in cfg.omds()]}


def montar(por_ug, compras, termos=None, origem=None, exc=None, hoje=HOJE, config=None, anterior=None):
    """`compras`: {ug160: linhas} ou uma exceção; `termos`: {controle: [termos]}."""
    def ler(ug160, ug167, quando):
        r = compras.get(ug160, [])
        if isinstance(r, Exception):
            raise r
        return r
    pncp = C.Pncp(termos=lambda c: (termos or {}).get(c, []), origem=lambda c, q: origem or ("2026-12-10", ""))
    return C.montar(hoje, base(por_ug), ler=ler, pncp=pncp, exc=dict(SEM, **(exc or {})), config=config, anterior=anterior)


def agr(r):
    return next(o for o in r["por_omds"] if o["ug"] == "160285")


CTL = "00394452000103-2-000007/2026"


def termo(fim, numero="00002/2026", tipo="Termo Aditivo", assinado="2026-12-20", valor=1000.0):
    return {"tipoTermoContratoNome": tipo, "numeroTermoContrato": numero, "dataAssinatura": assinado,
            "dataVigenciaFim": fim, "valorGlobal": valor}


# ---------------------------------------------------------------- prazo
def test_mesmo_prazo_segue_sem_nota_e_com_responsaveis_datados():
    o = agr(montar({"160285": [antigo("1/2026", "2027-03-01")]}, {"160285": [linha("1/2026", "2027-03-01")]}))
    c = o["contratos"][0]
    assert c["notas"] == [] and c["marcas"] == [] and c["resp_data"] == BASE and c["responsaveis"][0]["nome"] == "Fulano de Tal"
    assert c["dias_para_vencer"] == 67 and o["vencem_90"] == 1


def test_compras_com_prazo_maior_atualiza_e_diz_a_origem():
    c = agr(montar({"160285": [antigo("1/2026", "2026-12-24")]}, {"160285": [linha("1/2026", "2027-12-23")]}))["contratos"][0]
    assert c["vigencia_fim"] == "2027-12-23" and "de 24/12/2026 para 23/12/2027" in c["notas"][0]
    assert c["marcas"] == [["prazo atualizado", ""]] and "sem o número do termo" in c["vigencia"]["termo"]
    assert c["vigencia"]["meses_total"] == 24


def test_compras_com_prazo_menor_mantem_o_da_base_e_avisa():
    c = agr(montar({"160285": [antigo("1/2026", "2027-05-31")]}, {"160285": [linha("1/2026", "2026-05-31")]}))["contratos"][0]
    assert c["vigencia_fim"] == "2027-05-31" and c["marcas"] == [["prazo divergente", "orange"]]
    assert "31/05/2026" in c["notas"][0] and "09/12/2026" in c["notas"][0]


def test_termo_do_pncp_prorroga_antes_do_compras():
    r = montar({"160285": [antigo("1/2026", "2027-01-05")]},
               {"160285": [linha("1/2026", "2027-01-05", numeroControlePncpContrato=CTL)]},
               termos={CTL: [termo("2027-01-05", "00001/2026", "Termo de Apostilamento", "2026-09-15"), termo("2027-05-10")]})
    c = agr(r)["contratos"][0]
    assert c["vigencia_fim"] == "2027-05-10" and c["vigencia"]["termo"] == "TA 00002/2026, de 20/12/2026"
    assert "PNCP" in c["notas"][0] and c["marcas"] == [["prazo atualizado", ""]]


def test_prazo_vencido_sai_das_contagens_sem_baixa():
    o = agr(montar({"160285": [antigo("1/2026", "2026-12-23"), antigo("2/2026", "2026-12-24")]},
                   {"160285": [linha("1/2026", "2026-12-23"), linha("2/2026", "2026-12-24")]}))
    assert [c["numero"] for c in o["contratos"]] == ["2/2026"] and o["quantidade"] == 1 and o["vencem_90"] == 1
    assert o["a_conferir"][0]["numero"] == "1/2026" and "sem prorrogação nem encerramento" in o["a_conferir"][0]["motivo"]


def test_encerrado_com_prova_sai_e_fica_registrado():
    o = agr(montar({"160285": [antigo("1/2026", "2027-12-13")]}, {"160285": [linha("1/2026", "2027-12-13")]},
                   exc={"fora": {"160285:1/2026": {"prova": "ficha «Encerrado»"}}}))
    assert o["contratos"] == [] and o["a_conferir"] == [] and o["fora"] == [{"numero": "1/2026", "prova": "ficha «Encerrado»"}]


def test_rescisao_no_pncp_vai_para_a_conferir():
    r = montar({"160285": [antigo("1/2026", "2027-01-05")]},
               {"160285": [linha("1/2026", "2027-01-05", numeroControlePncpContrato=CTL)]},
               termos={CTL: [termo(None, tipo="Termo de Rescisão")]})
    assert "rescisão de 20/12/2026" in agr(r)["a_conferir"][0]["motivo"]


def test_divergencia_apontada_por_outra_fonte_retem_contrato_antigo():
    o = agr(montar({"160285": [antigo("1/2026", "2027-03-01")]}, {"160285": [linha("1/2026", "2027-03-01")]},
                   exc={"a_conferir": {"160285:1/2026": "extrato no DOU com outro prazo"}}))
    assert o["contratos"] == [] and o["a_conferir"][0]["motivo"] == "extrato no DOU com outro prazo"


# ---------------------------------------------------------------- valor
def test_valor_diferente_mantem_a_base_salvo_termo_do_pncp():
    b, li = {"160285": [antigo("1/2026", "2027-12-01")]}, linha("1/2026", "2027-12-01", valor=1500.5, numeroControlePncpContrato=CTL)
    c = agr(montar(b, {"160285": [li]}))["contratos"][0]
    assert c["valor_global_teto"] == 1000.0 and "R$ 1.500,50" in c["notas"][0] and c["marcas"][0][0] == "valor divergente"
    c = agr(montar(b, {"160285": [li]}, termos={CTL: [termo(None, valor=1500.5)]}))["contratos"][0]
    assert c["valor_global_teto"] == 1500.5 and "de R$ 1.000,00 para R$ 1.500,50" in c["notas"][0]


# ---------------------------------------------------------------- contratos novos
def test_novo_entra_com_o_que_a_fonte_diz_e_sem_acusar_falta_de_fiscal():
    r = montar({}, {"160285": [linha("9/2026", "2027-12-11", numeroControlePncpContrato=CTL)]},
               origem=("2026-12-11", "LEI 14.133/2021 - Artigo: 75 - Inciso: II"))
    c = agr(r)["contratos"][0]
    assert c["marcas"] == [["novo", ""]] and "15/12/2026" in c["notas"][0]
    assert c["vigencia"]["lei"] == "Lei 14.133/21" and c["vigencia"]["presumida"] is True
    assert "responsaveis" not in c and "alertas_resp" not in c and "sem consulta pública" in c["resp_nota"]


def test_novo_que_ja_existia_e_a_base_nao_trazia_fica_a_conferir():
    o = agr(montar({}, {"160285": [linha("9/2022", "2027-07-21", dataHoraInclusao="2022-07-21T13:00:00")]}))
    assert o["contratos"] == [] and "ausente da leitura" in o["a_conferir"][0]["motivo"]


def test_servico_continuo_do_mesmo_fornecedor_e_sobreposicao_a_conferir_ate_ser_liberado():
    b = {"160285": [antigo("2/2022", "2027-01-04", natureza="serviço contínuo")]}
    li = [linha("2/2022", "2027-01-04"), linha("40/2026", "2027-11-26", objeto="SERVICO CONTINUADO DE LIMPEZA",
                                               nomeCategoria="Serviços", dataVigenciaInicial="2026-11-26T00:00:00")]
    o = agr(montar(b, {"160285": li}))
    assert [c["numero"] for c in o["contratos"]] == ["2/2022"] and "2/2022" in o["a_conferir"][0]["motivo"]
    o = agr(montar(b, {"160285": li}, exc={"liberados": {"160285:40/2026": "conferido"}}))
    assert o["quantidade"] == 2 and o["a_conferir"] == []


def test_fora_do_escopo_receita_excluido_vencido_sem_data_e_outra_gestora():
    li = [linha("1/2026", "2027-06-01", receitaDespesa="R"), linha("2/2026", "2027-06-01", contratoExcluido=True),
          linha("3/2026", "2026-12-23"), linha("4/2026", None), linha("5/2026", "2027-06-01", ug="160291")]
    o = agr(montar({}, {"160285": li}))
    assert o["contratos"] == [] and o["a_conferir"] == []


def test_linhas_repetidas_origem_160_e_167_contam_uma_vez():
    li = [linha("1/2026", "2027-06-01"), linha("1/2026", "2027-06-01", codigoUnidadeGestoraOrigemContrato="167285")]
    assert agr(montar({}, {"160285": li}))["quantidade"] == 1


# ---------------------------------------------------------------- falhas da fonte
def _dez(fim="2027-06-01"):
    return [antigo("%d/2026" % i, fim) for i in range(10)]


def test_ate_vinte_por_cento_ausente_mantem_com_nota_acima_disso_e_falha():
    li = [linha("%d/2026" % i, "2027-06-01") for i in range(10)]
    o = agr(montar({"160285": _dez()}, {"160285": li[:8]}))
    assert o["quantidade"] == 10 and sum("Não localizado" in "".join(c["notas"]) for c in o["contratos"]) == 2
    r = montar({"160285": _dez()}, {"160285": li[:7]})
    assert agr(r)["coleta"] == BASE and agr(r)["quantidade"] == 10 and "não respondeu" in r["ressalvas"][0]


def test_falha_numa_omds_mantem_a_montagem_anterior_recontada():
    b = {"160285": [antigo("1/2026", "2026-12-24"), antigo("2/2026", "2027-06-01")]}
    ok = montar(b, {"160285": [linha("1/2026", "2026-12-24"), linha("2/2026", "2027-06-01")]})
    d25 = montar(b, {"160285": RuntimeError("HTTP 503")}, anterior=ok, hoje=dt.date(2026, 12, 25))
    o = agr(d25)
    assert o["coleta"] == "2026-12-24" and o["quantidade"] == 1 and o["contratos"][0]["dias_para_vencer"] == 158
    assert o["a_conferir"][0]["numero"] == "1/2026" and d25["data_coleta"] == "2026-12-25" and len(d25["ressalvas"]) == 1
    assert ri.conferir_v24({"contratos": d25}) == []
    d26 = montar(b, {"160285": RuntimeError("HTTP 503")}, anterior=d25, hoje=dt.date(2026, 12, 26))
    assert agr(d26)["coleta"] == "2026-12-24" and len(agr(d26)["a_conferir"]) == 1


def test_falha_em_todas_nao_apresenta_data_de_hoje():
    fora = {o["ug160"]: RuntimeError("fora") for o in cfg.omds()}
    r = montar({"160285": _dez()}, fora)
    assert r["data_coleta"] == BASE and r["lidas"] == 0 and agr(r)["quantidade"] == 10


def test_main_grava_a_carteira_recontada_e_sai_com_2_quando_tudo_falha(tmp_path, monkeypatch):
    def cai(*a, **k):
        raise RuntimeError("fora")
    monkeypatch.setattr(cap, "http", cai)
    b, s = tmp_path / "base.json", tmp_path / "contratos.json"
    b.write_text(json.dumps(base({"160285": _dez()})), encoding="utf-8")
    assert C.main(["--base", str(b), "--saida", str(s), "--hoje", "2026-12-24"]) == 2
    r = json.loads(s.read_text(encoding="utf-8"))
    assert r["data_coleta"] == BASE and "lidas" not in r and agr(r)["quantidade"] == 10


def test_pncp_sem_resposta_vira_ressalva_e_nao_derruba():
    def cai(c):
        raise RuntimeError("tempo esgotado")
    r = C.montar(HOJE, base({"160285": [antigo("1/2026", "2027-01-05")]}), exc=SEM, pncp=C.Pncp(termos=cai),
                 ler=lambda a, b, h: [linha("1/2026", "2027-01-05", numeroControlePncpContrato=CTL)] if a == "160285" else [])
    assert agr(r)["quantidade"] == 1 and "PNCP: 1 consulta(s)" in r["ressalvas"][0]


def test_ler_compras_pagina_consulta_origem_167_e_recusa_total_que_nao_fecha(monkeypatch):
    urls = []

    def http(url, **k):
        urls.append(url)
        p = 2 if "pagina=2&" in url else 1
        if "OrigemContrato=167285" not in url:
            return {"resultado": [], "totalRegistros": 0, "totalPaginas": 0}
        return {"resultado": [linha("%d/2026" % p, "2027-01-01")], "totalRegistros": 2, "totalPaginas": 2}
    monkeypatch.setattr(cap, "http", http)
    assert [r["numeroContrato"] for r in C.ler_compras("160285", "167285", HOJE)] == ["1/2026", "2/2026"]
    assert len(urls) == 4 and all("codigoOrgao=52121" in u for u in urls)
    monkeypatch.setattr(cap, "http", lambda url, **k: {"resultado": [linha("1/2026", "2027-01-01")], "totalRegistros": 2,
                                                       "totalPaginas": 1})
    with pytest.raises(ValueError, match="informou 2"):
        C.ler_compras("160285", "167285", HOJE)


# ---------------------------------------------------------------- publicação
def test_sem_favorecido_nada_de_pessoa_nem_de_fornecedor(sem_favorecido):
    b = {"160285": [antigo("1/2026", "2027-06-01"), antigo("2/2026", "2026-12-20")]}
    li = [linha("1/2026", "2027-06-01"), linha("2/2026", "2026-12-20"),
          linha("3/2026", "2027-06-01", objeto="SERVICO, CNPJ 00.000.000/0001-91")]
    r = montar(b, {"160285": li})
    s = json.dumps(r, ensure_ascii=False)
    assert "EMPRESA FICTICIA" not in s and "0001-" not in s and "Fulano" not in s
    assert ri.conferir_v24({"contratos": r}) == []


def test_recalculo_acusa_vencido_entre_os_vigentes_e_repetido():
    r = montar({"160285": [antigo("1/2026", "2027-06-01"), antigo("2/2026", "2026-12-20")]},
               {"160285": [linha("1/2026", "2027-06-01"), linha("2/2026", "2026-12-20")]})
    assert ri.conferir_v24({"contratos": r}) == []
    o = agr(r)
    o["a_conferir"].append(o["contratos"][0])
    assert any("a conferir repetido" in f for f in ri.conferir_v24({"contratos": r}))


def test_faixas_e_amparo_do_pncp():
    assert [C.faixa(d) for d in (90, 91, 180, 181, 365, 366)] == [
        "até 90 dias", "91 a 180 dias", "91 a 180 dias", "181 a 365 dias", "181 a 365 dias", "mais de 365 dias"]
    assert C.amparo_pncp("Lei 14.133/2021, Art. 75, IV, f") == "LEI 14.133/2021 - Artigo: 75 - Inciso: IV - Alinea: F"
    assert C.amparo_pncp("Lei 14.133/2021, Art. 74, caput") == "LEI 14.133/2021 - Artigo: 74"
    assert C.amparo_pncp(None) == ""


def test_a_api_antiga_saiu_do_motor():
    from pathlib import Path
    for p in (Path(C.__file__).parent).glob("gof_*.py"):
        assert "contratos.comprasnet.gov.br/api" not in p.read_text(encoding="utf-8"), p.name


def test_base_congelada_e_excecoes_do_repositorio():
    b = json.loads(C.BASE.read_text(encoding="utf-8"))
    assert b["data_coleta"] == BASE and sum(len(o["contratos"]) for o in b["por_omds"]) == 129
    e = C.excecoes()
    assert all(x["prova"] for x in e["fora"].values()) and not set(e["fora"]) & set(e["a_conferir"])
