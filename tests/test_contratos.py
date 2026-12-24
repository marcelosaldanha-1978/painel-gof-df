# -*- coding: utf-8 -*-
"""Bloco contratos (motor/gof_contratos.py) com registros FICTÍCIOS da página pública, do Compras.gov.br e do PNCP."""
import datetime as dt
import json
import time
from pathlib import Path

import gof_config as cfg
import gof_contratos as C
import gof_http as cap
import pytest
import recalculo_independente as ri

HOJE = dt.date(2026, 12, 24)
CNPJ = "00.000.000/0001-00"
CTL = "00394452000103-2-000007/2026"
VAZIO = {"lido_em": "2026-12-09", "contratos": {}}


def termo_h(fim, numero="00002/2026", tipo="Termo Aditivo", assinado="2026-12-20", valor=None):
    return {"tipo": tipo, "numero": numero, "data_assinatura": assinado, "vigencia_inicio": None, "vigencia_fim": fim,
            "valor_global": valor}


def reg(id_=1, numero=None, fim="2027-03-01", valor=1000.0, ug="160285", **k):
    """Contrato como gof_pagina_publica o entrega."""
    numero = numero or "%05d/2026" % id_
    r = {"id": id_, "numero": numero, "tipo": "Contrato", "ug": ug, "ug_origem": ug, "situacao": "Ativo",
         "receita_despesa": "Despesa", "objeto": "AQUISICAO FICTICIA", "categoria": "Compras", "modalidade": "Pregão",
         "licitacao_numero": "00001/2026", "amparo_legal": "LEI 14.133/2021",
         "fornecedor": {"nome": "EMPRESA FICTICIA LTDA", "cnpj_cpf_idgener": CNPJ}, "vigencia_inicio": "2026-01-01",
         "vigencia_fim": fim, "indeterminado": fim is None, "valor_global": valor, "controle_pncp": None,
         "historico": [termo_h(fim, numero, "Contrato", "2026-01-01", valor)], "garantias": [], "empenhos": [], "itens": [],
         "responsaveis": []}
    return dict(r, **k)


def linha(numero="00001/2026", fim="2027-03-01", ug="160285", ni="00000000000100", valor=1000.0, **k):
    """Registro do Compras.gov.br (dados abertos, modulo-contratos)."""
    r = {"codigoUnidadeGestora": ug, "codigoUnidadeGestoraOrigemContrato": ug, "receitaDespesa": "D", "numeroContrato": numero,
         "nomeTipo": "Contrato", "nomeCategoria": "Compras", "nomeModalidadeCompra": "Pregão", "idCompra": "16028505000012026",
         "niFornecedor": ni, "nomeRazaoSocialFornecedor": "EMPRESA FICTICIA LTDA", "objeto": "AQUISICAO FICTICIA",
         "dataVigenciaInicial": "2026-01-01T00:00:00", "dataVigenciaFinal": fim and fim + "T00:00:00", "valorGlobal": valor,
         "dataHoraInclusao": "2026-12-24T10:00:00", "numeroControlePncpContrato": None, "numeroControlePncpCompra": None,
         "contratoExcluido": False}
    return dict(r, **k)


def termo(fim, numero="00002/2026", tipo="Termo Aditivo", assinado="2026-12-20"):
    return {"tipoTermoContratoNome": tipo, "numeroTermoContrato": numero, "dataAssinatura": assinado, "dataVigenciaFim": fim}


def _ou_erro(x):
    if isinstance(x, Exception):
        raise x
    return x


def montar(regs=(), compras=None, termos=None, fichas=None, origem=None, hoje=HOJE, anterior=None, **k):
    """`regs` e `compras`: lista do AGR ou uma exceção (a fonte caiu em todas as OMDS). Sem `compras`, ele repete os `regs`."""
    if compras is None:
        compras = [] if isinstance(regs, Exception) else [
            linha(r["numero"], r["vigencia_fim"], valor=r["valor_global"], numeroControlePncpContrato=r["controle_pncp"],
                  ni=r["fornecedor"]["cnpj_cpf_idgener"]) for r in regs]

    def ler_termos(c):
        return _ou_erro((termos or {}).get(c, []))

    def ficha(id_):
        return _ou_erro((fichas or {}).get(id_, RuntimeError("sem resposta")))
    fontes = C.Fontes(lista=lambda ug: _ou_erro(regs) if isinstance(regs, Exception) or ug == "160285" else [],
                      ficha=ficha, compras=lambda a, b, h: _ou_erro(compras) if isinstance(compras, Exception) or a == "160285" else [],
                      pncp=lambda: C.Pncp(termos=ler_termos, origem=lambda c, q: _ou_erro(origem or (None, ""))))
    return C.montar(hoje, anterior, fontes, guardado=k.pop("guardado", VAZIO), **k)


def agr(r):
    return next(o for o in r["por_omds"] if o["ug"] == "160285")


def um(r):
    o = agr(r)
    assert len(o["contratos"]) == 1, o
    return o["contratos"][0]


def confere(r):
    """Recálculo independente que a montagem roda antes de publicar."""
    return ri.conferir_v24({"contratos": r, "meta": {"hoje": r["contado_em"]}})


def motivo(r):
    o = agr(r)
    assert o["contratos"] == [] and len(o["a_conferir"]) == 1, o
    return o["a_conferir"][0]["motivo"]


# ---------------------------------------------------------------- caminho principal
def test_lista_publica_manda_e_fontes_iguais_nao_geram_nota():
    r = montar([reg()])
    c, o = um(r), agr(r)
    assert c["notas"] == [] and c["marcas"] == [] and c["dias_para_vencer"] == 67 and c["vigencia"]["termo"] == "contrato original"
    assert (o["quantidade"], o["vencem_90"], o["teto_total"], o["coleta"]) == (1, 1, 1000.0, "2026-12-24")
    assert r["data_coleta"] == r["contado_em"] == "2026-12-24" and r["ressalvas"] == [] and r["lidas"] == 3
    assert confere(r) == []


def test_receita_nao_entra():
    assert agr(montar([reg(), reg(2, receita_despesa="Receita")]))["quantidade"] == 1


