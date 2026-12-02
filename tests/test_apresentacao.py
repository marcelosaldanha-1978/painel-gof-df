# -*- coding: utf-8 -*-
"""Ajustes de apresentação de 02/12/2026 (itens 1d, 2c, 3, 4/5b, 5c, 6 e 7 do usuário), com dados FICTÍCIOS.
CPF só de exemplo (529.982.247-25, DV válido); nenhum nome de pessoa real."""
import copy
import json

import gof_config as cfg
import gof_painel as gp
import gof_ponte_tg as pt
import gof_rp_por_ano as R
import pytest
import recalculo_independente as ri
import verificar_rodape as VR
import verificar_saida as VS

CPF = "529.982.247-25"
NE193 = "160336000012026NE000193"


# ---------------------------------------------------------------- 1d · linha acima do título
def test_eyebrow_calculado_do_config():
    assert cfg.eyebrow() == "DF · 3 OMDS · 6 UG (160 e 167)"
    om = copy.deepcopy(cfg.carregar())
    om.update(sigla="OMX", omds=[{"chave": "A", "rotulo": "A", "ordem": 1, "ug160": "160111"}])
    assert cfg.eyebrow(om) == "OMX · 1 OMDS · 1 UG (160)"
    assert '<p class="eyebrow">DF · 3 OMDS · 6 UG (160 e 167)</p>' in gp.render_html({"meta": {}})


# ---------------------------------------------------------------- 3 · nota de concentração
def _liq(liquidado_ne=0.0, aliq_ne=80115707.54, dias=186):
    """Totais de hoje (02/12/2026, dados até 01/12) com a NE 193 e uma NE pequena."""
    por_ne = [{"ne": NE193, "omds": "DF", "ug": "160336", "dia": "29/05/2026", "dias": dias, "a_liquidar": aliq_ne,
               "liquidado": liquidado_ne},
              {"ne": "160285000012026NE000010", "omds": "AGR", "ug": "160285", "dia": "01/09/2026", "dias": 91,
               "a_liquidar": 1000.0, "liquidado": 0.0}]
    return {"total": {"empenhado": 128980991.82, "liquidado": 12667897.18, "mais60_valor": 98007121.26, "mais60_ne": 239},
            "por_ne": por_ne}


def test_concentracao_caso_de_hoje():
    c = gp.concentracao(_liq(), 40)
    assert c["liquidado"]["ne_curta"] == "160336…26NE000193"
    assert c["liquidado"]["pct_liquidado_sem"] == 25.92  # 12.667.897,18 ÷ (128.980.991,82 − 80.115.707,54)
    assert c["liquidado"]["valor"] == 80115707.54
    assert c["mais60"]["mais60_sem"] == 17891413.72 and c["mais60"]["mais60_ne_sem"] == 238


def test_concentracao_sem_caso_nao_sai():
    c = gp.concentracao(_liq(aliq_ne=1000.0), 40)
    assert c["liquidado"] is None and c["mais60"] is None
    assert gp.concentracao(None)["liquidado"] is None
    # NE recente (até 60 dias) pesa no 1º cartão, nunca no 2º
    c = gp.concentracao(_liq(dias=30), 40)
    assert c["liquidado"] is not None and c["mais60"] is None


def test_concentracao_limiar_do_config():
    assert cfg.limiar_concentracao() == 40.0
    assert gp.concentracao(_liq(), 90)["liquidado"] is None  # 62% < 90%
    assert gp.concentracao(_liq(), 90)["mais60"] is None     # 81,7% < 90%


def test_concentracao_desconta_o_liquidado_da_ne():
    c = gp.concentracao(_liq(liquidado_ne=1000000.0, aliq_ne=79115707.54), 40)
    assert c["liquidado"]["pct_liquidado_sem"] == round(100 * (12667897.18 - 1e6) / (128980991.82 - 80115707.54), 2)


# ---------------------------------------------------------------- 4/5b e 5c · restos a pagar por ano
def _rp():
    z = dict.fromkeys(R.CAMPOS, 0.0)
    ug = [R._linha({"omds": "AGSP", "ug": "160529", "ano": 2025, **R.datas_legais(2025)}, dict(z, inscrito=100.0, a_liquidar=60.0)),
          R._linha({"omds": "DF", "ug": "160336", "ano": 2021, **R.datas_legais(2021)}, dict(z, inscrito=5.0, a_liquidar=5.0))]
    om = [R._linha({"omds": "AGSP", "rotulo": "AGSP", "ano": a, **(R.datas_legais(2025) if a != "total" else {})},
                   dict(z, inscrito=100.0, a_liquidar=60.0)) for a in (2025, "total")]
    om += [R._linha({"omds": "DF", "rotulo": "DF", "ano": a, **(R.datas_legais(2021) if a != "total" else {})},
                    dict(z, inscrito=5.0, a_liquidar=5.0)) for a in (2021, "total")]
    return {"data_dado": "2026-12-01", "por_ug": ug, "por_omds": om, "alertas": []}


