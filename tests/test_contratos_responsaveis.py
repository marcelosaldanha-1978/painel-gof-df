"""Responsáveis do contrato (gestor e fiscais), opção C de 30/11/2026: função, nome sem CPF e BI, em ordem decrescente."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))
import gof_contratos as C  # noqa: E402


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