def test_mesmo_numero_com_dois_instrumentos_conta_os_dois():
    outro = {"nome": "OUTRA LTDA", "cnpj_cpf_idgener": "11.111.111/0001-11"}
    r = montar([reg(1, "00009/2026"), reg(2, "00009/2026", valor=50.0, fornecedor=outro)])
    assert agr(r)["quantidade"] == 2 and agr(r)["teto_total"] == 1050.0 and all(c["notas"] == [] for c in agr(r)["contratos"])
    assert confere(r) == []


def test_prazo_vencido_e_indeterminado_saem_das_contagens_sem_baixa():
    o = agr(montar([reg(1, fim="2026-12-23"), reg(2, fim="2026-12-24"), reg(3, fim=None)]))
    assert [c["numero"] for c in o["contratos"]] == ["00002/2026"] and o["vencem_90"] == 1 and o["teto_total"] == 1000.0
    motivos = {c["numero"]: c["motivo"] for c in o["a_conferir"]}
    assert "vencido em 23/12/2026 e situação ainda «Ativo»" in motivos["00001/2026"]
    assert "indeterminado" in motivos["00003/2026"] and o["fora"] == []


# ---------------------------------------------------------------- conferência com Compras e PNCP
def test_prazo_maior_em_outra_fonte_e_marcado_e_nao_muda_o_prazo():
    c = um(montar([reg()], [linha(fim="2027-12-01")]))
    assert c["vigencia_fim"] == "2027-03-01" and c["marcas"] == [["prazo a conferir", "orange"]] and "01/12/2027" in c["notas"][0]
    c = um(montar([reg(fim="2027-01-05", controle_pncp=CTL)], termos={CTL: [termo("2027-05-10")]}))
    assert c["vigencia_fim"] == "2027-01-05" and "PNCP registra fim em 10/05/2027 (TA 00002/2026, de 20/12/2026)" in c["notas"][0]


def test_compras_atrasado_ou_com_outro_valor_vira_nota():
    c = um(montar([reg()], [linha(fim="2026-03-01", valor=1500.5)]))
    assert c["vigencia_fim"] == "2027-03-01" and c["valor_global_teto"] == 1000.0 and c["marcas"] == []
    assert "01/03/2026" in c["notas"][0] and "R$ 1.500,50" in c["notas"][1]


def test_valor_nulo_no_compras_nao_e_zero():
    assert um(montar([reg()], [linha(valor=None)]))["notas"] == []


def test_registro_excluido_ausente_ou_de_outro_fornecedor_no_compras():
    assert "excluído" in um(montar([reg()], [linha(contratoExcluido=True)]))["notas"][0]
    assert um(montar([reg()], []))["notas"] == ["Não localizado no Compras.gov.br."]
    # mesmo número, outro fornecedor: o prazo dele não pode ser usado
    c = um(montar([reg()], [linha(fim="2029-01-01", ni="11111111000111")]))
    assert c["notas"] == ["Não localizado no Compras.gov.br com este fornecedor."] and c["marcas"] == []


def test_compras_fora_do_ar_e_dito_e_nao_acusa_contrato_ausente():
    r = montar([reg()], RuntimeError("503"))
    assert um(r)["notas"] == [] and "Compras.gov.br não respondeu (DF, AGR, AGSP)" in r["ressalvas"][0]


# ---------------------------------------------------------------- rescisão
def test_rescisao_no_pncp_fica_guardada_quando_ele_cai_e_sai_quando_ele_desmente():
    x = [reg(fim="2027-01-05", controle_pncp=CTL)]
    d1 = montar(x, termos={CTL: [termo(None, tipo="Termo de Rescisão")]})
    assert "rescisão de 20/12/2026 no PNCP" in motivo(d1)
    d2 = montar(x, termos={CTL: RuntimeError("tempo")}, anterior=d1, hoje=dt.date(2026, 12, 25))
    assert "rescisão" in motivo(d2) and "PNCP: 1 consulta(s) sem resposta" in d2["ressalvas"][0]
    assert agr(montar(x, anterior=d2, hoje=dt.date(2026, 12, 26)))["quantidade"] == 1


def test_rescisao_no_historico_da_pagina():
    x = reg()
    x["historico"].append(termo_h(None, tipo="Termo de Rescisão"))
    assert "rescisão no histórico" in motivo(montar([x]))


# ---------------------------------------------------------------- valor
def test_valor_com_casas_decimais_a_mais_que_as_ne_sai_do_teto():
    x = reg(valor=844020000.0, empenhos=[{"ug": "167285", "ne": "2026NE000023"}])
    r = montar([x, reg(2)], tg={"167285000012026NE000023": 844020.0})
    o, c = agr(r), next(c for c in agr(r)["contratos"] if c["numero"] == "00001/2026")
    assert "R$ 844.020.000,00" in c["valor_conferir"] and "R$ 844.020,00 no Tesouro Gerencial" in c["valor_conferir"]
    assert o["quantidade"] == 2 and o["teto_total"] == 1000.0 and o["valor_a_conferir"] == 1
    assert confere(r) == []


def test_empenho_parcial_ou_maior_nao_acusa_o_valor():
    for ne, prova, nota in ((100.0, "NE parcial", 0), (400.0, "NE parcial", 0), (1000.0, "NE", 0), (1200.0, "NE parcial", 1)):
        c = um(montar([reg(empenhos=[{"ug": "160285", "ne": "2026NE000001"}])], tg={"160285000012026NE000001": ne}))
        assert "valor_conferir" not in c and c["valor_provado"] == prova and len(c["notas"]) == nota, ne


def _ne(*anos):
    return [{"ug": "160285", "ne": "%dNE%06d" % (a, i)} for i, a in enumerate(anos, 1)]


def test_empenhos_de_um_ano_acima_do_valor_global_saem_do_teto_e_de_varios_anos_nao():
    tg = {"160285000012026NE000001": 900.0, "160285000012026NE000002": 700.0, "160285000012025NE000003": 900.0}
    c = um(montar([reg(empenhos=_ne(2026, 2026))], tg=tg))
    assert "as NE de 2026 vinculadas somam R$ 1.600,00 no Tesouro Gerencial, mais que o valor global" in c["valor_conferir"]
    assert "valor_conferir" not in um(montar([reg(empenhos=[*_ne(2026), {"ug": "160285", "ne": "2025NE000003"}])], tg=tg))


