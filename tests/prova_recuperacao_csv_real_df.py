"""Coleta pública real e recuperação da projeção mínima; nunca publica."""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from playwright.sync_api import TimeoutError as BrowserTimeout, sync_playwright
from contingencia_df_previa import montar, numero
from prova_csv_contratos_df import BASE, exportar

UGS = ("160336", "160285", "160529")
RUN = os.environ["GITHUB_RUN_ID"]
ROOT = Path(os.environ["RUNNER_TEMP"]) / "gof-df-real"
ARQ = ROOT / "estado.json"


def serial(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False).encode("utf-8")


def gravar(path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(serial(x))
    tmp.replace(path)


def coletar(base):
    dados, res = {}, {}
    with sync_playwright() as p:
        nav = p.chromium.launch(headless=True)
        for o in base["por_omds"]:
            ug = str(o["ug"])
            for tentativa in (1, 2):
                ctx = nav.new_context(accept_downloads=True, locale="pt-BR")
                try:
                    res[ug] = exportar(ctx.new_page(), ug, {numero(x["numero"]) for x in o["contratos"]}, captura=dados)
                    break
                except BrowserTimeout:
                    dados.pop(ug, None)
                    print(json.dumps({"ug": ug, "tentativa": tentativa, "motivo": "tempo_limite_portal"}), flush=True)
                    if tentativa == 2:
                        raise
                finally:
                    ctx.close()
            info = res[ug]
            if info["situacao"] != "csv_integro_no_recorte" or len(dados.get(ug, ())) != info["linhas"]:
                raise RuntimeError(f"Portal não entregou CSV completo para {ug}")
            print(json.dumps({"ug": ug, "linhas_reais": info["linhas"],
                              "referencia_encontrada": info["da_referencia_encontrados"]}), flush=True)
        nav.close()
    return dados, res


def projecao(base, rows, res, hoje):
    prev = montar(base, rows, res, {}, hoje, "http_404_simulado")
    saida = {}
    for original, atual in zip(base["por_omds"], prev["por_omds"], strict=True):
        ug = str(original["ug"])
        assert str(atual["ug"]) == ug
        assert [x["id_api"] for x in original["contratos"]] == [x["id_api"] for x in atual["contratos"]]
        s = atual["confirmacao_csv"]
        if s["situacao"] == "csv_parcial_validado":
            saida[ug] = {"run": RUN, "dia": hoje, "linhas": s["linhas"],
                         "confirmados": s["reconfirmados"],
                         "contratos": [x.get("contingencia") for x in atual["contratos"]]}
    return saida


def main(modo, origem=None):
    base_raw = BASE.read_bytes()
    base = json.loads(base_raw)
    fingerprint = sha256(base_raw).hexdigest()
    assert set(str(o["ug"]) for o in base["por_omds"]) == set(UGS)
    assert sum(len(o["contratos"]) for o in base["por_omds"]) == 129
    hoje = datetime.now(timezone(timedelta(hours=-3))).date().isoformat()
    anterior, antigo = {}, None
    if modo == "restaurar":
        antigo = ARQ.read_bytes()
        a = json.loads(antigo)
        assert RUN != origem and a["run"] == origem and a["base"] == fingerprint and a["esquema"] == 1
        anterior = a["ugs"]
        assert set(anterior) == set(UGS)
        for o in base["por_omds"]:
            ug = str(o["ug"])
            assert anterior[ug]["run"] == origem
            assert len(anterior[ug]["contratos"]) == len(o["contratos"])
    else:
        assert modo == "guardar" and not ARQ.exists()
    rows, status = coletar(base)
    pleno = projecao(base, rows, status, hoje)
    assert set(pleno) == set(UGS) and all(x["confirmados"] > 0 for x in pleno.values())
    if modo == "guardar":
        gravar(ARQ, {"esquema": 1, "run": RUN, "base": fingerprint, "ugs": pleno})
        assert BASE.read_bytes() == base_raw
        return
    afetada = "160285"
    truncado = {**rows, afetada: rows[afetada][:-1]}
    novas = projecao(base, truncado, status, hoje)
    assert set(novas) == set(UGS) - {afetada}
    final = {**anterior, **novas}
    assert serial(final[afetada]) == serial(anterior[afetada])
    assert all(final[ug] == pleno[ug] and final[ug]["run"] == RUN for ug in UGS if ug != afetada)
    assert sum(len(d["contratos"]) for d in final.values()) == 129
    ids = [x["id_api"] for o in base["por_omds"] for x in o["contratos"]]
    assert None not in ids and len(set(ids)) == 129
    assert BASE.read_bytes() == base_raw and ARQ.read_bytes() == antigo
    gravar(ROOT / "resultado.json", {"esquema": 1, "run": RUN, "base": fingerprint, "ugs": final})
    print(json.dumps({"teste": "restauracao_csv_real_truncado", "origem": origem, "run": RUN,
                      "preservada": afetada, "atualizadas": sorted(novas), "contratos_preservados": 129,
                      "sem_publicacao": True}), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
