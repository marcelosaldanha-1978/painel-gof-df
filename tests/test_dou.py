# -*- coding: utf-8 -*-
"""Conferência de publicação no DOU (motor/gof_dou.py) com extratos FICTÍCIOS."""
import datetime as dt
import json

import gof_dou as D
import pytest
from test_contratos import HOJE, agr, confere, montar, reg


def troca(extratos=(), edicoes=None, **k):
    return dict({"versao": 1, "gerado_em": "2026-12-24T11:00:00-03:00", "extratos": list(extratos),
                 "edicoes": edicoes or [{"data": "2026-12-23", "estado": "lido"}, {"data": "2026-12-24", "estado": "lido"}]}, **k)


def ext(numero="1/2026", ato="aditivo", fim="2027-03-01", **k):
    return dict({"ug": "160285", "numero": numero, "ato": ato, "numero_ato": "2/2026", "data_dou": "2026-12-24", "pagina": "30",
                 "vigencia_fim": fim, "valor": None}, **k)


def rodar(tmp_path, d, contratos=("00001/2026",), **k):
    p = tmp_path / "dou.json"
    p.write_text(json.dumps(d), encoding="utf-8")
    return montar([reg(i, n) for i, n in enumerate(contratos, 1)], dou=D.ler(str(p), HOJE), **k)


def test_desligado_nao_deixa_rastro():
    assert D.ler("", HOJE) is None and D.ler(None, HOJE) is None
    assert "dou" not in montar()


def test_prazo_igual_anota_e_prazo_diferente_so_marca(tmp_path):
    c = agr(rodar(tmp_path, troca([ext()])))["contratos"][0]
    assert c["dou"]["texto"] == "Publicado: termo aditivo 00002/2026 no DOU de 24/12/2026, p. 30" and not c["dou"]["conferir"]
    o = agr(rodar(tmp_path, troca([ext(fim="2027-09-01")])))
    c = o["contratos"][0]
    assert c["dou"]["conferir"] and "01/09/2027" in c["dou"]["texto"] and c["vigencia_fim"] == "2027-03-01" and o["quantidade"] == 1


def test_rescisao_sai_das_contagens(tmp_path):
    r = rodar(tmp_path, troca([ext(ato="rescisao", fim=None)]))
    o = agr(r)
    assert o["quantidade"] == 0 and "rescisão publicada no DOU de 24/12/2026" == o["a_conferir"][0]["motivo"]
    assert confere(r) == []
    # um dia sem leitura do DOU não devolve o contrato às contagens; uma leitura boa sem a rescisão devolve
    r = rodar(tmp_path, troca(versao=9), anterior=r)
    assert r["dou"]["estado"] == "nao_lido" and agr(r)["quantidade"] == 0
    assert agr(rodar(tmp_path, troca(), anterior=r))["quantidade"] == 1


def test_valor_do_extrato_do_ultimo_termo_prova_ou_poe_a_conferir(tmp_path):
    c = agr(rodar(tmp_path, troca([ext(valor=1000.0)])))["contratos"][0]
    assert c["valor_provado"] == "DOU" and "valor_conferir" not in c
    r = rodar(tmp_path, troca([ext(valor=1.0)]))
    c = agr(r)["contratos"][0]
    assert "DOU de 24/12/2026, p. 30 traz R$ 1,00" in c["valor_conferir"] and agr(r)["teto_total"] == 0 and confere(r) == []
    # a divergência fica guardada no dia sem leitura do DOU
    assert agr(rodar(tmp_path, troca(versao=9), anterior=r))["contratos"][0].get("valor_conferir")


def test_extrato_anterior_ao_ultimo_termo_nao_serve_de_prova_do_valor(tmp_path):
    x = ext(ato="contrato", valor=1.0, data_dou="2025-12-31")
    assert "valor_conferir" not in agr(rodar(tmp_path, troca([x])))["contratos"][0]


def test_extrato_sem_contrato_na_lista_e_de_outra_ug(tmp_path):
    r = rodar(tmp_path, troca([ext("46/2026", "contrato"), ext("1/2026", ug="160336")]))
    assert [x["numero"] for x in agr(r)["dou_sem_contrato"]] == ["00046/2026"] and "dou" not in agr(r)["contratos"][0]
    assert next(o for o in r["por_omds"] if o["ug"] == "160336")["dou_sem_contrato"][0]["numero"] == "00001/2026"