def test_valor_a_conferir_fica_quando_a_prova_some_e_sai_quando_o_cadastro_muda_ou_e_confirmado():
    def x(v=844020000.0):
        return [reg(valor=v, empenhos=_ne(2026)), reg(2)]

    def c1(r):
        return next(c for c in agr(r)["contratos"] if c["numero"] == "00001/2026")
    d1 = montar(x(), tg={"160285000012026NE000001": 844020.0})
    d2 = montar(x(), tg={}, anterior=d1, hoje=dt.date(2027, 1, 4))  # a NE do exercício saiu do TG
    d3 = montar(FORA, [linha("00001/2026", valor=844020000.0), linha("00002/2026")], tg={}, anterior=d2, hoje=dt.date(2027, 1, 5))
    for r in (d1, d2, d3):
        assert c1(r)["valor_conferir"] == c1(d1)["valor_conferir"] and agr(r)["teto_total"] == 1000.0
    assert "valor_conferir" not in c1(montar(x(844020.0), tg={}, anterior=d3)) \
        and "valor_conferir" not in c1(montar(x(), tg={"160285000012026NE000001": 844020000.0}, anterior=d3))


def test_dou_igual_nao_apaga_a_prova_das_ne_que_sairam_do_tg():
    def c(tg, antes, doc=1000.0):
        x = {"valor_global_teto": 1000.0, "empenhos": _ne(2026), "valor_dou": {"valor": doc, "texto": "DOU", "data": "2026-12-23"}}
        C.conferir_valor(x := dict(x, **antes), tg, HOJE)
        return x
    d1 = c({"160285000012026NE000001": 2500.0}, {})
    antes = {k: d1[k] for k in ("valor_conferir", "valor_conferir_de", "valor_conferir_ano")}
    assert "as NE de 2026" in c({}, antes)["valor_conferir"]
    x = {"empenhos": _ne(2026, 2027)}  # em janeiro o TG só traz a NE nova, que não desmente nada
    d2 = c({"160285000012027NE000002": 137.0}, dict(antes, **x))
    assert "as NE de 2026" in d2["valor_conferir"] and d2["valor_conferir_ano"] == "2026"
    assert "valor_conferir" not in c({"160285000012026NE000001": 500.0}, antes)


def test_extrato_guardado_nao_vale_depois_de_termo_mais_novo():
    for termo, acusa in (("2026-12-20", True), ("2026-12-22", False)):
        c = {"valor_global_teto": 1000.0, "ultimo_termo": termo, "valor_dou": {"valor": 800.0, "texto": "DOU", "data": "2026-12-21"}}
        C.conferir_valor(c, {}, HOJE)
        assert ("valor_conferir" in c) == acusa and c["valor_provado"] is None


def test_valor_conferido_na_tabela_volta_ao_teto(monkeypatch):
    tab = dict(C.vig.tabela(), valor_conferido={"160285": {"00001/2026": {"valor": 1000.0, "prova": "contrato assinado"}}})
    monkeypatch.setattr(C.vig, "tabela", lambda: tab)
    for v, teto in ((1000.0, 1000.0), (1000000.0, 0)):  # vale para o valor conferido, não para o que vier depois
        assert agr(montar([reg(valor=v, empenhos=_ne(2026))], tg={"160285000012026NE000001": v * 5}))["teto_total"] == teto


def test_historico_que_desmente_o_valor_global():
    h = [termo_h("2027-03-01", tipo="Contrato", valor=45767.36), termo_h("2027-03-01", valor=15835.49)]
    c = um(montar([reg(valor=15835.49, historico=h)]))
    assert "caiu de R$ 45.767,36 para R$ 15.835,49 no último termo" in c["valor_conferir"]
    h = [termo_h("2027-03-01", tipo="Contrato", valor=1300.0), dict(termo_h("2027-03-01", valor=1325.67), acrescimo=1904.29)]
    assert "acréscimo de R$ 1.904,29, maior que o valor global" in um(montar([reg(valor=1325.67, historico=h)]))["valor_conferir"]
    h = [termo_h("2027-03-01", tipo="Contrato", valor=1000.0), dict(termo_h("2027-03-01", valor=800.0), acrescimo=None)]
    assert "valor_conferir" not in um(montar([reg(valor=800.0, historico=h)]))


def test_valores_tg_soma_exercicio_e_restos_a_pagar(tmp_path):
    for p, d in (("encerramento/rp_por_ano.json", {"por_ne": [{"ne": "A", "inscrito": 5}, {"ne": "A", "inscrito": 2}]}),
                 ("execucao/ultimo.json", {"ne": [{"documento": "B", "valor": 3}]})):
        (tmp_path / p).parent.mkdir()
        (tmp_path / p).write_text(json.dumps(d), encoding="utf-8")
    assert C.valores_tg(tmp_path) == {"A": 7.0, "B": 3.0} and C.valores_tg(tmp_path / "nada") == {}


def _item(id_, preco, valor=1000.0, **k):
    return reg(id_, valor=valor, itens=[{"item": "MANUTENÇÃO PREDIAL", "unitario": preco}], **k)


def test_preco_do_item_dez_vezes_o_da_mesma_licitacao_sai_do_teto():
    o = agr(montar([_item(1, 0.796), _item(2, 0.796), _item(3, 7.96, 29456592.92)]))
    assert o["teto_total"] == 2000.0 and o["valor_a_conferir"] == 1
    c = next(c for c in o["contratos"] if c["numero"] == "00003/2026")
    assert "R$ 7,96, e em 2 outros contratos" in c["valor_conferir"] and "R$ 0,796" in c["valor_conferir"]


def test_preco_so_compara_com_o_mesmo_fornecedor_licitacao_e_repeticao():
    outra = {"nome": "OUTRA LTDA", "cnpj_cpf_idgener": "11.111.111/0001-11"}
    assert C.precos_fora([_item(1, 0.796), _item(2, 7.96)]) == {}                                      # uma referência só
    assert C.precos_fora([_item(1, 0.796), _item(2, 0.796), _item(3, 7.96, fornecedor=outra)]) == {}
    assert C.precos_fora([_item(1, 0.796), _item(2, 0.796), _item(3, 7.96, licitacao_numero="00002/2026")]) == {}
    assert C.precos_fora([_item(1, 0.796), _item(2, 0.796), _item(3, 5.5)]) == {}                      # não é casa decimal
    assert C.precos_fora([_item(1, 0.8), _item(2, 0.8), _item(3, 8.0), _item(4, 8.0)]) == {}           # preço que se repete


