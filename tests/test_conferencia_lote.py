"""Conferências que atravessam as etapas do painel de 2026, sem acessar serviços."""

import datetime as dt
import json
import urllib.error
from copy import deepcopy

import gof_config as cfg
import gof_google
import gof_http as http
import gof_pagina_publica as pag
import gof_ponte_tg as pt
import gof_regua_tg as reg
import pytest
from test_contratos_tela import tela
from test_dou import _montar, agr, ext, troca
from test_dou import reg as contrato
from test_rp_controle import DATA, UGS, amostra, c, calc, entrada, gof_avisos, r6, rp


def test_dou_separa_ultima_edicao_da_janela_consultada():
    dados = {"estado": "lido", "de": "2026-08-27", "ate": "2026-12-26", "nao_lidas": ["2026-12-23"]}
    assert "Última edição lida" not in tela(dou=dados)
    h = tela(dou={**dados, "ultima_lida": "2026-12-24"})
    assert "Última edição lida em 24/12" in h and "Janela consultada de 27/08 a 26/12" in h
    assert "DOU não lido em: 23/12" in h


def test_espera_curta_nao_apaga_recusa_concorrente(monkeypatch):
    chamadas = []

    def negar(*args, **kwargs):
        chamadas.append(1)
        raise urllib.error.HTTPError(pag.PAGINA, 429, "pausa", {"Retry-After": "7"}, None)

    def recusa_durante_espera(segundos):
        assert segundos == 7
        http.codigo_do_site(urllib.error.HTTPError(pag.PAGINA, 403, "recusa", {}, None), pag.PAGINA)

    monkeypatch.setattr(http, "RECUSOU", set())
    monkeypatch.setattr(http, "VIA", None)
    monkeypatch.setattr(pag.urllib.request, "urlopen", negar)
    monkeypatch.setattr(pag.time, "sleep", recusa_durante_espera)
    with pytest.raises(pag.Recusada):
        pag.Transparencia(tentativas=2).ficha(1)
    assert chamadas == [1]
    assert http.site_de(pag.PAGINA) in http.RECUSOU


@pytest.mark.parametrize("codigo", [401, 403, 429])
def test_recusa_anterior_impede_nova_consulta_direta(monkeypatch, codigo):
    chamadas = []

    def negar(*args, **kwargs):
        chamadas.append(1)
        raise urllib.error.HTTPError(pag.PAGINA, codigo, "recusa", {"Retry-After": "900"}, None)

    monkeypatch.setattr(http, "RECUSOU", set())
    monkeypatch.setattr(http, "VIA", None)
    monkeypatch.setattr(pag.urllib.request, "urlopen", negar)
    for n in (1, 2):
        with pytest.raises(pag.Recusada):
            pag.Transparencia().ficha(n)
    assert len(chamadas) == 1


@pytest.mark.parametrize("meio", [None, "nao_lido", "sem_edicao", "lido"])
def test_trava_requer_releitura_efetiva(tmp_path, meio):
    atual = _montar(tmp_path, [contrato(1)], troca([ext(ato="rescisao", fim=None)]))
    assert agr(atual)["quantidade"] == 0
    edicoes = [{"data": dia, "estado": "lido"} for dia in ["2026-12-23", "2026-12-28"]]
    if meio:
        edicoes.append({"data": "2026-12-24", "estado": meio})
    depois = _montar(
        tmp_path, [contrato(1)], troca((), edicoes, gerado_em="2026-12-28"), dt.date(2026, 12, 28), anterior=atual
    )
    assert agr(depois)["quantidade"] == int(meio == "lido")


def test_dou_futuro_nao_serve_de_prova(tmp_path):
    futuro = troca((), [{"data": "2026-12-30", "estado": "lido"}])
    assert _montar(tmp_path, [contrato(1)], futuro)["dou"]["estado"] == "nao_lido"


@pytest.mark.parametrize("valor", [1000.01, 999.99])
def test_dou_diferenca_centavo(tmp_path, valor):
    base = _montar(tmp_path, [contrato(1)], troca([ext(valor=valor)]))
    assert agr(base)["contratos"][0].get("valor_provado") != "DOU"


