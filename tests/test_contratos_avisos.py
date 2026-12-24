# -*- coding: utf-8 -*-
"""Avisos do cadastro e leitura reforçada (24/12/2026): um teste para cada falha provada na análise das salvaguardas da C30."""
import datetime as dt
import json

import gof_contratos as C
import gof_mudancas as mud
import gof_pagina_publica as P
import pytest
from test_contratos import CNPJ, FORA, HOJE, agr, confere, linha, montar, reg, termo_h, um

AMANHA = dt.date(2026, 12, 25)
ATO = [termo_h("2027-03-01", "00001/2026", "Contrato", "2026-01-01", 1000.0)]


def depois(novo, antes=None, hoje=AMANHA, **k):
    return montar([novo], anterior=montar([antes or reg()]), hoje=hoje, **k)


@pytest.mark.parametrize("k, trecho", [
    ({"fornecedor": {"nome": "OUTRA LTDA", "cnpj_cpf_idgener": "11.111.111/0001-11"}}, "fornecedor, de %s para 11.111.111/0001-11" % CNPJ),
    ({"fim": "2027-01-10"}, "fim do prazo, de 01/03/2027 para 10/01/2027"),
    ({"fim": None}, "fim do prazo, de 01/03/2027 para indeterminado"),
    ({"valor": 10000.0}, "valor global, de R$ 1.000,00 para R$ 10.000,00"),
    ({"vigencia_inicio": "2026-06-01"}, "início da vigência, de 01/01/2026 para 01/06/2026"),
    ({"ug_origem": "167285"}, "UG de origem, de 160285 para 167285"),
    ({"numero": "00009/2026"}, "número, de 00001/2026 para 00009/2026")])
def test_cada_mudanca_do_cadastro_e_avisada_sem_mexer_no_dado(k, trecho):
    r = depois(reg(historico=ATO, **k))
    c = (agr(r)["contratos"] + agr(r)["a_conferir"])[0]
    assert trecho in c["notas"][0] and "sem termo novo no histórico" in c["notas"][0] and mud.MARCA in c["marcas"]
    assert agr(r)["mudaram"] == 1 and confere(r) == []
    novo = montar([reg(historico=ATO, **k)], hoje=AMANHA)
    for campo in ("quantidade", "teto_total", "vencem_90", "vencem_180", "vencem_365", "valor_a_conferir"):
        assert agr(r)[campo] == agr(novo)[campo], campo


def test_sem_mudanca_e_contrato_novo_nao_geram_aviso():
    r = montar([reg(1), reg(2)], anterior=montar([reg(1)]), hoje=AMANHA)
    assert agr(r)["mudaram"] == 0 and all(mud.MARCA not in c["marcas"] and "mudancas" not in c for c in agr(r)["contratos"])
    # a mesma empresa com outra pontuação não é outra empresa
    assert agr(depois(reg(fornecedor={"nome": "Empresa  Ficticia, LTDA.", "cnpj_cpf_idgener": CNPJ})))["mudaram"] == 0


def test_aviso_diz_o_termo_novo_que_acompanha_a_mudanca():
    c = um(depois(reg(fim="2028-03-01", historico=[*ATO, termo_h("2028-03-01")])))
    assert "termo novo no histórico: Termo Aditivo 00002/2026" in c["notas"][0]


def test_aviso_fica_quinze_dias_sem_repetir_e_atravessa_a_falta_da_pagina():
    r = depois(reg(valor=2000.0))
    for d in (AMANHA, AMANHA + dt.timedelta(days=15)):
        x = montar([reg(valor=2000.0)], anterior=r, hoje=d)
        assert sum(n.startswith(mud.AVISO) for n in um(x)["notas"]) == 1 and um(x)["marcas"].count(mud.MARCA) == 1
    fora = montar(FORA, [linha(valor=2000.0)], anterior=r, hoje=AMANHA)
    assert um(fora)["notas"][0].startswith(mud.AVISO) and agr(fora)["mudaram"] == 1
    x = montar([reg(valor=2000.0)], anterior=r, hoje=AMANHA + dt.timedelta(days=16))
    assert agr(x)["mudaram"] == 0 and mud.MARCA not in um(x)["marcas"]
    assert agr(C.recontar(json.loads(json.dumps(r)), AMANHA + dt.timedelta(days=16)))["mudaram"] == 0