# ---------------------------------------------------------------- sobreposição
def _agua(id_, inicio, fim, **k):
    return reg(id_, fim=fim, vigencia_inicio=inicio, objeto="SERVICO CONTINUADO DE AGUA E ESGOTO", categoria="Serviços", **k)


def test_sobreposicao_conta_o_que_tem_empenho_mais_recente():
    a = _agua(1, "2017-12-11", "2099-12-31", empenhos=_ne(2024, 2025))
    b = _agua(2, "2025-11-06", "2030-11-06", empenhos=_ne(2025, 2026))
    o = agr(montar([a, b]))
    assert [c["numero"] for c in o["contratos"]] == ["00002/2026"] and "empenho mais recente" in o["a_conferir"][0]["motivo"]
    c = _agua(3, "2026-01-01", "2031-01-01", empenhos=_ne(2027))
    o = agr(montar([a, b, c]))  # em cadeia: o motivo aponta o que de fato conta
    assert [x["numero"] for x in o["contratos"]] == ["00003/2026"] and all("00003/2026" in x["motivo"] for x in o["a_conferir"])
    b2 = dict(b, valor_global=100.0, empenhos=_ne(2026))
    o = agr(montar([a, b2], tg={"160285000012026NE000001": 500.0}))
    assert "o valor dele também está a conferir" in o["a_conferir"][0]["motivo"]
    a["empenhos"], b["empenhos"] = _ne(2024, 2026), _ne(2025)
    assert [c["numero"] for c in agr(montar([a, b]))["contratos"]] == ["00001/2026"]


def test_servico_continuo_sobreposto_conta_so_o_mais_antigo():
    o = agr(montar([_agua(1, "2022-01-05", "2027-01-04"), _agua(2, "2026-11-26", "2027-11-26")]))
    assert [c["numero"] for c in o["contratos"]] == ["00001/2026"] and o["teto_total"] == 1000.0
    assert "sobreposição com o contrato 00001/2026" in o["a_conferir"][0]["motivo"]
    # sem período em comum, de outro fornecedor ou de escopo: não é sobreposição
    assert agr(montar([_agua(1, "2022-01-05", "2027-01-04"), _agua(2, "2027-01-04", "2028-01-04")]))["quantidade"] == 2
    outra = {"nome": "OUTRA LTDA", "cnpj_cpf_idgener": "11.111.111/0001-11"}
    assert agr(montar([_agua(1, "2022-01-05", "2027-01-04"), _agua(2, "2026-11-26", "2027-11-26", fornecedor=outra)]))["quantidade"] == 2
    assert agr(montar([reg(1), reg(2, vigencia_inicio="2026-02-01")]))["quantidade"] == 2


def test_sobreposicao_conferida_na_tabela_volta_a_contar(monkeypatch):
    tab = dict(C.vig.tabela(), sobreposicao_conferida={"160285": {"00002/2026": "processo conferido"}})
    monkeypatch.setattr(C.vig, "tabela", lambda: tab)
    assert agr(montar([_agua(1, "2022-01-05", "2027-01-04"), _agua(2, "2026-11-26", "2027-11-26")]))["quantidade"] == 2


# ---------------------------------------------------------------- quem sai da lista
def _dia1(n=4):
    return montar([reg(i) for i in range(1, n + 1)])


def test_encerrado_sai_com_a_prova_da_ficha_e_some_depois_de_sessenta_dias():
    resto = [reg(i) for i in (2, 3, 4)]
    d2 = montar(resto, fichas={1: reg(1, situacao="Encerrado")}, anterior=_dia1(), hoje=dt.date(2026, 12, 25))
    assert agr(d2)["quantidade"] == 3 and agr(d2)["fora"] == [
        {"numero": "00001/2026", "id_api": 1, "prova": "situação «Encerrado» na ficha pública", "visto_em": "2026-12-25"}]
    assert len(agr(montar(resto, anterior=d2, hoje=dt.date(2027, 2, 20)))["fora"]) == 1
    assert agr(montar(resto, anterior=d2, hoje=dt.date(2027, 2, 25)))["fora"] == []


def test_ficha_sem_resposta_vai_para_a_conferir_e_ativa_continua():
    resto = [reg(i) for i in (2, 3, 4)]
    o = agr(montar(resto, anterior=_dia1()))
    assert o["quantidade"] == 3 and "a ficha não respondeu" in o["a_conferir"][0]["motivo"] and o["fora"] == []
    assert agr(montar(resto, fichas={1: reg(1)}, anterior=_dia1()))["quantidade"] == 4
    o = agr(montar(resto, fichas={1: reg(1, ug="160999")}, anterior=_dia1()))
    assert o["fora"][0]["prova"] == "transferido para a UG 160999"


def test_lista_que_encolhe_demais_e_recusada_e_a_carteira_fica():
    r = montar([reg(1)], anterior=_dia1(), hoje=dt.date(2026, 12, 25))
    assert agr(r)["quantidade"] == 4 and agr(r)["coleta"] == "2026-12-24" and "lista incompleta, que foi recusada" in r["ressalvas"][0]


def test_encerramento_em_massa_provado_pelas_fichas_e_aceito():
    fichas = {i: reg(i, situacao="Encerrado") for i in range(1, 9)}
    o = agr(montar([reg(9)], fichas=fichas, anterior=_dia1(9), hoje=dt.date(2026, 12, 25)))
    assert o["quantidade"] == 1 and len(o["fora"]) == 8 and o["coleta"] == "2026-12-25"


def test_contrato_com_valor_ou_prazo_ilegivel_nao_derruba_a_lista():
    ruim = reg(1, valor=None, ilegivel="valor")
    o = agr(montar([ruim, reg(2)], [linha("00002/2026")], anterior=_dia1(2)))
    assert o["quantidade"] == 1 and o["a_conferir"][0]["valor_global_teto"] == 1000.0
    assert "valem os dados da leitura anterior" in o["a_conferir"][0]["motivo"]
    r = montar([ruim, reg(2)], [linha("00002/2026")])
    assert agr(r)["a_conferir"][0]["motivo"] == "valor ilegível na página pública" and confere(r) == []
    assert agr(montar([reg(1), reg(2)], anterior=r))["quantidade"] == 2


