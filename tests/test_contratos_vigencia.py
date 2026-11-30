"""Lei, termo vigente e tempo de vigência por contrato (opção B de 30/11/2026: só fatos, sem teto)."""
import datetime as dt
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
    assert V.lei(ctr(amparo_legal="LEI 14.133/2021 - Artigo: 74"))[:3] == ("14133", "Lei 14.133/21", "amparo legal")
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