def test_aviso_de_extrato_sem_contrato_sai_depois_de_sessenta_dias(tmp_path):
    x = ext("46/2026", "contrato", fim="2028-01-01", data_dou="2026-10-01")
    velho = {"ug": "160285", "data_dou": "2026-10-01", "pagina": "9"}
    assert agr(rodar(tmp_path, troca([x], a_ler=[velho])))["dou_sem_contrato"] == []
    novo = dict(velho, data_dou="2026-12-01")
    assert agr(rodar(tmp_path, troca([dict(x, data_dou="2026-12-01")], a_ler=[novo])))["dou_sem_contrato"][1]["texto"] == "DOU de 01/12/2026, p. 9"


def test_numero_repetido_nao_trava_os_dois_contratos(tmp_path):
    r = rodar(tmp_path, troca([ext(ato="rescisao", fim=None)]), contratos=("00001/2026", "00001/2026"))
    assert agr(r)["quantidade"] == 2 and all("mais de um contrato" in c["dou"]["texto"] for c in agr(r)["contratos"])


P1, P2 = "64004000001202600", "64004000002202600"


def _montar(tmp_path, regs, d, hoje=HOJE, **k):
    p = tmp_path / "dou.json"
    p.write_text(json.dumps(dict(d, gerado_em=hoje.isoformat())), encoding="utf-8")
    return montar(regs, dou=D.ler(str(p), hoje), hoje=hoje, **k)


def test_processo_separa_contratos_de_mesmo_numero(tmp_path):
    regs = [dict(reg(1, "00001/2026"), processo=P1), dict(reg(2, "00001/2026"), processo=P2)]
    o = agr(_montar(tmp_path, regs, troca([ext(ato="rescisao", fim=None, processo=P2)])))
    assert [c["id_api"] for c in o["contratos"]] == [1] and o["a_conferir"][0]["id_api"] == 2
    assert "dou" not in o["contratos"][0]


def test_extrato_ambiguo_nao_anula_o_inequivoco(tmp_path):
    regs = [dict(reg(1, "00001/2026"), processo=P1), dict(reg(2, "00001/2026"), processo=P2)]
    o = agr(_montar(tmp_path, regs, troca([ext(ato="apostilamento", data_dou="2026-12-21"),
                                           ext(ato="rescisao", fim=None, processo=P1, data_dou="2026-12-22")])))
    assert [c["id_api"] for c in o["a_conferir"]] == [1] and "mais de um contrato" in o["contratos"][0]["dou"]["texto"]


def test_nota_guardada_acompanha_o_cadastro_e_resiste_a_dia_nao_lido(tmp_path):
    lido, nao = ([{"data": "2026-12-28", "estado": e}] for e in ("lido", "nao_lido"))
    dia = dt.date(2026, 12, 28)
    r = _montar(tmp_path, [reg(1)], troca([ext(fim="2027-09-01")]))
    for ed in (nao, lido):
        r = _montar(tmp_path, [reg(1)], troca((), ed), dia, anterior=r)
        assert agr(r)["contratos"][0]["dou"]["conferir"] and "01/09/2027" in agr(r)["contratos"][0]["dou"]["texto"]
    c = agr(_montar(tmp_path, [reg(1, fim="2027-09-01")], troca((), lido), dia, anterior=r))["contratos"][0]
    assert not c["dou"]["conferir"] and "diferente" not in c["dou"]["texto"]


def test_rescisao_fica_se_o_dia_dela_reaparece_nao_lido(tmp_path):
    ed = [{"data": "2026-12-23", "estado": "lido"}, {"data": "2026-12-24", "estado": "lido"}]
    r = _montar(tmp_path, [reg(1)], troca([ext(ato="rescisao", fim=None)], ed))
    r = _montar(tmp_path, [reg(1)], troca((), [ed[0], {"data": "2026-12-24", "estado": "nao_lido"}]), anterior=r)
    assert agr(r)["quantidade"] == 0


def test_extrato_de_outro_processo_nao_e_deste_contrato(tmp_path):
    o = agr(_montar(tmp_path, [dict(reg(1), processo=P1)], troca([ext(ato="rescisao", fim=None, processo=P2)])))
    assert o["quantidade"] == 1 and o["dou_sem_contrato"] == []
    assert o["contratos"][0]["dou"]["conferir"] and "o processo é diferente do cadastro" in o["contratos"][0]["dou"]["texto"]
    assert agr(_montar(tmp_path, [reg(1)], troca([ext(ato="rescisao", fim=None, processo=P2)])))["quantidade"] == 0