def test_aviso_so_no_compras_fica_na_falha_e_na_recontagem():
    li = [linha(), linha("00065/2025", "2027-02-10", dataHoraInclusao="2025-08-01")]
    d1 = montar([reg()], li)
    esperado = [{"numero": "00065/2025", "fim": "2027-02-10"}]
    for r in (montar(FORA, li, anterior=d1), montar(FORA, FORA, anterior=d1), montar([reg()], FORA, anterior=d1),
              C.recontar(d1, dt.date(2026, 12, 25))):
        assert agr(r)["so_no_compras"] == esperado
    assert agr(C.recontar(d1, dt.date(2027, 2, 11)))["so_no_compras"] == []


def test_dois_contratos_novos_de_mesmo_numero_na_reserva_passam_no_portao():
    li = [linha(), linha("00077/2026", "2027-06-01"), linha("00077/2026", "2027-06-01", ni="11111111000111")]
    r = montar([reg(1)])
    for _ in range(2):
        r = montar(FORA, li, anterior=r)
        assert agr(r)["quantidade"] == 3 and confere(r) == []


def test_contrato_novo_sem_valor_no_compras_nao_vale_zero():
    li = [linha(), linha("00078/2026", "2027-06-01", valor=None)]
    o = agr(montar(FORA, li, anterior=montar([reg(1)])))
    assert o["quantidade"] == 1 and "valor não informado no Compras.gov.br" in o["a_conferir"][0]["motivo"]


def test_global_diferente_do_ultimo_historico_vira_nota():
    c = um(montar([reg(valor=30000.0, historico=[termo_h("2027-03-01", tipo="Contrato", valor=15000.0)])]))
    assert "O último registro do histórico traz valor global de R$ 15.000,00." in c["notas"] and "valor_conferir" not in c


def test_termo_de_encerramento_e_data_futura_nao_sao_o_ultimo_termo():
    h = [dict(termo_h("2027-03-01", tipo=t), data_assinatura=d) for t, d in (
        ("Contrato", "2026-01-01"), ("Termo Aditivo", "2062-01-01"), ("Termo de Encerramento", "2026-12-24"))]
    assert um(montar([reg(historico=h)]))["ultimo_termo"] == "2026-01-01"


def test_contrato_so_no_compras_vira_aviso(monkeypatch):
    li = [linha(), linha("00065/2025", "2027-02-10"), linha("00066/2025", "2026-12-01"), linha("00067/2025", contratoExcluido=True)]
    assert agr(montar([reg()], li))["so_no_compras"] == [{"numero": "00065/2025", "fim": "2027-02-10"}]
    tab = dict(C.vig.tabela(), fora_conferido={"160285": {"00065/2025": "ficha Inativo"}})
    monkeypatch.setattr(C.vig, "tabela", lambda: tab)
    assert agr(montar([reg()], li))["so_no_compras"] == []


# ---------------------------------------------------------------- contrato novo
def test_novo_leva_a_marca_por_quinze_dias_e_o_artigo_do_pncp_fica_guardado():
    d1 = montar([reg(1)])
    novo = reg(2, vigencia_inicio="2026-12-20", controle_pncp=CTL)
    d2 = montar([reg(1), novo], origem=("2026-12-20", "LEI 14.133/2021 - Artigo: 75 - Inciso: II"), anterior=d1)
    c = next(c for c in agr(d2)["contratos"] if c["numero"] == "00002/2026")
    assert c["marcas"] == [["novo", ""]] and c["artigo"] == " - Artigo: 75 - Inciso: II" and "75" in c["vigencia"]["lei_como"]
    d3 = montar([reg(1), novo], origem=RuntimeError("fora"), anterior=d2, hoje=dt.date(2027, 1, 9))
    c = next(c for c in agr(d3)["contratos"] if c["numero"] == "00002/2026")
    assert c["marcas"] == [] and c["artigo"] == " - Artigo: 75 - Inciso: II"


def test_contrato_antigo_que_entra_na_lista_nao_e_novo():
    d2 = montar([reg(1), reg(2, vigencia_inicio="2024-01-01")], anterior=montar([reg(1)]))
    assert all(c["marcas"] == [] for c in agr(d2)["contratos"])


# ---------------------------------------------------------------- gestor e fiscais
def _resp(**k):
    return dict({"funcao_id": "Gestor", "usuario": "***.111.222-** - FULANO DE TAL", "situacao": "Ativo", "portaria": "BI 1",
                 "data_inicio": "2026-01-01", "data_fim": None}, **k)


def test_responsaveis_da_leitura_com_situacao_e_fim_ja_passado_nao_conta():
    lidos = {"versao": 1, "lido_em": "2026-12-24", "contratos": {"1": [_resp()], "2": [_resp(data_fim="2026-11-12")], "3": []}}
    r = montar([reg(1), reg(2), reg(3)], resp=lidos)
    a, b, c = agr(r)["contratos"]
    assert a["responsaveis"][0]["nome"] == "Fulano de Tal" and a["resp_data"] == "2026-12-24" and "resp_nota" not in a
    assert b["responsaveis"][0]["nome"] is None and "Fulano de Tal (gestor), até 12/11/2026" in b["resp_nota"]
    assert "Sem gestor nem fiscal" in b["alertas_resp"][0] and "Sem gestor nem fiscal" in c["alertas_resp"][0]
    assert "***" not in json.dumps(r) and "FULANO" not in json.dumps(r)


def test_responsaveis_sem_a_leitura_valem_os_guardados_com_a_data_deles():
    g = {"lido_em": "2026-12-09", "contratos": {"1": {"artigo": "", "responsaveis": [
        {"papel": "Gestor", "nome": "Beltrano", "subst": [], "bi": ""}], "alertas_resp": ["Sem fiscal ativo"]}}}
    pagina = [{"funcao_id": "Fiscal Técnico", "usuario": "***.1-** - CICRANO"}, {"funcao_id": "Gestor", "usuario": "x - BELTRANO"}]
    r = montar([reg(1, responsaveis=pagina), reg(2, responsaveis=pagina)], guardado=g)
    a, b = agr(r)["contratos"]
    assert a["resp_data"] == "2026-12-09" and a["responsaveis"][0]["nome"] == "Beltrano"
    assert "Cicrano (fiscal técnico)" in a["resp_nota"] and "Beltrano" not in a["resp_nota"]
    assert b["resp_data"] == "2026-12-24" and "não diz quais designações estão ativas" in b["resp_nota"]
    assert agr(r)["resp_data"] == "2026-12-09"