def test_prazo_trazido_pela_reserva_e_cadastro_ilegivel_nao_viram_mudanca():
    d2 = montar(FORA, [linha(fim="2028-01-01")], anterior=montar([reg()]), hoje=AMANHA)
    assert um(d2)["vigencia_fim"] == "2028-01-01" and agr(montar([reg()], anterior=d2, hoje=AMANHA))["mudaram"] == 0
    ruim = montar([reg(valor=None, ilegivel="valor", historico=[])], hoje=HOJE)
    ruim = montar([reg(valor=None, ilegivel="valor", historico=[])], anterior=ruim, hoje=HOJE)
    assert agr(montar([reg()], anterior=ruim, hoje=AMANHA))["mudaram"] == 0
    bom = montar([reg(valor=None, ilegivel="valor")], anterior=montar([reg()]), hoje=HOJE)  # guarda a última leitura boa
    assert "R$ 1.000,00 para R$ 2.000,00" in um(montar([reg(valor=2000.0)], anterior=bom, hoje=AMANHA))["notas"][0]


def test_arquivo_anterior_sem_a_origem_nao_acusa_mudanca():
    d1 = montar([reg()])
    for c in agr(d1)["contratos"]:
        c.pop("ug_origem")
    assert agr(montar([reg(ug_origem="167285")], anterior=d1, hoje=AMANHA))["mudaram"] == 0


def test_valor_provado_no_contrato_assinado_nao_e_mudanca(monkeypatch):
    tab = dict(C.vig.tabela(), valor_conferido={"160285": {"00001/2026": {
        "id": 1, "em": "2026-12-24", "cadastro": 1000.0, "fim": "2027-03-01", "termo": "2026-01-01", "valor": 500.0, "base": "", "texto": "x"}}})
    monkeypatch.setattr(C.vig, "tabela", lambda: tab)
    r = montar([reg()], anterior=montar([reg()]), hoje=AMANHA)
    assert um(r)["valor_global_teto"] == 500.0 and agr(r)["mudaram"] == 0


# ---------------------------------------------------------------- ficha do contrato certo
@pytest.mark.parametrize("ficha", [reg(1, "00077/2026"), reg(1, fornecedor={"nome": "OUTRA", "cnpj_cpf_idgener": "11.111.111/0001-11"}),
                                   reg(1, "00077/2026", situacao="Encerrado")])
def test_ficha_de_outro_contrato_nao_entra_nem_encerra(ficha):
    d1 = montar([reg(1), reg(2), reg(3)])
    o = agr(montar([reg(2), reg(3)], anterior=d1, fichas={1: ficha}))
    assert o["quantidade"] == 2 and o["fora"] == [] and [c["numero"] for c in o["a_conferir"]] == ["00001/2026"]
    assert "não é a deste contrato" in o["a_conferir"][0]["motivo"]


# ---------------------------------------------------------------- unidade vazia
def test_lista_vazia_e_recusada_e_a_carteira_fica():
    d1 = montar([reg(1), reg(2)])
    for fichas in ({}, {1: reg(1, situacao="Encerrado")}, {1: reg(1), 2: reg(2)}):
        r = montar([], [], anterior=d1, fichas=fichas, hoje=AMANHA)
        assert agr(r)["quantidade"] == 2 and agr(r)["coleta"] == "2026-12-24" and any("foi recusada" in x for x in r["ressalvas"])


def test_lista_vazia_com_contrato_em_vigor_no_compras_e_recusada():
    fim = {i: reg(i, situacao="Encerrado") for i in (1, 2)}
    d1 = montar([reg(1), reg(2)])
    assert agr(montar([], [linha()], anterior=d1, fichas=fim))["quantidade"] == 2
    o = agr(montar([], [], anterior=d1, fichas=fim))  # todas as fichas provam a saída: vale
    assert o["quantidade"] == 0 and len(o["fora"]) == 2 and not o["indisponivel"]