def test_o_que_veio_de_extrato_anterior_a_janela_fica(tmp_path):
    ed = [{"data": "2026-12-24", "estado": "lido"}]
    dia1 = _montar(tmp_path, [reg(1), reg(2)], troca([ext(ato="rescisao", fim=None), ext("2/2026", valor=1.0)], ed))
    amanha = [{"data": "2026-12-28", "estado": "lido"}]
    r = dia1
    for d in (troca((), amanha), troca((), [{"data": "2026-12-28", "estado": "nao_lido"}]), troca((), amanha)):
        r = _montar(tmp_path, [reg(1), reg(2)], d, dt.date(2026, 12, 28), anterior=r)
        assert "rescisão publicada" in agr(r)["a_conferir"][0]["motivo"]
        c = agr(r)["contratos"][0]
        assert c["dou"]["texto"].startswith("Publicado: termo aditivo") and "DOU de 24/12/2026" in c["valor_conferir"]
    r = _montar(tmp_path, [reg(1), reg(2)], troca((), ed + amanha), dt.date(2026, 12, 28), anterior=dia1)
    assert agr(r)["quantidade"] == 2 and "dou" not in agr(r)["contratos"][0]  # dentro da janela, o extrato sumiu: retificado


def test_janela_comeca_no_primeiro_dia_lido(tmp_path):
    """Dia antigo ainda em aberto continua na lista de edições, mas os extratos daquela época já saíram dela."""
    p = tmp_path / "dou.json"
    p.write_text(json.dumps(troca(edicoes=[{"data": "2026-06-01", "estado": "nao_lido"}, {"data": "2026-12-24", "estado": "lido"}])))
    d = D.ler(str(p), HOJE)
    assert d["de"] == "2026-12-24" and "2026-06-01" in d["nao_lidas"]


def test_leitura_parada_nao_passa_por_lida(tmp_path):
    r = rodar(tmp_path, troca(edicoes=[{"data": "2026-12-21", "estado": "lido"}]))
    assert r["dou"]["estado"] == "lido" and r["dou"]["nao_lidas"] == ["2026-12-22", "2026-12-23"]
    assert rodar(tmp_path, troca(edicoes=[{"data": "2026-12-10", "estado": "lido"}]))["dou"]["estado"] == "nao_lido"


def test_valor_do_extrato_antigo_nao_vale_contra_termo_posterior(tmp_path):
    x = reg(1, valor=1500.0)
    x["historico"].append(dict(x["historico"][0], tipo="Termo Aditivo", numero="00003/2026", data_assinatura="2026-12-22", valor_global=1500.0))

    def c(**k):
        return agr(_montar(tmp_path, [x], troca([ext(valor=1000.0, **k)])))["contratos"][0]
    assert "valor_conferir" not in c(data_dou="2026-12-20")
    assert "valor_conferir" not in c()  # termo 2, publicado depois da assinatura do termo 3
    assert "DOU de 24/12/2026" in c(numero_ato="3/2026")["valor_conferir"]


def test_dia_nao_lido_e_dito(tmp_path):
    r = rodar(tmp_path, troca(edicoes=[{"data": "2026-12-23", "estado": "nao_lido"}, {"data": "2026-12-24", "estado": "lido"}]))
    assert r["dou"]["estado"] == "lido" and r["dou"]["nao_lidas"] == ["2026-12-23"] and "extratos" not in r["dou"]


@pytest.mark.parametrize("d", [
    troca(versao=2), troca(gerado_em="2026-12-10T11:00:00-03:00"), troca(gerado_em="2026-12-25T11:00:00-03:00"),
    troca(edicoes=[{"data": "2026-12-24", "estado": "talvez"}]), troca([ext(ato="outro")]), troca([ext(numero="<b>1</b>")]),
    troca([ext(fim="amanhã")]), troca(edicoes=[{"data": "2026-12-24", "estado": "nao_lido"}]), {}, [], None, {"versao": 1}])
def test_velho_fora_do_formato_ou_nada_lido_vira_nao_lido_e_a_montagem_segue(tmp_path, d):
    r = rodar(tmp_path, d)
    assert r["dou"]["estado"] == "nao_lido" and agr(r)["quantidade"] == 1 and "dou" not in agr(r)["contratos"][0]


def test_arquivo_ausente_e_campo_a_mais_nao_passa(tmp_path):
    assert D.ler(str(tmp_path / "nada.json"), HOJE)["estado"] == "nao_lido"
    r = rodar(tmp_path, troca([ext(fornecedor="EMPRESA SECRETA", trecho="<script>")]))
    assert "SECRETA" not in json.dumps(r) and "script" not in json.dumps(r)