def test_boletim_so_completa_linha_sem_titular_e_diz_a_origem():
    bi = {"portaria": "BI 9", "data_inicio": "2026-11-01"}
    bol = {"versao": 1, "lido_em": "2026-12-24", "contratos": {
        "1": [dict(bi, funcao_id="Gestor", usuario="DO BOLETIM"), dict(bi, funcao_id="Fiscal", usuario="FISCAL DO BOLETIM")],
        "2": [dict(bi, funcao_id="Gestor", usuario="DO BOLETIM")], "3": [dict(bi, funcao_id="Fiscal Técnico", usuario="DO BOLETIM")]}}
    lidos = {"versao": 1, "lido_em": "2026-12-24", "contratos": {
        "1": [_resp(funcao_id="Gestor Substituto")], "2": [_resp()], "3": [_resp(), _resp(funcao_id="Fiscal Titular")]}}
    a, b, c = agr(montar([reg(1), reg(2), reg(3)], resp=lidos, boletim=bol))["contratos"]
    g, f = a["responsaveis"][:2]
    assert (g["nome"], g["bi"], g["subst"]) == ("Do Boletim", "BI 9", ["Fulano de Tal"]) and f["nome"] == "Fiscal do Boletim"
    assert a["alertas_resp"] == [] and "boletim interno citado" in a["resp_nota"] and "gestor e fiscal" in a["resp_nota"]
    for x in (b, c):  # o cadastro tem titular da função: vale o cadastro, sem nota
        assert "Boletim" not in json.dumps(x["responsaveis"]) and "resp_nota" not in x
    sem = agr(montar([reg(1)], resp=lidos))["contratos"][0]
    assert sem["responsaveis"][0]["nome"] is None and "resp_nota" not in sem


def test_boletim_com_designacao_vencida_no_cadastro_mantem_as_duas_notas():
    bol = {"contratos": {"1": [{"funcao_id": "Gestor", "usuario": "DO BOLETIM", "portaria": "BI 9"}]}}
    lidos = {"versao": 1, "lido_em": "2026-12-24", "contratos": {"1": [_resp(data_fim="2026-11-12")]}}
    a = agr(montar([reg(1)], resp=lidos, boletim=bol))["contratos"][0]
    assert a["responsaveis"][0]["nome"] == "Do Boletim" and "A conferir" in a["resp_nota"] and "boletim interno" in a["resp_nota"]


# ---------------------------------------------------------------- queda da página pública
FORA = RuntimeError("página fora")


def test_sem_a_pagina_compras_e_pncp_sustentam_com_aviso():
    d1 = montar([reg(1, fim="2026-12-24"), reg(2, fim="2027-01-05", controle_pncp=CTL), reg(3)])
    d2 = montar(FORA, [linha(fim="2027-12-23"), linha("00002/2026", "2027-01-05"), linha("00003/2026", "2027-02-01", valor=7.0),
                       linha("00008/2026", "2027-06-01")],
                termos={CTL: [termo("2027-05-10")]}, anterior=d1, hoje=dt.date(2026, 12, 25))
    cs = {c["numero"]: c for c in agr(d2)["contratos"]}
    assert cs["00001/2026"]["vigencia_fim"] == "2027-12-23" and "pelo Compras.gov.br: de 24/12/2026 para 23/12/2027" in cs["00001/2026"]["notas"][0]
    assert cs["00002/2026"]["vigencia_fim"] == "2027-05-10" and cs["00002/2026"]["vigencia"]["termo"].startswith("TA 00002/2026")
    assert cs["00003/2026"]["vigencia_fim"] == "2027-03-01" and cs["00003/2026"]["valor_global_teto"] == 1000.0
    assert "R$ 7,00" in cs["00003/2026"]["notas"][0] and cs["00008/2026"]["marcas"] == [["novo", ""]]
    assert d2["data_coleta"] == "2026-12-24" and d2["contado_em"] == "2026-12-25" and d2["lidas"] == 0
    assert any("não foi lida nesta montagem" in x for x in d2["ressalvas"]) and confere(d2) == []


def test_reserva_nao_traz_excluido_vencido_receita_outra_ug_nem_antigo():
    d1 = montar([reg(1)])
    li = [linha("00002/2026", contratoExcluido=True), linha("00003/2026", "2026-12-20"), linha("00004/2026", receitaDespesa="R"),
          linha("00005/2026", ug="160291"), linha("00006/2026", dataHoraInclusao="2025-01-01T00:00:00")]
    assert [c["numero"] for c in agr(montar(FORA, li, anterior=d1))["contratos"]] == ["00001/2026"]


def test_reserva_nao_usa_o_prazo_de_outro_fornecedor_com_o_mesmo_numero():
    r = montar(FORA, [linha(fim="2029-01-01", ni="11111111000111", dataHoraInclusao="2025-01-01T00:00:00")], anterior=montar([reg(1)]))
    assert um(r)["vigencia_fim"] == "2027-03-01" and um(r)["notas"] == []


def test_contrato_que_entrou_pelo_compras_nao_some_quando_a_pagina_volta_sem_ele():
    novo = linha("00008/2026", "2027-06-01")
    d1 = montar(FORA, [linha(), novo], anterior=montar([reg(1)]))
    assert agr(d1)["quantidade"] == 2
    d2 = montar([reg(1)], [linha(), novo], anterior=d1)
    assert "não localizado na página pública" in agr(d2)["a_conferir"][0]["motivo"] and agr(d2)["so_no_compras"] == []
    d3 = montar([reg(1), reg(8, fim="2027-06-01")], anterior=d2)
    assert agr(d3)["quantidade"] == 2 and agr(d3)["a_conferir"] == []


def test_reserva_traz_contrato_novo_com_numero_repetido_de_outro_fornecedor():
    r = montar(FORA, [linha(), linha(ni="11111111000111", fim="2028-01-01")], anterior=montar([reg(1)]))
    assert agr(r)["quantidade"] == 2