def test_lista_vazia_sem_leitura_anterior_vira_indisponivel():
    r = montar([], [])
    assert agr(r)["indisponivel"] and any("sem nenhum contrato e não há leitura anterior" in x for x in r["ressalvas"])


# ---------------------------------------------------------------- idade da leitura de gestor e fiscais
def test_leitura_antiga_de_gestor_e_fiscais_e_dita_depois_de_trinta_dias():
    g = {"lido_em": "2026-12-09", "contratos": {"1": {"responsaveis": [], "alertas_resp": []}}}
    assert agr(montar([reg(1)], guardado=g, hoje=dt.date(2027, 1, 8)))["resp_antiga"] is None
    d = montar([reg(1), reg(2)], guardado=g, hoje=dt.date(2027, 1, 9))
    assert agr(d)["resp_antiga"] == {"quantidade": 1, "de": "2026-12-09"}


# ---------------------------------------------------------------- repescagem e registro
def fontes(respostas):
    """`respostas`: por UG, o que cada leitura da lista devolve, na ordem."""
    pedidos = []

    def lista(ug):
        pedidos.append(ug)
        x = respostas[ug].pop(0) if len(respostas[ug]) > 1 else respostas[ug][0]
        if isinstance(x, Exception):
            raise x
        return x
    f = C.Fontes(lista=lista, ficha=None, compras=lambda a, b, h: [linha("%d/2026" % int(a), ug=a)],
                 pncp=lambda: C.Pncp(termos=lambda c: [], origem=lambda c, q: (None, "")))
    return f, pedidos


def boas(**k):
    return dict({ug: [[reg(int(ug), ug=ug)]] for ug in ("160336", "160285", "160529")}, **{"160" + u[1:]: v for u, v in k.items()})


def rodar(respostas):
    f, pedidos = fontes(respostas)
    return C.montar(HOJE, None, f, guardado={"lido_em": "2026-12-09", "contratos": {}}), pedidos


def test_unidade_que_falhou_e_lida_de_novo_no_fim_e_so_ela():
    r, pedidos = rodar(boas(u285=[RuntimeError("caiu"), [reg(160285, ug="160285")]]))
    assert sorted(pedidos) == ["160285", "160285", "160336", "160529"] and pedidos[-1] == "160285"
    assert r["lidas"] == 3 and r["ressalvas"] == [] and agr(r)["coleta"] == HOJE.isoformat()
    assert [(x["ug"], x["resultado"], x["motivo"], x["repescagem"]) for x in r["leituras"] if x["ug"] == "160285"] == [
        ("160285", "não lida", "rede", False), ("160285", "lida", "", True)]


def test_recusa_do_site_nao_tem_repescagem():
    r, pedidos = rodar(boas(u285=[P.Recusada("403")]))
    assert pedidos.count("160285") == 1 and r["lidas"] == 2
    assert [x["motivo"] for x in r["leituras"] if x["ug"] == "160285"] == ["recusa"]


def test_sem_tempo_nao_ha_repescagem_e_as_outras_unidades_ficam():
    f, pedidos = fontes(boas(u285=[P.SemTempo("fim")]))
    f.inicio -= C.TEMPO_PAGINA
    r = C.montar(HOJE, None, f, guardado={"lido_em": "2026-12-09", "contratos": {}})
    assert pedidos.count("160285") == 1 and r["lidas"] == 2 and [x["quantidade"] for x in r["por_omds"] if x["ug"] != "160285"] == [1, 1]


def test_prazos_cabem_no_passo_da_montagem():
    yml = (C.RAIZ / ".github" / "workflows" / "montagem.yml").read_text(encoding="utf-8")
    passo = yml[yml.index("- name: Contratos vigentes"):]
    limite = 60 * int(passo.split("timeout-minutes:")[1].split()[0])
    assert C.TEMPO_PAGINA < C.TEMPO_PNCP < C.TEMPO_TOTAL and C.TEMPO_TOTAL + 100 < limite


