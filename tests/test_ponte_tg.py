# -*- coding: utf-8 -*-
"""Testes da ponte do TG (motor/gof_ponte_tg.py) com dados sintéticos, sem pessoa."""
import datetime as dt

import gof_ponte_tg as pt
import pytest

NE1 = "160336000012026NE000003"
NE2 = "160336000012026NE000004"


def emissao(*linhas):
    cab = "UG\tnome\tNE\tdia\t522920101\t522920102\t522920104\t622920101\t622920102\t622920103\t622920104\n"
    return cab + "".join("\t".join(f'"{c}"' for c in ln) + "\n" for ln in linhas)


def info(*linhas):
    return "".join("\t".join(f'"{c}"' for c in ln) + "\n" for ln in linhas)


def ln_info(ne, item23, chave="16033606000942026 - UASG MINUTA: 160336"):
    return ["2026", "160336", "BASE", "06", "DISPENSA", ne, chave, "descricao", item23, item23]


def test_agrega_varias_linhas_por_ne():
    # mesma NE: linha do dia de emissao + linha «NAO SE APLICA» que move a liquidar -> pago
    e = emissao(["160336", "BASE", NE1, "29/01/2026", "3.596,23", "", "", "3.596,23", "", "", ""],
                ["160336", "BASE", NE1, "NAO SE APLICA", "", "", "", "(3.596,23)", "0,00", "0,00", "3.596,23"])
    ag = pt.agregar_emissao(e)
    assert ag[NE1]["dia"] == "29/01/2026"
    assert ag[NE1]["liq"] == 3596.23
    assert ag[NE1]["e101"] == 3596.23


def test_anulacao_entra_negativa():
    e = emissao(["160336", "BASE", NE1, "29/01/2026", "3.300,00", "", "(3.300,00)", "0,00", "", "", ""])
    assert pt.agregar_emissao(e)[NE1]["e104"] == -3300.0


def test_montar_entradas_formato_do_gerador():
    e = emissao(["160336", "BASE", NE1, "29/01/2026", "1.000,00", "", "", "1.000,00", "", "", ""])
    liq, cha = pt.montar_entradas(e, info(ln_info(NE1, "1.000,00")))
    # o gerador usa num(): o valor tem de vir com virgula decimal
    assert pt.num(liq[NE1]["empenhado_liquido_6229201"]) == 1000.0
    assert liq[NE1]["modalidade"] == "06"
    assert cha[NE1]["item23"] == 1000.0


def test_ne_com_liquido_sem_informacao_aborta():
    e = emissao(["160336", "BASE", NE1, "29/01/2026", "10,00", "", "", "10,00", "", "", ""],
                ["160336", "BASE", NE2, "29/01/2026", "5,00", "", "", "5,00", "", "", ""])
    with pytest.raises(ValueError, match="sem informação complementar"):
        pt.montar_entradas(e, info(ln_info(NE1, "10,00")))


def test_ne_sem_dia_de_emissao_aborta():
    e = emissao(["160336", "BASE", NE1, "NAO SE APLICA", "", "", "", "10,00", "", "", ""])
    with pytest.raises(ValueError, match="sem dia"):
        pt.agregar_emissao(e)


def test_arquivo_vazio_aborta():
    with pytest.raises(ValueError, match="vazio"):
        pt.montar_entradas(emissao(), info())


def test_escolher_par_mais_recente_completo():
    nomes = ["2026-11-20_emissao_sem_pessoa.tsv", "2026-11-20_info_complementar.tsv",
             "2026-11-24_emissao_sem_pessoa.tsv",  # par incompleto: ignorado
             "outro.txt"]
    assert pt.escolher_par(nomes) == "2026-11-20"
    assert pt.escolher_par(["x.tsv"]) is None


def test_dia_util_anterior():
    assert pt.dia_util_anterior(dt.date(2026, 11, 20)) == dt.date(2026, 11, 19)  # sexta -> quinta
    assert pt.dia_util_anterior(dt.date(2026, 11, 23)) == dt.date(2026, 11, 20)  # segunda -> sexta


def test_extrato_da_ponte_sem_vinculo_nem_texto():
    import gof_extrato_tg as ext

    e = emissao(["160336", "BASE", NE1, "29/01/2026", "1.000,00", "", "", "1.000,00", "", "", ""])
    liq, cha = pt.montar_entradas(e, info(ln_info(NE1, "1.000,00")))
    extrato = ext.gerar(liq, cha, "2026-11-23", [])
    assert extrato["total_item23"] == 1000.0
    assert list(extrato["ne"][0]) == list(ext.CAMPOS)


# ---------------------------------------------------------------- P-019: Emissão lida pelo código da conta

