"""Valor e situação provados no contrato assinado (config/contratos_natureza.json, 24/12/2026): valem só enquanto o cadastro não muda."""
import datetime as dt
import json

import pytest
from test_contratos import HOJE, C, _agua, _ne, agr, confere, linha, montar, reg, um

ADITIVO = {"tipo": "Termo Aditivo", "numero": "00001/2026", "data_assinatura": "2026-12-20", "vigencia_inicio": None,
           "vigencia_fim": "2027-03-01", "valor_global": 1000.0}


@pytest.fixture
def tabela(monkeypatch):
    """tabela(valor={...}, situacao={...}): registro do contrato 1 do AGR, conferido com os dados padrão de `reg`."""
    base = {"id": 1, "em": "2026-12-20", "fim": "2027-03-01", "termo": "2026-01-01"}

    def por(valor=None, situacao=None, n="00001/2026"):
        t = dict(C.vig.tabela(), valor_conferido={}, situacao_conferida={})
        if valor is not None:
            t["valor_conferido"] = {"160285": {n: dict(base, cadastro=1000.0, texto="contrato assinado.", **valor)}}
        if situacao is not None:
            t["situacao_conferida"] = {"160285": {n: dict(base, texto="cláusula 2.2.", **situacao)}}
        monkeypatch.setattr(C.vig, "tabela", lambda: t)
    return por


def test_valor_provado_entra_no_teto_e_o_do_cadastro_continua_escrito(tabela):
    tabela({"valor": 250.0, "base": "por ano"})
    r = montar([reg(empenhos=_ne(2026))], tg={"160285000012026NE000001": 5000.0})
    c = um(r)
    assert (c["valor_global_teto"], c["valor_cadastro"], c["valor_base"], agr(r)["teto_total"]) == (250.0, 1000.0, "por ano", 250.0)
    assert "valor_conferir" not in c and c["conferido"] == [
        "Valor conferido em 20/12/2026: o cadastro traz R$ 1.000,00; contrato assinado.",
        "As NE de 2026 vinculadas somam R$ 5.000,00, acima do valor conferido."] and c["ne_acima"]
    assert confere(r) == []


@pytest.mark.parametrize(("muda", "escrito"), [
    ({"valor": 3000.0}, "o valor, de R$ 1.000,00 para R$ 3.000,00"),
    ({"fim": "2028-03-01"}, "o fim do prazo, de 01/03/2027 para 01/03/2028"),
    ({"historico": [ADITIVO]}, "o último termo, agora de 20/12/2026")])
def test_cadastro_que_muda_depois_volta_a_conferir_com_o_valor_novo_a_vista(tabela, muda, escrito):
    tabela({"valor": 250.0})
    r = montar([reg(**muda)], anterior=montar([reg()]), hoje=dt.date(2026, 12, 25))
    c = um(r)
    assert c["valor_global_teto"] == muda.get("valor", 1000.0) and "valor_cadastro" not in c
    assert agr(r)["teto_total"] == 0 and agr(r)["valor_a_conferir"] == 1 and "fora do teto" in c["valor_conferir"]
    assert escrito in c["conferido"][0] and "o valor provado até então era de R$ 250,00" in c["conferido"][0]


def test_cadastro_corrigido_para_o_valor_provado_volta_ao_normal(tabela):
    tabela({"valor": 250.0})
    r = montar([reg(valor=250.0)], anterior=montar([reg()]), hoje=dt.date(2026, 12, 25))
    c = um(r)
    assert agr(r)["teto_total"] == 250.0 and "valor_cadastro" not in c and "valor_conferir" not in c
    assert "o cadastro traz" not in c["conferido"][0]


def test_extrato_do_dou_posterior_com_outro_valor_derruba_a_conferencia(tabela):
    tabela({"valor": 250.0})
    for data, teto in (("2026-12-19", 250.0), ("2026-12-21", 0)):
        c = dict(um(montar([reg()])), valor_dou={"valor": 900.0, "data": data, "texto": "DOU de 21/12/2026"})
        assert C.fechar({"ug": "160285"}, [c], [], HOJE, {"favorecido": True}, dou=None)["teto_total"] == teto


def test_sem_valor_provado_fica_fora_do_teto_com_a_estimativa(tabela):
    tabela({"valor": None})
    r = montar([reg()])
    assert um(r)["valor_conferir"] == "Valor fora do teto: o cadastro traz R$ 1.000,00; contrato assinado." and agr(r)["teto_total"] == 0


def test_extrato_novo_aparece_tambem_quando_nao_ha_valor_provado(tabela):
    tabela({"valor": None})
    c = dict(um(montar([reg()])), valor_dou={"valor": 900.0, "data": "2026-12-22", "texto": "DOU de 22/12/2026"})
    c = C.fechar({"ug": "160285"}, [c], [], HOJE, {"favorecido": True})["contratos"][0]
    assert "DOU de 22/12/2026 traz R$ 900,00" in c["conferido"][0] and "fora do teto" in c["valor_conferir"]