def test_registro_guarda_a_classe_da_falha_sem_texto_nem_endereco(tmp_path, monkeypatch):
    def cai(*a, **k):
        raise RuntimeError("falha em https://exemplo.invalid/?chave=segredo")
    monkeypatch.setattr(C.cap, "http", cai)
    monkeypatch.setattr(C.transp.Transparencia, "lista", cai)
    s = tmp_path / "contratos.json"
    s.write_text(json.dumps(montar([reg()])), encoding="utf-8")
    C.main(["--saida", str(s), "--hoje", "2026-12-25"])
    t = (tmp_path / "leituras.json").read_text(encoding="utf-8")
    d = json.loads(t)
    assert "segredo" not in t and len(d["leituras"]) == 6 and {x["motivo"] for x in d["leituras"]} == {"rede"}
    assert "leituras" not in json.loads(s.read_text(encoding="utf-8"))
    C.main(["--saida", str(s), "--hoje", "2026-12-25", "--sem-transparencia"])  # o ensaio não entra na medida
    assert (tmp_path / "leituras.json").read_text(encoding="utf-8") == t


def test_erro_de_leitura_do_config_nao_mostra_o_endereco(monkeypatch, capsys):
    url = "https://exemplo.invalid/?chave=segredo"

    def cai(*a, **k):
        raise RuntimeError("falha em %s: caiu" % url)
    monkeypatch.setattr(C.cap, "http", cai)
    assert C.ler_json(url, "cópia", lambda d: True) is None and "segredo" not in capsys.readouterr().out


def leitura(dia, resultado="não lida", motivo="rede", ug="160285", hora="12:00"):
    return {"em": "%sT%s-03:00" % (dia, hora), "ug": ug, "resultado": resultado, "motivo": motivo}


def test_criterio_da_segunda_via():
    hoje = dt.date(2026, 12, 30)
    a, b = leitura("2026-12-28"), leitura("2026-12-29")
    assert mud.precisa_segunda_via([a, b], hoje) == ["2026-12-28", "2026-12-29"]
    assert mud.precisa_segunda_via([a], hoje) == []
    assert mud.precisa_segunda_via([a, b, leitura("2026-12-29", "lida", "", hora="19:00")], hoje) == []       # o dia terminou lido
    assert mud.precisa_segunda_via([a, leitura("2026-12-29", motivo="recusa")], hoje) == []                    # recusa não conta
    assert mud.precisa_segunda_via([a, leitura("2026-12-30")], hoje) == []                                     # hoje ainda não terminou
    assert mud.precisa_segunda_via([leitura("2026-11-20"), b], hoje) == []


def test_registro_esquece_o_antigo_e_recomeca_se_ilegivel(tmp_path):
    f = tmp_path / "leituras.json"
    f.write_text("{quebrado", encoding="utf-8")
    mud.registrar(f, [leitura("2026-10-01")], dt.date(2026, 10, 1))
    mud.registrar(f, [leitura("2026-12-24")], HOJE)
    assert [x["em"][:10] for x in json.loads(f.read_text(encoding="utf-8"))["leituras"]] == ["2026-12-24"]


# ---------------------------------------------------------------- achados do auditor independente (24/12/2026)
def test_campo_que_nao_veio_nao_e_mudanca_e_o_ultimo_lido_vale():
    d1 = montar([reg()])
    d2 = montar([reg(ug_origem="", vigencia_inicio=None, fornecedor={"nome": "", "cnpj_cpf_idgener": ""})], anterior=d1, hoje=AMANHA)
    assert agr(d2)["mudaram"] == 0
    d3 = montar([reg(ug_origem="", vigencia_inicio=None)], anterior=d2, hoje=AMANHA)
    assert agr(d3)["mudaram"] == 0 and agr(montar([reg()], anterior=d3, hoje=AMANHA))["mudaram"] == 0
    n = um(montar([reg(ug_origem="167285")], anterior=d3, hoje=AMANHA))["notas"][0]
    assert "UG de origem, de 160285 para 167285" in n and "início" not in n


