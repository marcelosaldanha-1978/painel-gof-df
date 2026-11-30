"""Lei, termo vigente e tempo de vigência por contrato (opção B de 30/11/2026: só fatos, sem teto)."""
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))
import gof_contratos as C  # noqa: E402
import gof_vigencia as V  # noqa: E402

HOJE = dt.date(2026, 11, 30)


def ctr(**k):
    base = {"id": 1, "receita_despesa": "Despesa", "tipo": "Contrato", "numero": "00006/2020", "objeto": "X",
            "amparo_legal": "", "data_assinatura": "2020-11-17", "vigencia_inicio": "2020-11-17",
            "vigencia_fim": "2028-12-17", "valor_global": "1,00", "situacao": "Ativo"}
    base.update(k)
    return base


def termo(tipo, numero, assin, fim):
    return {"tipo": tipo, "numero": numero, "data_assinatura": assin, "vigencia_fim": fim}


def test_lei_pelo_amparo_pregao_e_data():
    assert V.lei(ctr(amparo_legal="LEI 14.133/2021 - Artigo: 75 - Inciso: IV - Alinea: F"))[:3] == ("14133", "Lei 14.133/21", "amparo: art. 75, IV, f")
    assert V.lei(ctr(amparo_legal="LEI 14.133/2021"))[2] == "amparo cadastrado sem artigo"
    assert V.lei(ctr(amparo_legal="LEI 10.520 / 2002 - Artigo: 1"))[0] == "8666"
    assert V.lei(ctr(amparo_legal="DECRETO 10.024/2019 - Artigo: 1"))[0] == "8666"
    cod, _, como, al = V.lei(ctr())
    assert cod == "8666" and "art. 190" in como and al is None
    cod, _, _, al = V.lei(ctr(data_assinatura="2024-05-01", vigencia_inicio="2024-05-01"))
    assert cod is None and "não cadastrado" in al


def test_alerta_8666_depois_da_revogacao():
    _, _, _, al = V.lei(ctr(amparo_legal="LEI 8.666 / 1993 - Artigo: 25", data_assinatura="2025-12-19"))
    assert al and "19/12/2025" in al


def test_termo_vigente_e_o_ultimo_que_estendeu_o_fim():
    hist = [termo("Contrato", "00006/2020", "2020-11-17", "2023-11-16"),
            termo("Termo Aditivo", "00004/2024", "2024-12-30", "2028-02-17"),
            termo("Termo Aditivo", "00005/2026", "2026-09-23", "2028-12-17"),
            termo("Termo de Apostilamento", "00001/2026", "2026-10-01", "2028-12-17"),  # não estende
            termo("Termo Aditivo", "00006/2026", "2026-11-01", "2027-01-01")]  # marca vigência sem estender
    v = V.enquadrar(ctr(), hist, HOJE)
    assert v["termo"] == "TA 00005/2026, de 23/09/2026"
    assert V.enquadrar(ctr(), [hist[0]], HOJE)["termo"] == "contrato original"
    apost = hist[:1] + [termo("Termo de Apostilamento", "00001/2026", "2026-01-05", "2029-01-01")]
    assert V.enquadrar(ctr(), apost, HOJE)["termo"].startswith("Apostila 00001/2026")


def test_meses():
    v = V.enquadrar(ctr(vigencia_inicio="2012-11-01", vigencia_fim="2027-11-01"), [], HOJE)
    assert v["meses_total"] == 180 and v["meses_corridos"] == 168 and v["inicio"] == "01/11/2012"
    assert V.enquadrar(ctr(vigencia_inicio="2022-01-05", vigencia_fim="2027-01-04"), [], HOJE)["meses_total"] == 60


def test_montar_grava_vigencia_sem_campos_brutos():
    r = C.montar(HOJE, ler=lambda ug: [ctr()], ler_resp=None,
                 ler_hist=lambda i: [termo("Termo Aditivo", "00005/2026", "2026-09-23", "2028-12-17")])
    k = r["por_omds"][0]["contratos"][0]
    assert "_api" not in k and k["vigencia"]["lei"] == "Lei 8.666/93"
    assert k["vigencia"]["termo"].startswith("TA 00005/2026")


def test_historico_falho_nao_derruba():
    def falha(i):
        raise RuntimeError("503")
    r = C.montar(HOJE, ler=lambda ug: [ctr()], ler_resp=None, ler_hist=falha)
    assert r["por_omds"][0]["contratos"][0]["vigencia"]["termo"] == "contrato original"
    assert any("histórico" in x for x in r["ressalvas"])


