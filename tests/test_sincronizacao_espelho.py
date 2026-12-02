# -*- coding: utf-8 -*-
"""Sincronização inicial padrão × espelho (regra 5-h do PAINEL GOF DF, 02/12/2026): o que o espelho painel-gof-baaplog
tinha à frente do padrão e subiu para cá. Tudo desligado sem o campo no config: a página da DF não muda.
Dados FICTÍCIOS; nenhum nome de pessoa real."""
import copy
import datetime as dt
import json

import gof_avisos as A
import gof_config as cfg
import gof_painel as gp
import gof_ponte_tg as pt
import pytest
import recalculo_independente as ri
import test_apresentacao as T
from test_ponte_tg import NE1, NE2, emissao


# ---------------------------------------------------------------- brasões extras (omds[].brasoes_extras)
def test_brasoes_extras_desligados_sem_o_campo_e_ligados_com_ele():
    assert cfg.brasoes_extras() == {}
    assert "var EXTRAS={};" in gp.render_html({"meta": {}})
    om = copy.deepcopy(cfg.carregar())
    om["omds"][0]["brasoes_extras"] = ["Cia X", "Hosp Y"]
    assert cfg.brasoes_extras(om) == {om["omds"][0]["rotulo"]: ["Cia X", "Hosp Y"]}


# ---------------------------------------------------------------- _fav nos avisos
def _liq(fav):
    x = {"omds": "DF", "ug": "160336", "ne": "160336000012026NE000001", "a_liquidar": 100.0, "dias": 90}
    if fav:
        x["favorecido"] = "EMPRESA FICTICIA LTDA"
    return {"por_omds": {"DF": {"por_ug": {"160336": {"a_liquidar": 100.0, "mais60_valor": 100.0, "mais60_ne": 1}}}},
            "por_ne": [x]}


def _rp(fav):
    x = {"omds": "AGR", "ug": "160285", "ano": 2025, "ne": "160285000012025NE000001", "a_liquidar": 50.0}
    if fav:
        x["favorecido"] = "EMPRESA FICTICIA LTDA"
    return {"por_ug": [{"omds": "AGR", "ug": "160285", "ano": 2025, "a_liquidar": 50.0, "em_liquidacao": 0.0,
                        "bloqueado": 0.0}], "por_ne": [x]}


def _chaves(o, acc):
    if isinstance(o, dict):
        for k, v in o.items():
            acc.add(k)
            _chaves(v, acc)
    elif isinstance(o, list):
        for v in o:
            _chaves(v, acc)
    return acc


def test_aviso_sem_favorecido_na_origem_nao_grava_a_chave():
    """Com o favorecido desligado, a chave vazia reprovaria o portão 5 (verificar_saida, chave proibida pela presença)."""
    r = A.montar(dt.date(2026, 11, 26), 2026, liquidacao=_liq(False), rp=_rp(False))
    assert r["n"] >= 2 and "favorecido" not in _chaves(r, set())


def test_aviso_com_favorecido_na_origem_leva_o_favorecido():
    r = A.montar(dt.date(2026, 11, 26), 2026, liquidacao=_liq(True), rp=_rp(True))
    itens = [i for o in r["por_omds"].values() for a in o for i in a.get("itens") or []]
    assert itens and all(i["favorecido"] == "EMPRESA FICTICIA LTDA" for i in itens)


# ---------------------------------------------------------------- comparação regional só com o config pedindo
def test_sem_comparacao_regional_na_df():
    assert cfg.referencia_regional() is None
    regua = json.loads((cfg.RAIZ / "dados" / "encerramento" / "regua.json").read_text(encoding="utf-8"))
    assert "referencia_1rm" not in regua


# ---------------------------------------------------------------- gestor e fiscais: só nome no recálculo
def _contratos(nome):
    c = {"numero": "1/2025", "objeto": "X", "vigencia_fim": "2027-01-01", "dias_para_vencer": 38, "valor_global_teto": 10.0,
         "responsaveis": [{"papel": "Gestor", "nome": nome, "subst": []}]}
    return {"contratos": {"por_omds": [{"omds": "AGR", "indisponivel": False, "contratos": [c], "quantidade": 1,
                                        "teto_total": 10.0, "vencem_90": 1, "vencem_180": 1, "vencem_365": 1}]}}


def test_recalculo_reprova_nome_de_gestor_com_cpf():
    assert ri.conferir_v24(_contratos("Fulano de Tal")) == []
    assert any("gestor ou fiscal" in f for f in ri.conferir_v24(_contratos("***.555.666-** - FULANO")))
    assert any("gestor ou fiscal" in f for f in ri.conferir_v24(_contratos("FULANO 55566677788")))


# ---------------------------------------------------------------- listas e página sem favorecido (vieram do espelho)
def test_listas_sem_arquivo_de_favorecido_saem_sem_favorecido():
    txt = emissao(["160336", "BASE", NE1, "02/01/2026", "1000,00", "0", "0", "600,00", "0", "400,00", "0"],
                  ["160336", "BASE", NE2, "02/10/2026", "500,00", "0", "0", "250,00", "0", "250,00", "0"])
    r = pt.liquidacao(pt.agregar_emissao(txt), "2026-12-01", favorecidos={})  # carregar_favorecidos sem o arquivo
    assert [x["ne"] for x in r["por_ne"]] == [NE1, NE2]
    assert all(x["favorecido"] == "" and x["documento"] == "" for x in r["por_ne"])
    assert r["ressalva_favorecido"] == "2 de 2 NE a liquidar sem favorecido no arquivo da ponte"


def test_pagina_sem_favorecido_nao_quebra(tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    dados = T._pagina(n_liq=3, n_rp=2)
    for x in dados["liquidacao"]["por_ne"] + dados["rp_por_ano"]["por_ne"]:
        x.pop("favorecido", None)
        x.pop("documento", None)
        x.pop("objeto", None)
    p = tmp_path / "index.html"
    p.write_text(gp.render_html(dados), encoding="utf-8")
    try:
        with sync.sync_playwright() as pw:
            nav = pw.chromium.launch()
            try:
                pg = nav.new_page(viewport={"width": 390, "height": 844})
                erros = []
                pg.on("pageerror", lambda e: erros.append(str(e)))
                pg.goto(p.as_uri())
                pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
                b = pg.locator("#aliqne .neb").first
                b.click()
                det = pg.locator("#" + b.get_attribute("aria-controls")).inner_text()
                assert not erros
                assert "objeto não disponível" in det and "Favorecido" in det and "—" in det
                sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                assert sw <= cw
            finally:
                nav.close()
    except sync.Error as e:
        pytest.skip("navegador indisponível: %s" % e)