def test_frase_do_termo_olha_o_historico_inteiro():
    futuro = [*ATO, termo_h("2028-03-01", assinado="2027-01-10")]
    d1 = montar([reg(historico=ATO)])
    d2 = montar([reg(fim="2028-03-01", historico=futuro)], anterior=d1, hoje=AMANHA)
    assert "termo novo no histórico: Termo Aditivo 00002/2026" in um(d2)["notas"][0]
    d3 = montar([reg(historico=ATO)], anterior=montar([reg(fim="2028-03-01", historico=futuro)]), hoje=AMANHA)
    assert "sem termo novo" in um(d3)["notas"][0]
    for c in agr(d1)["contratos"]:
        c.pop("termos")
    assert "histórico" not in um(montar([reg(valor=2.0, historico=ATO)], anterior=d1, hoje=AMANHA))["notas"][0]


def test_recusa_na_ficha_para_as_demais_e_nao_tem_repescagem():
    pedidos = []

    def ficha(id_):
        pedidos.append(id_)
        raise P.Recusada("403")
    d1 = montar([reg(i) for i in range(1, 41)])
    f, listas = fontes(boas(u285=[[reg(i) for i in range(31, 41)]]))
    f.ficha = ficha
    r = C.montar(HOJE, d1, f, guardado={"lido_em": "2026-12-09", "contratos": {}})
    assert len(pedidos) <= 3 and listas.count("160285") == 1  # até três em paralelo
    assert len(agr(r)["contratos"] + agr(r)["a_conferir"]) == 41  # a carteira de 40 fica; o outro é o que o Compras traz
    assert [x["motivo"] for x in r["leituras"] if x["ug"] == "160285"] == ["recusa"]


def test_numero_corrigido_no_cadastro_ainda_permite_a_baixa():
    d1 = montar([reg(1, processo="64"), reg(2), reg(3)])
    o = agr(montar([reg(2), reg(3)], anterior=d1, fichas={1: reg(1, "00077/2026", processo="64", situacao="Encerrado")}))
    assert o["a_conferir"] == [] and len(o["fora"]) == 1


def test_unidade_esvaziada_com_prova_continua_valendo_no_dia_seguinte():
    fim = {i: reg(i, situacao="Encerrado") for i in (1, 2)}
    d2 = montar([], [], anterior=montar([reg(1), reg(2)]), fichas=fim)
    o = agr(montar([], [], anterior=d2, hoje=AMANHA))
    assert not o["indisponivel"] and len(o["fora"]) == 2


def test_falha_ao_gravar_o_registro_nao_derruba_a_carteira(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(C, "montar", lambda *a, **k: {"lidas": 3, "leituras": [], "data_coleta": "", "por_omds": [], "ressalvas": []})
    (tmp_path / "leituras.json").mkdir()
    monkeypatch.setattr(C.gof_dou, "ler", lambda *a: None)  # sem ir ao DOU de verdade
    assert C.main(["--saida", str(tmp_path / "contratos.json"), "--hoje", "2026-12-24"]) == 0
    assert "registro das leituras não gravado" in capsys.readouterr().out


def test_prazo_total_vale_para_compras_pncp_e_dou(monkeypatch):
    relogio, chamadas = [0.0], []

    def abrir(req, timeout, context):
        chamadas.append(timeout)
        relogio[0] += timeout
        raise C.cap.urllib.error.HTTPError("u", 429, "limite", {"Retry-After": "60"}, None)
    monkeypatch.setattr(C.cap.time, "monotonic", lambda: relogio[0])
    monkeypatch.setattr(C.cap.time, "sleep", lambda s: relogio.__setitem__(0, relogio[0] + s))
    monkeypatch.setattr(C.cap.urllib.request, "urlopen", abrir)
    monkeypatch.setattr(C.cap, "PRAZO", 100.0)
    for _ in range(5):
        with pytest.raises(RuntimeError):
            C.cap.http("https://exemplo.invalid", tentativas=3, limite=45)
    assert relogio[0] <= 100 and len(chamadas) <= 5