def test_rp_mesmos_anos_e_duas_ug_em_toda_omds():
    assert cfg.rp_ano_inicial() == 2023
    r = R.completar_anos(_rp(), 2023)
    assert r["anos"] == [2021, 2023, 2024, 2025]  # 2021 vem no dado (anterior ao inicial, com saldo)
    for o in ("DF", "AGR", "AGSP"):
        assert [x["ano"] for x in r["por_omds"] if x["omds"] == o] == [2021, 2023, 2024, 2025, "total"]
    ugs = {(x["ug"], x["ano"]) for x in r["por_ug"]}
    for ug in ("160336", "167336", "160285", "167285", "160529", "167529"):
        assert {(ug, a) for a in (2021, 2023, 2024, 2025)} <= ugs
    zero = next(x for x in r["por_omds"] if x["omds"] == "AGR" and x["ano"] == 2024)
    assert zero["inscrito"] == 0.0 and zero["indice"] is None and zero["cancelamento"] == "2027-12-31"
    assert ri.conferir_v24({"rp_por_ano": r}) == []  # nada muda nas somas


def test_rp_sem_ano_inicial_so_completa_as_ug():
    r = R.completar_anos(_rp(), None)
    assert r["anos"] == [2021, 2025]
    assert R.completar_anos({"ausente": True}, 2023) == {"ausente": True}


# ---------------------------------------------------------------- 6 · objeto da NE, propagado e mascarado
def test_objeto_da_ne_na_liquidacao_mascarado():
    from test_ponte_tg import NE1, emissao, info
    txt = emissao(["160336", "BASE", NE1, "02/01/2026", "1000,00", "0", "0", "600,00", "0", "400,00", "0"])
    inf = pt.ler_info(info(["2026", "160336", "BASE", "05", "PREGAO", NE1, "16033605000012026", "SERVICO A " + CPF.replace(".", "").replace("-", ""), "1000,00"]))
    r = pt.liquidacao(pt.agregar_emissao(txt), "2026-11-23", favorecidos={}, info=inf)
    x = r["por_ne"][0]
    assert x["objeto"] == "SERVICO A ***.982.247-**"
    assert x["chave"] == "16033605000012026" and x["modalidade"] == "05 · PREGAO"
    assert "52998224725" not in json.dumps(r)


def test_objeto_do_rp_pelo_arquivo_opcional():
    por_ne = [{"ne": "160285000012025NE000001", "a_liquidar": 1.0}, {"ne": "160285000012025NE000002", "a_liquidar": 1.0}]
    info = {"160285000012025NE000001": {"mod": "06", "mod_nome": "DISPENSA", "chave": "X", "desc": "MATERIAL " + CPF}}
    assert R.anexar_info(por_ne, info) == 1
    assert por_ne[0]["objeto"] == "MATERIAL ***.982.247-**" and "objeto" not in por_ne[1]


def test_rp_detalhe_por_ne_traz_inscrito_cancelado_bloqueado():
    from collections import Counter
    x = {"ug": "160285", "ne": "160285000012025NE000001", "ano": 2025,
         "contas": Counter({"531100000": 1000.0, "631100000": 400.0, "631300000": 500.0, "631900000": 100.0})}
    d = R.detalhe_ne([x])[0]
    assert (d["inscrito"], d["liquidado"], d["cancelado"], d["bloqueado"], d["a_liquidar"]) == (1000.0, 500.0, 100.0, 0.0, 400.0)