def test_omds_so_com_contratos_a_conferir_nao_vira_indisponivel():
    o = agr(montar(FORA, FORA, anterior=montar([reg(1, fim="2026-12-01")])))
    assert not o["indisponivel"] and len(o["a_conferir"]) == 1


def test_trava_do_pncp_e_relida_mesmo_longe_do_vencimento():
    x = [reg(fim="2028-01-05", controle_pncp=CTL)]
    d1 = montar(FORA, [linha(fim="2028-01-05")], anterior=montar(x))
    agr(d1)["contratos"][0]["trava"] = {"fonte": "PNCP", "texto": "termo de rescisão"}
    assert agr(montar(x, termos={CTL: []}, anterior=d1))["quantidade"] == 1


def test_data_da_coleta_e_a_mais_antiga_entre_as_omds():
    d = montar([reg(1)])
    d["por_omds"][0].update(contratos=agr(d)["contratos"], coleta="2026-12-20")

    def lista(ug):
        if ug == "160336":
            raise RuntimeError("fora")
        return [reg(1)] if ug == "160285" else []
    f = C.Fontes(lista=lista, ficha=None, compras=lambda a, b, h: [], pncp=lambda: C.Pncp(termos=lambda c: [], origem=None))
    assert C.montar(HOJE, d, f, guardado=VAZIO)["data_coleta"] == "2026-12-20"


def test_copia_de_reserva_vale_dois_dias(tmp_path, monkeypatch):
    s, vistos = tmp_path / "c.json", []
    monkeypatch.setattr(C, "montar", lambda *a, **k: vistos.append(k["reserva"]) or {"lidas": 1, "data_coleta": "", "por_omds": [], "ressalvas": []})
    for dia_, ok in (("2026-12-22", True), ("2026-12-21", False)):
        (tmp_path / "r.json").write_text(json.dumps({"versao": 1, "lido_em": dia_, "contratos": {}}), encoding="utf-8")
        monkeypatch.setattr(C.cfg, "carregar", lambda: {"contratos_reserva": str(tmp_path / "r.json"), "blocos": {"contratos": True}})
        monkeypatch.setattr(C.cfg, "bloco_ligado", lambda b: True)
        C.main(["--saida", str(s), "--hoje", "2026-12-24"])
        assert (vistos.pop() is not None) == ok


def test_tudo_fora_mantem_a_carteira_com_os_dias_recontados_e_a_data_antiga():
    d1 = montar([reg(1, fim="2026-12-24"), reg(2)])
    r = montar(FORA, FORA, anterior=d1, hoje=dt.date(2026, 12, 25))
    assert agr(r)["quantidade"] == 1 and agr(r)["contratos"][0]["dias_para_vencer"] == 66 and r["data_coleta"] == "2026-12-24"
    assert "sem prorrogação nem encerramento localizados" in agr(r)["a_conferir"][0]["motivo"]
    assert any("o Compras.gov.br também não respondeu" in x for x in r["ressalvas"])
    r = montar(FORA, FORA)
    assert agr(r)["indisponivel"] and "nenhuma fonte" in r["ressalvas"][0]


def test_volta_da_pagina_desfaz_o_prazo_da_reserva():
    d1 = montar([reg(1)])
    d2 = montar(FORA, [linha(fim="2028-01-01")], anterior=d1)
    d3 = montar([reg(1)], anterior=d2)
    assert um(d2)["vigencia_fim"] == "2028-01-01" and um(d3)["vigencia_fim"] == "2027-03-01" and um(d3)["notas"] == []


def test_copia_de_reserva_da_pagina_entra_no_lugar_da_leitura_direta():
    copia = {"versao": 1, "lido_em": "2026-12-23", "contratos": {"160285": [reg(1), reg(2)]}}
    r = montar(FORA, [linha()], reserva=copia, anterior=dict(montar([reg(1)]), data_coleta="2026-12-22"))
    assert agr(r)["quantidade"] == 1  # a cópia é mais velha que a última leitura do AGR (24/12): não volta no tempo
    r = montar(FORA, [linha(), linha("00002/2026")], reserva=copia)
    assert agr(r)["quantidade"] == 2 and agr(r)["coleta"] == "2026-12-23"
    assert any("cópia de reserva, de 23/12/2026" in x for x in r["ressalvas"])


def test_recontagem_de_arquivo_de_outro_dia_so_muda_dias_e_contagens():
    d1 = montar([reg(1, fim="2026-12-24"), reg(2), reg(3, valor=5.0, itens=[])], tg={})
    d1["lidas"] = None
    r = C.recontar(d1, dt.date(2026, 12, 26))
    assert agr(r)["quantidade"] == 2 and agr(r)["contratos"][0]["dias_para_vencer"] == 65 and len(agr(r)["a_conferir"]) == 1
    assert r["data_coleta"] == "2026-12-24" and confere(r) == []
    assert C.recontar(r, dt.date(2026, 12, 26)) is r and C.recontar({"ausente": True}, HOJE) == {"ausente": True}


# ---------------------------------------------------------------- leituras de rede
def test_pncp_desiste_no_prazo_total():
    p = C.Pncp(termos=lambda c: time.sleep(0.05) or [], segundos=0.01)
    time.sleep(0.02)
    assert p.varios(p.termos, {1: (CTL,), 2: (CTL,)}) == {} and p.falhas == 2


def test_pncp_sem_conteudo_e_resposta_boa(monkeypatch):
    chamadas = []
    monkeypatch.setattr(cap, "http", lambda url, **k: chamadas.append((url, k)))  # 204: devolve None
    assert C.ler_termos(CTL) == [] and C.ler_termos(None) == []
    assert chamadas == [("https://pncp.gov.br/api/pncp/v1/orgaos/00394452000103/contratos/2026/7/termos", C.REDE_PNCP)]