@pytest.mark.parametrize("valor", ["249.0,01", "2,7,01", "1.2345,67", "2,345", "2.34.567", "1.000,001"])
def test_moeda_invalida(valor):
    with pytest.raises(ValueError):
        rp.num(valor)


def test_parcela_26_coerente_com_liquidado_e_pago():
    g, b = amostra()
    linhas = b.decode().splitlines()
    linhas[0] += "\t25\t28"
    linhas[2] += "\tSaldo - R$\tSaldo - R$"
    for i in range(3, len(linhas)):
        linhas[i] += "\t10,00\t9,00"
    c.anexar(deepcopy(g), "\n".join(linhas).encode())
    linhas[-1] = linhas[-1].replace("9,00", "8,99")
    with pytest.raises(ValueError, match="26"):
        c.anexar(g, "\n".join(linhas).encode())


@pytest.mark.parametrize("caso", ["hash", "corte", "fonte", "conferencia", "ug", "futuro"])
def test_vinculo_da_regua_com_empenhos(caso):
    g = entrada(v48="0,00")
    b1 = {
        "data_execucao": DATA,
        "origem": [{"arquivo": "2026-12-25_regua_por_ug.csv", "sha256": g["controle_rp"]["revisao"]}],
    }
    d = {"regua": deepcopy(g), "meta": {"hoje": "2026-12-26"}}
    assert not calc.conferir_lote_tg(d, g, b1)
    if caso == "hash":
        b1["origem"][0]["sha256"] = "f" * 64
    elif caso == "corte":
        b1["data_execucao"] = "2026-12-23"
    elif caso == "fonte":
        d["regua"]["controle_rp"]["fonte"] = ""
    elif caso == "conferencia":
        c.unidades(d["regua"])[UGS[0]]["rp"]["conferencia"] = "não verificável"
    elif caso == "ug":
        c.unidades(d["regua"])[UGS[0]]["liquidado_a_pagar"] += 0.01
    else:
        d["meta"]["hoje"] = "2026-12-23"
    assert calc.conferir_lote_tg(d, g, b1)


@pytest.mark.parametrize("bloco", ["R1", "R6"])
@pytest.mark.parametrize("caso", ["nome", "zip"])
def test_recusar_ambiguidade_no_drive(monkeypatch, tmp_path, bloco, caso):
    chave = "regua_por_ug" if bloco == "R1" else "rpnp_por_ne"
    prefixo = "2026-12-25_"

    def listar(token, *, duplicados):
        nomes = {prefixo + k + ".csv": k for k in (*reg.CHAVES, "rpnp_por_ne")}
        if caso == "zip":
            nomes[prefixo + chave + ".zip"] = "extra"
        else:
            duplicados.add(prefixo + chave + ".csv")
        return nomes

    monkeypatch.setattr(pt, "listar_pasta", listar)
    monkeypatch.setattr(pt, "_get", lambda *a: pytest.fail("não baixar arquivo ambíguo"))
    monkeypatch.setattr(gof_google, "token", lambda: "ficticio")
    rg = tmp_path / "regua.json"
    rg.write_text(json.dumps(entrada()), encoding="utf8")
    if bloco == "R1":
        assert reg.main(["--saida", str(tmp_path / "novo")]) == 2
    else:
        assert rp.main(["--saida", str(tmp_path / "novo"), "--regua", str(rg)]) == 2
    assert not (tmp_path / "novo").exists()


@pytest.mark.parametrize("data,limite", [("2026-12-31", None), ("2027-01-01", None), ("2026-12-26", "2026-12-25")])
def test_prazo_respeita_exercicio_da_carga(monkeypatch, data, limite):
    g = entrada(v48="0,00")
    x = r6(g)
    c.preparar(g, x)
    cal = {"datas_avisos": {"prazo_final": limite}} if limite else {}
    monkeypatch.setattr(cfg, "calendario", lambda: cal)
    d = {
        "meta": {"hoje": data},
        "regua": g,
        "rp_por_ano": x,
        "avisos": gof_avisos.montar(dt.date.fromisoformat(data), 2026, g, rp=x, calendario=cal),
    }
    assert not calc.conferir_v24(d)