def _saida(tmp_path, dados):
    (tmp_path / "dados.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "index.html").write_text(gp.render_html(dados), encoding="utf-8")
    return str(tmp_path)


def test_portao_barra_cpf_inteiro_no_objeto(tmp_path):
    dados = {"meta": {}, "liquidacao": {"por_ne": [{"favorecido": "EMPRESA FICTICIA", "objeto": "SERVICO " + CPF}]}}
    assert VS.main(["--saida", _saida(tmp_path, dados)]) == 1
    dados["liquidacao"]["por_ne"][0]["objeto"] = "SERVICO 52998224725"  # sem pontuação também
    assert VS.main(["--saida", _saida(tmp_path, dados)]) == 1
    dados["liquidacao"]["por_ne"][0]["objeto"] = "SERVICO ***.982.247-**"
    assert VS.main(["--saida", _saida(tmp_path, dados)]) == 0


# ---------------------------------------------------------------- página inteira (dados sintéticos de tamanho real)
def _pagina(n_liq=549, n_rp=77, objeto_len=300):
    obj = ("FORNECIMENTO DE MATERIAL FICTICIO " * 20)[:objeto_len]
    lq = [{"ne": "160336000012026NE%06d" % i, "omds": "DF", "ug": "160336", "dia": "01/06/2026", "dias": 180 - i % 150,
           "favorecido": "EMPRESA FICTICIA %d LTDA" % i, "documento": "00000000000191", "a_liquidar": 1000.0 + i,
           "liquidado": 10.0, "objeto": obj, "chave": "16033605000012026", "modalidade": "05 · PREGAO"} for i in range(n_liq)]
    lq[0].update(a_liquidar=80115707.54, liquidado=0.0, ne=NE193)
    rp = [{"ne": "160285000012024NE%06d" % i, "omds": "AGR", "ug": "160285", "ano": 2024, "favorecido": "EMPRESA FICTICIA",
           "a_liquidar": 500.0 + i, "inscrito": 1000.0, "liquidado": 0.0, "cancelado": 0.0, "bloqueado": 0.0, "em_liquidacao": 0.0,
           "objeto": obj} for i in range(n_rp)]
    tot = {"empenhado": 128980991.82, "liquidado": 12667897.18, "a_liquidar": 116313094.64, "pct_liquidado": 9.82,
           "mais60_valor": 98007121.26, "mais60_ne": 239, "mais60_sem_nenhuma_liq_valor": 95044982.53}
    liq = {"data_dado": "2026-12-01", "fonte": "x", "regra": "y", "total": tot, "por_omds": {}, "por_ne": lq}
    regua = {"data_dado": "2026-12-01", "total": {"em_tela": 0.0, "vencido_piso": 0.0, "rpnp_a_liquidar": 1000.0,
                                                 "rpnp_bloqueado": 16500.0}, "por_omds": {}}
    rpa = R.completar_anos(dict(_rp(), por_ne=rp), 2023)
    dados = {"meta": {"hoje": "2026-12-02", "versao_motor": gp.VERSAO_MOTOR, "fontes": []},
             "b1": gp.bloco_b1([], "2026-12-01", "liquido"), "encerramento": {"marcos": []},
             "liquidacao": liq, "regua": regua, "rp_por_ano": rpa, "concentracao": gp.concentracao(liq, 40)}
    return dados


def test_pagina_com_objeto_cabe_em_2_mb():
    h = gp.render_html(_pagina(objeto_len=500))
    assert len(h.encode("utf-8")) < 2 * 1024 * 1024
    assert "triagemLQ(LQ)" in h and "listaDisc(P,false)" in h and "listaDisc(RP.por_ne,true)" in h
    assert "bloqueado '+mi(G.total.rpnp_bloqueado)" in h and "bloqueado '+rs(G.total" not in h  # 2c


def test_pagina_no_navegador_disclosure_e_cartoes(tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    p = tmp_path / "index.html"
    p.write_text(gp.render_html(_pagina()), encoding="utf-8")
    try:
        with sync.sync_playwright() as pw:
            nav = pw.chromium.launch()
            try:
                for largura in (1440, 390):
                    pg = nav.new_page(viewport={"width": largura, "height": 900})
                    erros = []
                    pg.on("pageerror", lambda e, _e=erros: _e.append(str(e)))
                    pg.goto(p.as_uri())
                    assert not erros
                    resumo = pg.inner_text("#resumo").replace(" ", " ")
                    assert "bloqueado R$ 16,5 mil" in resumo                              # 2c
                    assert "sem a NE 160336…26NE000193 (R$ 80,12 mi): 25,9%" in resumo      # 3, 1º cartão
                    assert "sem a NE 160336…26NE000193 (R$ 80,12 mi): R$ 17,89 mi" in resumo  # 3, 2º cartão
                    pg.evaluate("document.querySelectorAll('#aliqne details').forEach(d=>d.open=true)")
                    b = pg.locator("#aliqne .neb").first
                    assert b.get_attribute("aria-expanded") == "false"
                    assert b.bounding_box()["height"] >= 44
                    b.click()
                    assert b.get_attribute("aria-expanded") == "true"
                    painel = pg.locator("#" + b.get_attribute("aria-controls"))
                    txt = painel.inner_text()
                    assert "FORNECIMENTO DE MATERIAL" in txt and "05 · PREGAO" in txt
                    b2 = pg.locator("#aliqne .neb").nth(1)
                    b2.click()  # uma aberta por vez
                    assert b.get_attribute("aria-expanded") == "false" and b2.get_attribute("aria-expanded") == "true"
                    sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                    assert sw <= cw
                    visivel = pg.evaluate("getComputedStyle(document.querySelector('#aliqne .nef')).display")
                    assert (visivel == "none") == (largura <= 860)  # favorecido só em tela larga
                    pg.close()
            finally:
                nav.close()
    except sync.Error as e:  # chromium não instalado na máquina: o portão 6 (prova_navegador) cobre na montagem
        pytest.skip("navegador indisponível: %s" % e)


# ---------------------------------------------------------------- 7 · rodapé «Fontes e método» e o portão dele
def _dados_rodape():
    fontes = [{"nome": "execucao_tg", "bloco": "execução (B1, TG)", "caminho": "dados/execucao/ultimo.json",
               "data_dado": "2026-12-01", "sha256": "a" * 64},
              {"nome": "liquidacao", "bloco": "liquidação", "caminho": "dados/liquidacao/ultimo.json",
               "data_dado": "2026-12-01", "sha256": "b" * 64}]
    d = {"meta": {"versao_motor": gp.VERSAO_MOTOR, "commit": "6989c8c260ea", "fontes": fontes},
         "liquidacao": {"fonte": gp.fonte_liquidacao(), "regra": "a liquidar = 622920101 + 622920102"}}
    d["meta"]["rodape"] = gp.rodape(d)
    return d


def test_rodape_gerado_passa_no_portao():
    d = _dados_rodape()
    assert VR.verificar(d, gp.render_html(d)) == []
    rd = d["meta"]["rodape"]
    assert rd["dado_pessoal"] == "Favorecido identificado; CPF de pessoa física mascarado."
    assert "«PAINEL-DF-CONF-Emissao 5229 x execucao 6229 por NE»" in rd["linhas"][0] and "«Ponte TG DF»" in rd["linhas"][0]
    assert rd["versao"] == "Motor v%s · código 6989c8c260ea" % gp.VERSAO_MOTOR


@pytest.mark.parametrize("estraga,acha", [
    (lambda d: d["meta"]["rodape"]["fontes"][0].update(bloco=""), "sem nome de bloco"),
    (lambda d: d["meta"]["rodape"]["fontes"][0].update(data_dado=None), "sem data"),
    (lambda d: d["meta"]["rodape"]["fontes"][0].update(sha256="abc"), "sem sha256"),
    (lambda d: d["meta"]["rodape"]["fontes"][1].update(caminho="dados/execucao/ultimo.json"), "mesmo caminho"),
    (lambda d: d["meta"]["rodape"]["linhas"].append("Etiqueta: etiqueta pela Portaria."), "palavra repetida"),
    (lambda d: d["meta"].update(commit=None), "commit"),
    (lambda d: d["meta"]["rodape"].update(versao="Motor v0.5"), "commit"),
    (lambda d: d["meta"]["rodape"]["linhas"].append("TG, assinatura «Emissão 5229 x execução 6229 por NE 2026»."), "não está no config"),
    (lambda d: d["meta"]["rodape"]["linhas"].append("pela ponte P-041."), "pendência"),
    (lambda d: d["meta"]["rodape"].update(dado_pessoal="Sem dado pessoal por construção."), "dado pessoal"),
])
def test_portao_do_rodape_reprova(estraga, acha):
    d = _dados_rodape()
    estraga(d)
    falhas = VR.verificar(d)
    assert any(acha in f for f in falhas), falhas


def test_portao_do_rodape_segue_o_config_sem_favorecido(sem_favorecido):
    d = _dados_rodape()
    d["meta"]["rodape"]["dado_pessoal"] = "Favorecido identificado; CPF de pessoa física mascarado."
    assert any("dado pessoal" in f for f in VR.verificar(d))  # a frase da DF não vale com o favorecido desligado
    d["meta"]["rodape"]["dado_pessoal"] = cfg.frase_dado_pessoal()
    assert d["meta"]["rodape"]["dado_pessoal"] == "Sem dado pessoal por construção."
    assert VR.verificar(d) == []


def test_portao_do_rodape_reprova_pagina_sem_meta_rodape():
    d = _dados_rodape()
    assert any("meta.rodape" in f for f in VR.verificar(d, "<html>Sem dado pessoal por construção.</html>"))
    del d["meta"]["rodape"]
    assert VR.verificar(d) == ["meta.rodape ausente: o rodapé tem de ser gerado pelo motor"]


def test_versao_do_codigo_vem_do_commit(monkeypatch):
    monkeypatch.setenv("GITHUB_SHA", "0123456789abcdef0123456789abcdef01234567")
    assert gp.versao_codigo() == "0123456789ab"
