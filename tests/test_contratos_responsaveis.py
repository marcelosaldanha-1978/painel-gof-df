"""Responsáveis do contrato (gestor e fiscais), opção C de 30/11/2026: função, nome sem CPF e BI, em ordem decrescente."""
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))
import gof_contratos as C  # noqa: E402

HOJE = dt.date(2026, 11, 30)


def r(funcao, usuario, situacao="Ativo", portaria="BI NR 1, DE 01/01/2026"):
    return {"funcao_id": funcao, "usuario": usuario, "situacao": situacao, "portaria": portaria}


def test_ordem_decrescente_substituto_na_linha_e_sem_cpf():
    L, A = C.responsaveis([
        r("Fiscal Administrativo", "***.111.222-** - CICRANO DA SILVA"),
        r("Gestor Substituto", "***.333.444-** - BELTRANO DOS SANTOS"),
        r("Gestor", "***.555.666-** - FULANO DE TAL"),
        r("Fiscal Técnico", "***.777.888-** - JOAO E MARIA"),
        r("Responsável no Setor Financeiro", "***.999.000-** - APOIO"),
        r("Fiscal Técnico", "***.123.456-** - INATIVO", situacao="Inativo"),
    ])
    assert [x["papel"] for x in L] == ["Gestor", "Fiscal técnico", "Fiscal administrativo"]
    assert L[0]["nome"] == "Fulano de Tal" and L[0]["subst"] == ["Beltrano dos Santos"]
    assert A == []
    txt = json.dumps(L, ensure_ascii=False)
    assert "*" not in txt and not any(ch.isdigit() for ch in txt.replace(L[0]["bi"], "").replace("BI NR 1, DE 01/01/2026", ""))


def test_alertas_sem_fiscal_e_so_substituto():
    _, A = C.responsaveis([r("Gestor", "***.1-** - A B")])
    assert A == ["Sem fiscal ativo"]
    L, A = C.responsaveis([r("Gestor", "x - A B"), r("Fiscal Técnico Substituto", "x - C D")])
    assert A == ["Fiscal só substituto, sem titular"]
    assert L[1]["papel"] == "Fiscal técnico" and L[1]["nome"] is None and L[1]["motivo"] == "sem titular" and L[1]["subst"] == ["C D"]
    L, A = C.responsaveis([])
    assert A == ["Sem gestor nem fiscal cadastrado"]
    assert [(x["papel"], x["falta"], x["motivo"]) for x in L] == [
        ("Gestor", "red", "não cadastrado"), ("Fiscal técnico", "red", "não cadastrado"),
        ("Fiscal administrativo", "grey", "não cadastrado")]


def test_linhas_fixas_fiscal_sem_tipo_ocupa_a_linha_do_tecnico():
    L, _ = C.responsaveis([r("Fiscal", "x - E F")])
    assert [x["papel"] for x in L] == ["Gestor", "Fiscal (tipo não informado)", "Fiscal administrativo"]
    assert L[1]["nome"] == "E F" and L[0]["falta"] == "red" and L[2]["falta"] == "grey"
    L, _ = C.responsaveis([r("Fiscal Técnico", "x - A B"), r("Fiscal", "x - E F"), r("Fiscal Setorial", "x - G H")])
    assert [x["papel"] for x in L] == ["Gestor", "Fiscal técnico", "Fiscal (tipo não informado)",
                                       "Fiscal administrativo", "Fiscal setorial"]


def test_montar_com_ler_resp_e_sem_favorecido_nao_le():
    def ler(ug):
        return [{"id": 7, "numero": "1/2026", "receita_despesa": "Despesa", "vigencia_fim": "2027-01-31",
                 "valor_global": "1.000,00", "objeto": "SERVICO", "fornecedor": {"nome": "EMPRESA", "cnpj_cpf_idgener": "00.000.000/0001-00"}}]
    lidos = []

    def ler_resp(i):
        lidos.append(i)
        return [r("Gestor", "x - A B")]
    base = C.cfg.carregar()
    out = C.montar(HOJE, ler=ler, ler_resp=ler_resp, config=dict(base, dados_pessoais={"favorecido": False}))
    assert lidos == [] and all("responsaveis" not in c for o in out["por_omds"] for c in o["contratos"])
    out = C.montar(HOJE, ler=ler, ler_resp=ler_resp, config=dict(base, dados_pessoais={"favorecido": True}))
    c = out["por_omds"][0]["contratos"][0]
    assert lidos and c["responsaveis"][0]["papel"] == "Gestor" and c["alertas_resp"] == ["Sem fiscal ativo"]