def test_ler_compras_pagina_consulta_origem_167_e_recusa_total_que_nao_fecha(monkeypatch):
    urls = []

    def http(url, **k):
        urls.append(url)
        p = 2 if "pagina=2&" in url else 1
        if "codigoUnidadeGestoraOrigemContrato=167285" not in url:
            return {"resultado": [], "totalRegistros": 0, "totalPaginas": 0}
        return {"resultado": [linha("%d/2026" % p)], "totalRegistros": 2, "totalPaginas": 2}
    monkeypatch.setattr(cap, "http", http)
    assert [r["numeroContrato"] for r in C.ler_compras("160285", "167285", HOJE)] == ["1/2026", "2/2026"]
    assert len(urls) == 4 and all("codigoOrgao=52121" in u and "dataVigenciaFinalMax=2100-01-01" in u for u in urls)
    assert "codigoUnidadeGestora=160285" in urls[0] and "codigoUnidadeGestoraOrigemContrato=160285" in urls[1]
    monkeypatch.setattr(cap, "http", lambda url, **k: {"resultado": [linha()], "totalRegistros": 2, "totalPaginas": 1})
    with pytest.raises(ValueError, match="informou 2"):
        C.ler_compras("160285", "167285", HOJE)


def test_http_limita_o_retry_after(monkeypatch):
    import urllib.error
    esperas = []

    def cai(*a, **k):
        raise urllib.error.HTTPError("u", 429, "limite", {"Retry-After": "3600"}, None)
    monkeypatch.setattr(cap.urllib.request, "urlopen", cai)
    monkeypatch.setattr(cap.time, "sleep", esperas.append)
    with pytest.raises(RuntimeError):
        cap.http("https://exemplo.invalid", tentativas=2)
    assert esperas == [60]


def test_main_sem_a_pagina_grava_a_carteira_e_sai_com_2(tmp_path, monkeypatch):
    s = tmp_path / "contratos.json"
    d1 = montar([reg(1), reg(2)])
    d1.pop("lidas")
    s.write_text(json.dumps(d1), encoding="utf-8")

    def cai(*a, **k):
        raise RuntimeError("fora")
    monkeypatch.setattr(cap, "http", cai)
    assert C.main(["--saida", str(s), "--hoje", "2026-12-25", "--sem-transparencia"]) == 2
    r = json.loads(s.read_text(encoding="utf-8"))
    assert r["data_coleta"] == "2026-12-24" and r["contado_em"] == "2026-12-25" and "lidas" not in r and agr(r)["quantidade"] == 2


# ---------------------------------------------------------------- publicação
def test_sem_favorecido_nada_de_pessoa_nem_de_fornecedor(sem_favorecido):
    lidos = {"versao": 1, "lido_em": "2026-12-24", "contratos": {"1": [_resp()], "2": [_resp()]}}
    r = montar([reg(1), reg(2, fim="2026-12-20"), reg(3, objeto="SERVICO, CNPJ 00.000.000/0001-91"),
                reg(4, fornecedor={"nome": "PESSOA FICTICIA", "cnpj_cpf_idgener": "***.111.222-**"})], resp=lidos)
    s = json.dumps(r, ensure_ascii=False)
    assert "EMPRESA FICTICIA" not in s and "PESSOA FICTICIA" not in s and "0001-" not in s and "Fulano" not in s
    assert confere(r) == []


def test_cpf_valido_com_separador_estranho_nao_passa_e_nao_derruba_o_portao():
    for x in ("529.982.247 - 25", "529-982-247-25", "529.982.247-25"):
        r = montar([reg(1, objeto="SERVICO DE " + x, garantias=[{"tipo": x, "fim": "2027-01-01", "valor": 1.0}])])
        assert not cfg.tem_cpf_inteiro(json.dumps(r)) and "982.247" in um(r)["objeto"], x


def test_recalculo_acusa_dias_e_cpf_em_a_conferir():
    r = montar([reg(1), reg(2, fim="2026-12-20")])
    agr(r)["contratos"][0]["dias_para_vencer"] += 1
    assert any("dias para vencer" in f for f in confere(r))
    r = montar([reg(1), reg(2, fim="2026-12-20")])
    agr(r)["a_conferir"][0]["objeto"] = "SERVICO DE 529.982.247-25"
    assert any("CPF" in f for f in confere(r))


def test_recalculo_acusa_vencido_repetido_e_teto_com_valor_a_conferir():
    r = montar([reg(1), reg(2, fim="2026-12-20")])
    agr(r)["a_conferir"].append(agr(r)["contratos"][0])
    assert any("repetido" in f for f in confere(r))
    r = montar([_item(1, 0.796), _item(2, 0.796), _item(3, 7.96, 5000.0)])
    agr(r)["teto_total"] += 5000.0
    assert confere(r) != []


def test_faixas_e_amparo_do_pncp():
    assert [C.faixa(d) for d in (90, 91, 180, 181, 365, 366)] == [
        "até 90 dias", "91 a 180 dias", "91 a 180 dias", "181 a 365 dias", "181 a 365 dias", "mais de 365 dias"]
    assert C.amparo_pncp("Lei 14.133/2021, Art. 75, IV, f") == "LEI 14.133/2021 - Artigo: 75 - Inciso: IV - Alinea: F"
    assert C.amparo_pncp("Lei 14.133/2021, Art. 74, caput") == "LEI 14.133/2021 - Artigo: 74" and C.amparo_pncp(None) == ""


def test_a_api_antiga_saiu_do_repositorio():
    raiz = Path(C.__file__).resolve().parents[1]
    for pasta, tipo in (("motor", "*.py"), (".github", "*.yml"), ("ponte", "*.gs"), ("config", "*.json")):
        for p in (raiz / pasta).rglob(tipo):
            assert "comprasnet.gov.br/api" not in p.read_text(encoding="utf-8"), p.name


def test_leituras_guardadas_no_repositorio_sem_cpf():
    g = json.loads(C.GUARDADO.read_text(encoding="utf-8"))
    assert g["lido_em"] == "2026-12-09" and len(g["contratos"]) == 129
    cfg_om = cfg.carregar()
    d = C.ler_json(cfg_om["responsaveis_leitura"], "responsáveis", lambda d: True)
    assert d and all(isinstance(x, list) for x in d["contratos"].values())
    b = C.ler_json(cfg_om["designacoes_boletim"], "boletim", lambda d: True)
    xs = [x for v in b["contratos"].values() for x in v]
    assert len(xs) == 9 and all(C.papel(x["funcao_id"]) and not C.papel(x["funcao_id"])[2] and x["portaria"] for x in xs)
    for t in (json.dumps(g), json.dumps(d), json.dumps(b)):
        assert "***" not in t and not C.RE_DOC.search(t)
