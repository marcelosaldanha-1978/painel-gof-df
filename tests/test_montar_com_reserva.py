# -*- coding: utf-8 -*-
"""Leitura que não passa não derruba a página (montar_com_reserva.py) e entrega de outro exercício não é usada."""
import json
import subprocess

import gof_google
import gof_ponte_tg as pt
import gof_regua_tg
import gof_rp_por_ano
import montar_com_reserva as mr
import pytest

ARQS = {"tg": "dados/execucao/ultimo.json", "publicas": "dados/contratos/contratos.json"}


@pytest.fixture
def repo(tmp_path):
    """Repositório com a leitura aprovada no commit e a nova na árvore de trabalho."""
    raiz = tmp_path / "repo"

    def git(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@exemplo.invalid", *a], cwd=raiz, check=True, capture_output=True)
    raiz.mkdir()
    git("init", "-q")
    for a in ARQS.values():
        (raiz / a).parent.mkdir(parents=True, exist_ok=True)
        (raiz / a).write_text("aprovada")
    git("add", ".")
    git("commit", "-qm", "base")
    for a in ARQS.values():
        (raiz / a).write_text("nova")
    (raiz / "dados/execucao/2026-12-30").mkdir()
    (raiz / "dados/execucao/2026-12-30/extra.json").write_text("nova")
    return raiz


def rodar(raiz, ruins, tg_falhou=False):
    """portão falso: reprova enquanto algum conjunto de `ruins` estiver com a leitura nova."""
    vistos = []

    def portao(saida, hoje):
        lido = {k: (raiz / a).read_text() for k, a in ARQS.items()}
        vistos.append(lido)
        return not any(lido.get(k, "nova") == "nova" for k in ruins)
    r = mr.montar(raiz, "saida", "2026-12-30", tg_falhou, portao)
    return r, vistos, json.loads((raiz / mr.SITUACAO).read_text(encoding="utf-8"))


@pytest.mark.parametrize("ruins,reserva,tentativas", [
    ((), (), 1), (("tg",), ("tg",), 2), (("publicas",), ("publicas",), 3), (("tg", "publicas"), ("tg", "publicas"), 4)])
def test_so_o_conjunto_ruim_fica_na_reserva(repo, ruins, reserva, tentativas):
    r, vistos, sit = rodar(repo, ruins)
    assert r == reserva and len(vistos) == tentativas and sit["partes"] == sorted(reserva)
    for k, a in ARQS.items():
        assert (repo / a).read_text() == ("aprovada" if k in reserva else "nova")
    assert (repo / "dados/execucao/2026-12-30/extra.json").exists() == ("tg" not in reserva)
    assert sit["desde"] == dict.fromkeys(reserva, "2026-12-30")


def test_passo_do_tg_com_erro_nem_tenta_a_leitura_nova_dele(repo):
    r, vistos, _ = rodar(repo, (), tg_falhou=True)
    assert r == ("tg",) and vistos == [{"tg": "aprovada", "publicas": "nova"}]


def test_defeito_do_codigo_nao_publica(repo):
    r, vistos, _ = rodar(repo, ("codigo",))
    assert r is None and len(vistos) == 4


def test_desde_vem_do_primeiro_dia_na_reserva(repo):
    (repo / mr.SITUACAO).parent.mkdir(parents=True)
    (repo / mr.SITUACAO).write_text(json.dumps({"partes": ["tg"], "desde": {"tg": "2026-12-28"}}))
    subprocess.run(["git", "add", mr.SITUACAO], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@exemplo.invalid", "commit", "-qm", "s"], cwd=repo, check=True)
    assert rodar(repo, ("tg",))[2]["desde"] == {"tg": "2026-12-28"}
    (repo / ARQS["tg"]).write_text("nova")
    assert rodar(repo, ("tg", "publicas"))[2]["desde"] == {"publicas": "2026-12-30", "tg": "2026-12-28"}  # cada conjunto conta o seu
    assert rodar(repo, ())[2] == {"partes": [], "desde": {}}


def test_entrega_de_exercicio_posterior_nao_entra():
    nomes = ["2026-12-31_a.tsv", "2027-01-01_a.tsv", "2027-01-02_a.tsv", "2027-01-05_a.tsv", "vigia_estado.json"]
    assert list(pt.do_exercicio(dict.fromkeys(nomes, "id"), 2026)) == ["2026-12-31_a.tsv", "2027-01-01_a.tsv", "vigia_estado.json"]
    assert list(pt.do_exercicio(dict.fromkeys(nomes, "id"), 2027)) == nomes


@pytest.mark.parametrize("nomes,codigo", [(["2027-01-05_emissao_sem_pessoa.tsv", "vigia_estado.json"], 0),
                                          (["2026-12-31_emissao_sem_pessoa.tsv", "2027-01-05_emissao_sem_pessoa.tsv"], 2),
                                          (["vigia_estado.json"], 2)])
def test_pasta_so_com_o_ano_novo_nao_e_falha(monkeypatch, tmp_path, nomes, codigo):
    """A ponte guarda 15 dias: da metade de janeiro em diante só há entregas do ano novo, e isso não é lote recusado."""
    monkeypatch.setattr(gof_google, "token", lambda: "")
    monkeypatch.setattr(pt, "listar_pasta", lambda t, **k: pt.do_exercicio(dict.fromkeys(nomes, "id"), 2026))
    (tmp_path / "ultimo.json").write_text('{"data_execucao": "2026-12-31"}')
    (tmp_path / "regua.json").write_text('{"data_dado": "2026-12-31"}')
    assert pt.main(["--saida", str(tmp_path)]) == codigo
    assert gof_regua_tg.main(["--saida", str(tmp_path / "regua.json")]) == codigo
    assert gof_rp_por_ano.main(["--regua", str(tmp_path / "regua.json"), "--saida", str(tmp_path / "regua.json")]) == codigo
