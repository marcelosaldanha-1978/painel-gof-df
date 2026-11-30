# -*- coding: utf-8 -*-
"""Blocos opcionais rp_por_ano e contratos na página, no portão 0 e no recálculo (dados FICTÍCIOS, sem pessoa)."""
import gof_painel as gp
import recalculo_independente as ri


def rp(aliq=400.0):
    ug = [{"omds": "AGR", "ug": "160285", "ano": 2025, "inscrito": 1000.0, "liquidado": 600.0, "cancelado": 0.0,
           "a_liquidar": aliq, "em_liquidacao": 0.0, "bloqueado": 0.0, "excetuado": 0.0, "a_classificar": 0.0, "indice": 60.0,
           "bloqueio": "2027-06-30", "cancelamento": "2028-12-31"}]
    om = [dict(ug[0], ano=2025, rotulo="AGR"), dict(ug[0], ano="total", rotulo="AGR")]
    for x in om:
        x.pop("ug")
    return {"data_dado": "2026-11-23", "por_ug": ug, "por_omds": om, "alertas": []}


def test_com_bloco_a_pagina_ganha_as_secoes():
    h = gp.render_html({"meta": {}, "rp_por_ano": {"ausente": True, "ressalva": "x"}})
    assert 'sec("rpano"' in h and h.rstrip().endswith("</html>")
    assert h.count("<script") == h.count("</script>")


def test_recalculo_v24_confere_e_acusa():
    D = {"rp_por_ano": rp(), "regua": {"data_dado": "2026-11-23",
                                      "por_omds": {"AGR": {"por_ug": {"160285": {"rpnp_a_liquidar": 400.0}}}}}}
    assert ri.conferir_v24(D) == []
    D["regua"]["por_omds"]["AGR"]["por_ug"]["160285"]["rpnp_a_liquidar"] = 400.02
    assert any("régua" in f for f in ri.conferir_v24(D))
    D2 = {"rp_por_ano": rp()}
    D2["rp_por_ano"]["por_omds"][1]["inscrito"] = 999.0
    assert any("inscrito" in f for f in ri.conferir_v24(D2))


def _contrato(objeto="X"):
    c = {"numero": "1/2025", "objeto": objeto, "vigencia_fim": "2027-01-01", "dias_para_vencer": 38, "valor_global_teto": 10.0}
    o = {"omds": "AGR", "indisponivel": False, "contratos": [c], "quantidade": 1, "teto_total": 10.0,
         "vencem_90": 1, "vencem_180": 1, "vencem_365": 1}
    return c, {"contratos": {"por_omds": [o]}}


def test_recalculo_v24_contratos_com_fornecedor_na_df():
    c, d = _contrato()
    assert ri.conferir_v24(d) == []
    c.update(fornecedor="EMPRESA FICTICIA LTDA", documento="00.000.000/0001-00")
    assert ri.conferir_v24(d) == []  # na DF o config libera fornecedor e CNPJ
    c["empenhado"] = 1.0
    assert any("campo vetado" in f for f in ri.conferir_v24(d))  # empenhado nunca sai
    assert ri.conferir_v24({"contratos": {"ausente": True}}) == []


def test_recalculo_v24_contratos_sem_fornecedor_se_o_config_desliga(sem_favorecido):
    c, d = _contrato()
    assert ri.conferir_v24(d) == []
    c["fornecedor"] = "EMPRESA FICTICIA"
    assert any("campo vetado" in f for f in ri.conferir_v24(d))


# ---- auditoria independente de 24/11 (itens 9 e 12)
def test_texto_de_bloco_nao_casa_com_marcador_nem_abre_tag():
    import json
    import re

    obj = "__HASH__ __BRASOES__ <!--<script></script>"
    dados = {"meta": {}, "contratos": {"por_omds": [{"omds": "AGR", "contratos": [{"objeto": obj}]}]}}
    h = gp.render_html(dados)
    m = re.search(r'<script type="application/json" id="dados">(.*?)</script>', h, re.S)
    assert json.loads(m.group(1)) == dados and "<!--<script" not in m.group(1)


def test_recalculo_v24_acusa_cpf_inteiro_no_objeto():
    _, d = _contrato("SERVICO DE 123.456.789-01")
    assert any("CPF/CNPJ" in f for f in ri.conferir_v24(d))  # na DF: CPF inteiro reprova, CNPJ passa
    _, d = _contrato("CNPJ 00.000.000/0001-91")
    assert ri.conferir_v24(d) == []


def test_recalculo_v24_acusa_cnpj_no_objeto_se_o_config_desliga(sem_favorecido):
    _, d = _contrato("CNPJ 00.000.000/0001-91")
    assert any("CPF/CNPJ" in f for f in ri.conferir_v24(d))
