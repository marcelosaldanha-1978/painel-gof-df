# -*- coding: utf-8 -*-
"""
Testes do motor do painel GOF-DF (gof_painel.py).

O que se trava aqui:
- B1 soma por OMDS com UG 160 e 167 separadas e ritmo mensal; NE repetida na entrada aborta;
- portões 3 e 5: o JSON embutido no HTML é idêntico ao dados.json e o hash do rodapé é o do JSON canônico;
- dado embutido com "</script>" não quebra a página;
- o extrato sem pessoa (o que roda na nuvem) reproduz o B1 e não leva favorecido nem texto da NE;
- marcos do encerramento contados em dias úteis, sem os feriados nacionais.
"""
import datetime as dt
import hashlib
import json
import re

import gof_painel as gp
import gof_transparencia as tr
import pytest


def _reg(doc_ug, n, valor, data, nome=None):
    return {"documento": "%s000012026NE%06d" % (doc_ug, n), "valor": valor, "data": data, "_ug": doc_ug,
            "_nome": nome or tr.UGS[doc_ug], "observacao": "texto", "favorecido": "FULANO DE TAL", "modalidade": "12",
            "codigoFavorecido": ""}


# ----------------------------------------------------------------- B1
def test_b1_soma_por_omds_com_160_e_167_separadas_e_ritmo_mensal():
    regs = [_reg("160285", 1, "1.000,00", "10/03/2026"), _reg("160285", 2, "500,50", "20/03/2026"),
            _reg("167285", 3, "99,50", "05/10/2026"), _reg("160529", 4, "10,00", "01/01/2026")]
    b1 = gp.bloco_b1(regs, "2026-11-06")
    agr = next(o for o in b1["omds"] if o["omds"] == "AGR")
    assert (agr["valor160"], agr["valor167"], agr["total"], agr["ne"]) == (1500.5, 99.5, 1600.0, 3)
    assert agr["por_mes"][2] == 1500.5 and agr["por_mes"][9] == 99.5
    assert b1["total"] == 1610.0 and b1["ne"] == 4
    assert {o["omds"] for o in b1["omds"]} == set(gp.OMDS)  # OMDS sem NE aparece com zero


def test_b1_ne_repetida_aborta():
    with pytest.raises(ValueError):
        gp.bloco_b1([_reg("160285", 1, "1,00", "10/03/2026")] * 2, "2026-11-06")


# ----------------------------------------------------------------- HTML (portao 3 e 4)
def _dados_min():
    regs = [_reg("160285", 1, "1.000,00", "10/03/2026")]
    return {"meta": {"versao_motor": gp.VERSAO_MOTOR, "hoje": "2026-11-07",
                     "fontes": [{"nome": "t", "arquivo": "a</script><b>.csv", "sha256": "0" * 64, "data_dado": "2026-11-06"}]},
            "b1": gp.bloco_b1(regs, "2026-11-06")}


def test_html_embute_o_mesmo_json_e_o_hash_do_rodape():
    dados = _dados_min()
    pagina = gp.render_html(dados)
    m = re.search(r'<script type="application/json" id="dados">(.*?)</script>', pagina, re.S)
    assert m, "bloco de dados nao encontrado (fechou o <script> antes da hora?)"
    embutido = json.loads(m.group(1))
    assert embutido == dados
    h = hashlib.sha256(gp.json_canonico(dados).encode("utf-8")).hexdigest()
    assert h in pagina and "__HASH__" not in pagina and "__DADOS__" not in pagina
    assert "http://" not in pagina and "https://" not in pagina  # nenhum pedido externo


# ----------------------------------------------------------------- extrato sem pessoa (o que roda na nuvem)
def test_extrato_sem_pessoa_reproduz_o_b1():
    regs = [_reg("160285", 1, "1.234,56", "10/03/2026"), _reg("167285", 2, "10,00", "05/10/2026"),
            _reg("160529", 3, "1.000.000,01", "01/06/2026")]
    regs[2]["observacao"] = "PREGAO 90023/2025 - AQUISICAO"
    ext = gp.gerar_extrato(regs, "2026-11-06", [])
    t = json.dumps(ext, ensure_ascii=False)
    assert "FULANO" not in t and "texto" not in t and "PREGAO 90023" not in t  # nem favorecido nem descricao
    assert set(ext["ne"][0]) == set(gp.CAMPOS_EXTRATO)
    assert gp.bloco_b1(gp.ler_extrato(ext), "2026-11-06") == gp.bloco_b1(regs, "2026-11-06")


def test_formato_br_ida_e_volta():
    for v in (0.0, 0.01, 1234.56, 1000000.01, 63990398.67):
        assert tr._num(gp._br(v)) == v


def test_encerramento_conta_dias_uteis_sem_feriado_de_20nov():
    g = gp
    e = g.bloco_encerramento(dt.date(2026, 11, 10))
    assert e["marcos"][0]["data"] == "2026-11-25"
    assert e["dias_uteis_ate_limite_ne"] == 10  # 11 a 25/11, sem sábados, domingos e 20/11
    assert e["ne60"] is None
    depois = g.bloco_encerramento(dt.date(2026, 11, 26), {"total": {"mais60_valor": 1.0}, "por_omds": {}, "ne": [{"ne": "x"}] * 12})
    assert depois["marcos"][0]["vencido"] is True and depois["marcos"][1]["vencido"] is False
    assert len(depois["ne60"]["maiores"]) == 10