def test_limite_8666_continuo_estados():
    c = ctr(amparo_legal="LEI 8.666 / 1993 - Artigo: 25", vigencia_inicio="2021-02-04", vigencia_fim="2027-02-03")
    v = V.enquadrar(c, [], HOJE, "continuo")
    assert v["acao"] == "nova" and "excepcional" in v["situacao"] and v["cor"] == "red"
    assert "03/02/2026" in v["limite"] and "03/02/2027" in v["limite"]
    c = ctr(amparo_legal="LEI 8.666 / 1993 - Artigo: 25", vigencia_inicio="2023-12-27", vigencia_fim="2028-12-27")
    v = V.enquadrar(c, [], HOJE, "continuo")  # termina no mesmo dia do início: ainda 60 meses
    assert v["acao"] == "excepcional"
    c = ctr(amparo_legal="LEI 10.520 / 2002 - Artigo: 1", vigencia_inicio="2022-12-29", vigencia_fim="2026-12-28")
    v = V.enquadrar(c, [], HOJE, "continuo")
    assert v["acao"] is None and v["situacao"] == "cabe prorrogação ordinária" and "28/12/2027" in v["limite"]


def test_limite_14133_e_escopo_e_sem_tabela():
    c = ctr(amparo_legal="LEI 14.133/2021", vigencia_inicio="2025-03-27", vigencia_fim="2030-03-27",
            data_assinatura="2025-03-27")
    assert V.enquadrar(c, [], HOJE, "continuo")["limite"] == "10 anos em 26/03/2035"
    v = V.enquadrar(c, [], HOJE, "escopo")
    assert v["acao"] is None and "art. 111" in v["base"]
    v = V.enquadrar(c, [], HOJE, None)
    assert v["natureza"] == "serviço contínuo (presumida)" and v["presumida"] is True
    assert v["limite"] == "10 anos em 26/03/2035" and "rotina semanal" in v["conferir"]


def test_presuncao_pelo_objeto_e_amparo():
    p = V.presumir
    assert p({"objeto": "AQUISIÇÃO DE PEÇAS", "amparo_legal": "LEI 14.133/2021"}) == "escopo"
    assert p({"objeto": "SERVIÇO CONTINUADO DE LIMPEZA", "amparo_legal": "LEI 14.133/2021"}) == "continuo"
    assert p({"objeto": "MANUTENÇÃO DO TELHADO DO PAVILHÃO", "amparo_legal": ""}) == "escopo"
    assert p({"objeto": "MANUTENÇÃO E REPARO DE VIDROS"}) == "continuo"
    assert p({"objeto": "PRODUTOS E SERVIÇOS POR MEIO DE PACOTE"}) == "continuo"
    assert p({"objeto": "FORNECIMENTO DE ÁGUA E ESGOTO", "amparo_legal": "LEI 14.133/2021"}) == "monopolio"
    assert p({"objeto": "FORNECIMENTO DE ÁGUA E ESGOTO", "amparo_legal": "LEI 8.666/1993"}) == "continuo"
    assert p({"objeto": "FORNECIMENTO DE ENERGIA ELÉTRICA",
              "amparo_legal": "LEI 14.133 / 2021 - Artigo: 74 - Inciso: I"}) == "monopolio"
    assert p({"objeto": "FORNECIMENTO DE ENERGIA ELÉTRICA",
              "amparo_legal": "LEI 14.133 / 2021 - Artigo: 75 - Inciso: II"}) == "continuo"
    assert p({"objeto": "ENCOMENDA TECNOLÓGICA",
              "amparo_legal": "LEI 14.133 / 2021 - Artigo: 75 - Inciso: V"}) == "art108"
    assert p({"objeto": "OBJETO SEM MARCA", "categoria": "Compras"}) == "escopo"
    assert p({"objeto": "OBJETO SEM MARCA", "categoria": "Serviços"}) == "continuo"


def test_tabela_cobre_os_contratos_e_so_valores_validos():
    t = V.tabela()
    vals = {x for ug in t["por_ug"].values() for x in ug.values()}
    assert vals <= set(V.NATUREZA) and sum(len(u) for u in t["por_ug"].values()) >= 128


def test_lista_de_contratos_a_classificar(tmp_path):
    import contratos_a_classificar as L  # noqa: PLC0415
    dados = {"por_omds": [{"ug": "160336", "rotulo": "DF", "contratos": [
        {"numero": "1/2026", "objeto": "X", "id_api": 9,
         "vigencia": {"natureza": "escopo (presumida)", "presumida": True, "lei": "Lei 14.133/21"}},
        {"numero": "2/2026", "objeto": "Y", "vigencia": {"natureza": "serviço contínuo"}}]}]}
    p = tmp_path / "c.json"
    p.write_text(json.dumps(dados), encoding="utf-8")
    assert [(x["numero"], x["presumida"]) for x in L.main(p)] == [("1/2026", "escopo")]


def test_regua_unica_de_cor_do_limite():
    ini = dt.date(2021, 1, 1)
    teto = V.mais_meses(ini, 60)
    assert V.limite("8666", "continuo", ini, teto, teto - dt.timedelta(120))["cor"] == "orange"
    assert V.limite("8666", "continuo", ini, teto, teto - dt.timedelta(90))["cor"] == "red"