def emissao_contas(contas, *linhas):
    cab = "UG\tnome\tNE\tdia\t" + "\t".join(contas) + "\n"
    return cab + "".join("\t".join(f'"{c}"' for c in ln) + "\n" for ln in linhas)


def _liq(texto, dia="2027-01-04"):
    return pt.liquidacao(pt.agregar_emissao(texto), dia)["total"]


def test_p019_colunas_em_outra_ordem_dao_o_mesmo_resultado():
    a = emissao(["160336", "BASE", NE1, "29/01/2026", "1.000,00", "50,00", "(10,00)", "600,00", "40,00", "100,00", "300,00"])
    b = emissao_contas(["622920104", "622920103", "522920104", "622920102", "522920101", "622920101", "522920102"],
                       ["160336", "BASE", NE1, "29/01/2026", "300,00", "100,00", "(10,00)", "40,00", "1.000,00", "600,00", "50,00"])
    assert pt.agregar_emissao(a) == pt.agregar_emissao(b)
    assert pt.agregar_emissao(a)[NE1]["liq"] == 1040.0 and pt.agregar_emissao(a)[NE1]["e104"] == -10.0


def test_p019_virada_contas_105_e_107_entram_na_soma_e_na_liquidacao():
    # lançamento de encerramento: o saldo a liquidar passa para a 105 e o liquidado a pagar para a 107
    e = emissao_contas(["522920101", "622920101", "622920103", "622920104", "622920105", "622920107"],
                       ["160336", "BASE", NE1, "29/01/2026", "1.000,00", "600,00", "100,00", "300,00", "", ""],
                       ["160336", "BASE", NE1, "NAO SE APLICA", "", "(600,00)", "(100,00)", "", "600,00", "100,00"])
    v = pt.agregar_emissao(e)[NE1]
    assert (v["liq"], v["c101"], v["c103"], v["c105"], v["c107"]) == (1000.0, 0.0, 0.0, 600.0, 100.0)
    t = _liq(e)
    assert (t["empenhado"], t["a_liquidar"], t["liquidado"]) == (1000.0, 600.0, 400.0)
    liquido, chaves = pt.montar_entradas(e, info(ln_info(NE1, "1.000,00")))
    assert liquido[NE1]["empenhado_liquido_6229201"] == "1000,00" and chaves[NE1]["item23"] == 1000.0


def test_p019_conta_ausente_vale_zero():
    # o TG só traz coluna com valor: em janeiro a Emissão pode vir só com 522920101 e 622920101
    e = emissao_contas(["522920101", "622920101"], ["160336", "BASE", NE1, "04/01/2027", "250,00", "250,00"])
    v = pt.agregar_emissao(e)[NE1]
    assert (v["e101"], v["liq"], v["c101"], v["c104"], v["c107"]) == (250.0, 250.0, 250.0, 0.0, 0.0)
    assert _liq(e, "2027-01-05")["a_liquidar"] == 250.0


def test_p019_conta_106_e_a_liquidar_e_conta_desconhecida_vira_ressalva():
    e = emissao_contas(["622920106", "622920109"], ["160336", "BASE", NE1, "29/01/2026", "70,00", "30,00"])
    v = pt.agregar_emissao(e)[NE1]
    assert v["liq"] == 100.0 and v["c106"] == 70.0 and v["outras"] == {"622920109": 30.0}
    r = pt.liquidacao(pt.agregar_emissao(e), "2027-01-04")
    assert r["total"]["empenhado"] == 100.0 and r["total"]["a_liquidar"] == 70.0 and r["total"]["liquidado"] == 0.0
    assert "622920109 (R$ 30,00)" in r["ressalva_contas"]
    assert "ressalva_contas" not in pt.liquidacao(pt.agregar_emissao(emissao(
        ["160336", "BASE", NE1, "29/01/2026", "10,00", "", "", "10,00", "", "", ""])), "2026-12-01")


def test_p019_sem_cabecalho_de_contas_aborta():
    sem = "\t".join(["160336", "BASE", NE1, "29/01/2026", "10,00", "", "", "10,00", "", "", ""]) + "\n"
    with pytest.raises(ValueError, match="cabeçalho"):
        pt.agregar_emissao(sem)
    with pytest.raises(ValueError, match="6229201"):
        pt.agregar_emissao(emissao_contas(["522920101"], ["160336", "BASE", NE1, "29/01/2026", "10,00"]))
    with pytest.raises(ValueError, match="repetida"):
        pt.agregar_emissao(emissao_contas(["622920101", "622920101"], ["160336", "BASE", NE1, "29/01/2026", "1,00", "1,00"]))