def test_reserva_com_prazo_novo_do_compras_derruba_o_motivo_antigo(tabela):
    tabela(situacao={"em_vigor": False, "fim": "2026-12-10"})
    d1 = montar([reg(fim="2026-12-10")])
    o = agr(montar(RuntimeError("fora"), compras=[linha("00001/2026", "2027-12-10")], anterior=d1, hoje=dt.date(2026, 12, 25)))
    assert o["quantidade"] == 1 and "de 10/12/2026 para 10/12/2027" in o["contratos"][0]["conferido"][0]


def test_registro_so_vale_para_o_id_conferido(tabela):
    tabela({"valor": 250.0})
    assert um(montar([reg(2, numero="00001/2026")]))["valor_global_teto"] == 1000.0


def test_reserva_e_recontagem_partem_do_cadastro_e_mantem_a_conferencia(tabela):
    tabela({"valor": 250.0})
    d1 = montar([reg()])
    amanha = dt.date(2026, 12, 25)
    for r in (montar(RuntimeError("fora"), compras=[], anterior=d1, hoje=amanha), C.recontar(json.loads(json.dumps(d1)), amanha)):
        c = um(r)
        assert (c["valor_global_teto"], c["valor_cadastro"], len(c["conferido"])) == (250.0, 1000.0, 1) and confere(r) == []


def test_prazo_vencido_com_prorrogacao_provada_conta_sem_entrar_nos_vencimentos(tabela):
    tabela(situacao={"em_vigor": True, "prazo": "prazo prorrogado até a entrega", "ate": "2027-01-31", "fim": "2026-09-24"})
    r = montar([reg(fim="2026-09-24"), reg(2)])
    o, c = agr(r), next(c for c in agr(r)["contratos"] if c["numero"] == "00001/2026")
    assert (o["quantidade"], o["vencem_90"], o["teto_total"], c["dias_para_vencer"]) == (2, 1, 2000.0, None)
    assert c["prazo_texto"] == "prazo prorrogado até a entrega" and "cláusula 2.2" in c["conferido"][0] and confere(r) == []
    o = agr(C.recontar(r, dt.date(2027, 2, 1)))  # a prova tem prazo: depois dele, volta a «a conferir»
    assert o["quantidade"] == 1 and "prazo vencido" in o["a_conferir"][0]["motivo"] and "valia até 31/01/2027" in o["a_conferir"][0]["conferido"][0]


def test_situacao_provada_nao_passa_por_cima_de_rescisao_nem_de_mudanca_no_cadastro(tabela):
    tabela(situacao={"em_vigor": True, "prazo": "prazo indeterminado", "fim": None})
    assert agr(montar([reg(fim=None)]))["quantidade"] == 1
    resc = [{"tipo": "Termo de Rescisão", "numero": "1", "data_assinatura": "2026-01-01", "vigencia_inicio": None, "vigencia_fim": None}]
    assert "rescisão" in agr(montar([reg(fim=None, historico=resc)]))["a_conferir"][0]["motivo"]
    o = agr(montar([reg(fim="2026-10-01")]))
    assert o["quantidade"] == 0 and "de indeterminado para 01/10/2026" in o["a_conferir"][0]["conferido"][0]


def test_prazo_vencido_entregue_e_pago_continua_fora_sem_baixa(tabela):
    tabela(situacao={"em_vigor": False, "fim": "2026-12-01"})
    o = agr(montar([reg(fim="2026-12-01")]))
    assert o["quantidade"] == 0 and o["fora"] == [] and o["a_conferir"][0]["motivo"] == "cláusula 2.2. (conferido em 20/12/2026)"


def test_contrato_novo_provado_convive_com_o_antigo_sobreposto(tabela):
    a, b = _agua(1, "2022-01-05", "2027-01-04"), _agua(2, "2026-11-26", "2027-11-26")
    assert agr(montar([a, b]))["quantidade"] == 1
    tabela(situacao={"id": 2, "em_vigor": True, "fim": "2027-11-26"}, n="00002/2026")
    assert agr(montar([a, b]))["quantidade"] == 2


def test_tabela_no_repositorio_tem_o_formato_que_a_rotina_le():
    t = C.vig.tabela()
    for campo, chaves in (("valor_conferido", {"cadastro", "valor"}), ("situacao_conferida", {"em_vigor"})):
        for ug, xs in t[campo].items():
            assert ug in ("160285", "160336", "160529")
            for n, x in xs.items():
                assert {"id", "em", "fim", "termo", "texto"} | chaves <= set(x), n
                assert C.dia(x["em"]) and (x["fim"] is None or C.dia(x["fim"])) and x["texto"].strip()
    # o mesmo gasto não entra duas vezes: o par da rede de energia e o da água
    agr_sit, agr_val = t["situacao_conferida"]["160285"], t["valor_conferido"]["160285"]
    assert agr_sit["21657/2026"]["em_vigor"] and not agr_sit["01954/2025"]["em_vigor"]
    assert agr_val["21657/2026"]["valor"] == agr_val["01954/2025"]["valor"]
    assert t["valor_conferido"]["160529"]["00002/2022"]["valor"] is None