def test_p019_linha_curta_aborta_e_dado_nao_vira_cabecalho():
    curta = emissao_contas(["522920101", "622920101"]).rstrip("\n") + "\n" + "\t".join(["160336", "BASE", NE1, "29/01/2026", "10,00"]) + "\n"
    with pytest.raises(ValueError, match="mais curta"):
        pt.agregar_emissao(curta)
    # código de conta numa célula de dado, sem cabeçalho antes, não vira cabeçalho
    with pytest.raises(ValueError, match="cabeçalho"):
        pt.agregar_emissao("\t".join(["160336", "BASE", NE1, "29/01/2026", "622920101", "10,00"]) + "\n")
    # código de conta nas 4 primeiras colunas não conta como coluna de valor
    with pytest.raises(ValueError, match="cabeçalho"):
        pt.agregar_emissao("622920101\tnome\tNE\tdia\n" + "\t".join(["160336", "BASE", NE1, "29/01/2026"]) + "\n")


CONTAS_HOJE = ["522920101", "522920102", "522920104", "622920101", "622920102", "622920103", "622920104"]


def test_p019_leiaute_real_do_encerramento_colunas_novas_no_fim():
    """Leiaute medido com o exercício fechado (LOG-076): as 7 contas de hoje e, no FIM, a 622920105 e a 622920107.
    No código anterior (leitura por posição) este teste falha pelo COMPORTAMENTO: o líquido saía 300,00, não 1.000,00."""
    e = emissao_contas(CONTAS_HOJE + ["622920105", "622920107"],
                       ["160336", "BASE", NE1, "29/01/2026", "1.000,00", "", "", "0,00", "", "0,00", "300,00", "600,00", "100,00"])
    v = pt.agregar_emissao(e)[NE1]
    assert v["liq"] == 1000.0
    t = _liq(e)
    assert (t["empenhado"], t["a_liquidar"], t["liquidado"]) == (1000.0, 600.0, 400.0)
    assert pt.montar_entradas(e, info(ln_info(NE1, "1.000,00")))[0][NE1]["empenhado_liquido_6229201"] == "1000,00"


def test_p019_identidade_5229_x_6229_por_ne_e_mutacao():
    """Portão provado com mutação (lição do LOG-218): dado válido passa; valor deslocado entre duas NE, que mantém o
    total e por isso passa pela conferência com o item 23, vira ressalva."""
    bom = emissao(["160336", "BASE", NE1, "29/01/2026", "1.000,00", "200,00", "(100,00)", "600,00", "", "100,00", "400,00"],
                  ["160336", "BASE", NE2, "30/01/2026", "500,00", "", "", "500,00", "", "", ""])
    r = pt.liquidacao(pt.agregar_emissao(bom), "2026-12-01")
    assert "ressalva_identidade" not in r and r["total"]["empenhado"] == 1600.0
    mutado = emissao(["160336", "BASE", NE1, "29/01/2026", "1.000,00", "200,00", "(100,00)", "500,00", "", "100,00", "400,00"],
                     ["160336", "BASE", NE2, "30/01/2026", "500,00", "", "", "600,00", "", "", ""])
    m = pt.liquidacao(pt.agregar_emissao(mutado), "2026-12-01")
    assert m["total"]["empenhado"] == 1600.0  # o total não mudou: só a conferência por NE enxerga
    assert m["ressalva_identidade"].startswith("2 de 2 NE")
    # diferença de 1 centavo acusa; outra conta 5229201xx no cabeçalho desliga a conferência (identidade não medida)
    centavo = emissao(["160336", "BASE", NE1, "29/01/2026", "10,00", "", "", "10,01", "", "", ""])
    assert "ressalva_identidade" in pt.liquidacao(pt.agregar_emissao(centavo), "2026-12-01")
    outra = emissao_contas(["522920101", "522920103", "622920101"], ["160336", "BASE", NE1, "29/01/2026", "10,00", "5,00", "99,00"])
    assert pt.agregar_emissao(outra)[NE1]["confere_5229"] is None
    assert "não aplicada" in pt.liquidacao(pt.agregar_emissao(outra), "2026-12-01")["ressalva_identidade"]  # não desliga calada
    assert NE1 in m["ressalva_identidade"]


def test_p019_ressalvas_chegam_ao_rodape_da_pagina():
    import gof_painel as gp
    assert "ressalva_contas" in open(gp.__file__, encoding="utf-8").read()
    js = (pt.Path(gp.__file__).parent / "gof_painel_v24.js").read_text(encoding="utf-8")
    assert "LQ.ressalva_contas" in js and "LQ.ressalva_identidade" in js  # junto do cartão de liquidação, não só no rodapé
