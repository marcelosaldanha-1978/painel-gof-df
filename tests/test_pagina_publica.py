# -*- coding: utf-8 -*-
"""Leitura da página pública do Contratos.gov.br (motor/gof_pagina_publica.py) com HTML FICTÍCIO no formato medido em 24/12/2026."""
import datetime as dt
import email.message
import email.utils
import io
import urllib.error

import gof_mudancas as mud
import gof_pagina_publica as P
import pytest


def tab(cab, *linhas):
    """Tabela aninhada, como a página a entrega."""
    def tr(t, xs):
        return "<tr>%s</tr>" % "".join("<%s>%s</%s>" % (t, x, t) for x in xs)
    return "<table>%s%s</table>" % (tr("th", cab), "".join(tr("td", x) for x in linhas))


def celulas(**k):
    c = {"Unidade da Prestação do Serviço": "160285 - AGR", "Unidade Gestora Origem do Contrato": "167285 - AGR FEX",
         "Receita / Despesa": "Despesa", "Número Contrato": "00007/2026",
         "PNCP": '<a href="https://pncp.gov.br/app/contratos/00394452000103/2026/7">ver</a>', "Número da Compra": "00001/2026",
         "Modalidade da Compra": "Pregão", "Amparo Legal": "LEI 14.133/2021", "Tipo": "Contrato", "Categoria": "Compras",
         "Fornecedor": "00.000.000/0001-00 - EMPRESA - FICTICIA", "Objeto": '<span title="OBJETO INTEIRO &amp; LONGO">OBJETO INT...</span>',
         "Vig. Início": "01/01/2026", "Vig. Fim": "01/03/2027", "Situação": "Ativo", "Valor Global": "R$ 1.234,56",
         "Histórico": tab(["Tipo", "Número", "Data Assinatura", "Data Início", "Data Fim", "Vlr. Global"],
                          ["Contrato", "00007/2026", "01/01/2026", "01/01/2026", "31/12/2026", "1.000,00"],
                          ["Termo Aditivo", "00001/2026", "20/12/2026", "31/12/2026", "01/03/2027", "1.234,56"]),
         "Empenhos": tab(["UG", "Número"], ["167285", "2026NE000001"]),
         "Garantias": tab(["Tipo", "Valor", "Vencimento"], ["Nenhum registro encontrado"]),
         "Itens": tab(["Tipo", "Item", "Quantidade", "Valor Unitário", "Valor Total"], ["Material", "PARAFUSO", "10.5", "0.796", "8.36"]),
         "Responsáveis": tab(["Tipo", "Nome"], ["Gestor", "***.111.222-** - FULANO"]), "Processo": "64004.000001/2026-26"}
    c.update(k)
    return c


COLUNAS = [*P.CAMPOS, "Ações"]
ACOES = '<a href="/transparencia/contratos/%d">ver</a>'


def linha(id_=7, **k):
    c = celulas(**k)
    return [c[x] for x in P.CAMPOS] + [ACOES % id_]


def ficha(**k):
    c = celulas(**k)
    return "<table>%s</table>" % "".join("<tr><td><strong>%s</strong></td><td>%s</td></tr>" % (a, b) for a, b in c.items() if b is not None)


def test_linha_da_pesquisa():
    r = P.linha_lista(linha(), COLUNAS)
    assert (r["id"], r["numero"], r["ug"], r["ug_origem"], r["situacao"]) == (7, "00007/2026", "160285", "167285", "Ativo")
    assert (r["vigencia_inicio"], r["vigencia_fim"], r["indeterminado"], r["valor_global"]) == ("2026-01-01", "2027-03-01", False, 1234.56)
    assert r["controle_pncp"] == "00394452000103-2-000007/2026" and r["objeto"] == "OBJETO INTEIRO & LONGO"
    assert r["processo"] == "64004000001202626"
    assert r["fornecedor"] == {"nome": "EMPRESA - FICTICIA", "cnpj_cpf_idgener": "00.000.000/0001-00"}
    assert [h["vigencia_fim"] for h in r["historico"]] == ["2026-12-31", "2027-03-01"] and r["historico"][1]["valor_global"] == 1234.56
    assert r["garantias"] == [] and r["empenhos"] == [{"ug": "167285", "ne": "2026NE000001"}]
    assert r["itens"] == [{"item": "PARAFUSO", "unitario": 0.796}]
    assert r["responsaveis"] == [{"funcao_id": "Gestor", "usuario": "***.111.222-** - FULANO"}]


def test_ficha_repete_a_linha_e_dispensa_o_pncp():
    assert P.ler_ficha(7, ficha()) == P.linha_lista(linha(), COLUNAS)
    assert P.ler_ficha(7, ficha(PNCP=None, **{"Situação": "Encerrado"}))["situacao"] == "Encerrado"
    for html in ("", "<html>manutenção</html>", ficha(**{"Vig. Fim": None})):
        with pytest.raises(ValueError, match="fora do formato"):
            P.ler_ficha(7, html)


def test_prazo_indeterminado_e_campo_obrigatorio_ilegivel():
    r = P.linha_lista(linha(**{"Vig. Fim": "Indeterminado"}), COLUNAS)
    assert r["vigencia_fim"] is None and r["indeterminado"]
    for k, v, falta in (("Vig. Fim", "", "prazo"), ("Valor Global", "a definir", "valor"), ("Valor Global", "R$ 844.020", "valor")):
        assert P.linha_lista(linha(**{k: v}), COLUNAS)["ilegivel"] == falta
    assert r["ilegivel"] == ""
    for k, v in (("Situação", ""), ("Número Contrato", "")):
        with pytest.raises(ValueError, match="sem número, situação ou UG"):
            P.linha_lista(linha(**{k: v}), COLUNAS)
    with pytest.raises(ValueError, match="colunas"):
        P.linha_lista(linha()[:-1], COLUNAS)
    with pytest.raises(ValueError, match="sem o id"):
        P.linha_lista(linha()[:-1] + [""], COLUNAS)


def test_acrescimo_declarado_no_termo():
    assert P.acrescimo("ADICIONAR AO CONTRATO 12/2026 O ACRÉSCIMO NO VALOR DE R$ 1.904,29 (MIL...)") == 1904.29
    assert P.acrescimo("Prorrogação do prazo") is P.acrescimo(None) is None


def test_numero_malformado_nao_levanta_excecao():
    assert [P.dinheiro(x) for x in ("1.2.3", "1.234.56", ".", "1,2,3", ",")] == [None] * 5


def test_nulo_nao_e_zero():
    assert P.dinheiro("R$ 1.234,56") == P.dinheiro("1234.56") == 1234.56 and P.dinheiro("0,00") == 0
    assert P.dinheiro("") is P.dinheiro("a definir") is P.data("Indeterminado") is P.decimal("x") is None


def fonte(monkeypatch, paginas):
    """Fonte com as respostas da pesquisa na ordem; exceção é levantada."""
    t, pedidos = P.Transparencia(tentativas=2), []

    def pesquisar(ug, inicio):
        pedidos.append(inicio)
        x = paginas[min(len(pedidos), len(paginas)) - 1]
        if isinstance(x, Exception):
            raise x
        return x, COLUNAS
    monkeypatch.setattr(t, "_pesquisar", pesquisar)
    monkeypatch.setattr(P.time, "sleep", lambda s: None)
    return t, pedidos


def test_lista_junta_as_paginas_e_repete_depois_de_uma_falha(monkeypatch):
    t, pedidos = fonte(monkeypatch, [OSError("caiu"), {"recordsFiltered": 2, "data": [linha(1)]}, {"recordsFiltered": 2, "data": [linha(2)]}])
    assert [r["id"] for r in t.lista("160285")] == [1, 2] and pedidos == [0, 0, 1]


@pytest.mark.parametrize("paginas", [
    [{"recordsFiltered": 2, "data": [linha(1)]}, {"recordsFiltered": 2, "data": []}],          # total que não fecha
    [{"recordsFiltered": 2, "data": [linha(1), linha(1)]}],                                    # repetido
    [{"recordsFiltered": 1, "data": [linha(1), linha(2)]}],                                    # mais do que informou
    [{"recordsFiltered": 1, "data": [linha(1, **{"Unidade da Prestação do Serviço": "160336 - DF"})]}],
    [{"recordsFiltered": 3, "data": [linha(i, **{"Valor Global": "?"}) for i in (1, 2, 3)]}],  # a página mudou
    [{"erro": "manutenção"}]])
def test_lista_pela_metade_nunca_passa_por_boa(monkeypatch, paginas):
    with pytest.raises(ValueError):
        fonte(monkeypatch, paginas)[0].lista("160285")


def test_pagina_fora_do_ar_vira_erro_de_rede(monkeypatch):
    with pytest.raises(RuntimeError, match="Transparência"):
        fonte(monkeypatch, [OSError("503")])[0].lista("160285")


# ---------------------------------------------------------------- recusa, espera pedida e prazo total (24/12/2026)
def http(codigo, espera=None):
    h = email.message.Message()
    if espera is not None:
        h["Retry-After"] = espera
    return urllib.error.HTTPError("https://exemplo.invalid", codigo, "x", h, None)


@pytest.mark.parametrize("codigo", [401, 403])
def test_recusa_do_site_encerra_na_primeira(monkeypatch, codigo):
    t, pedidos = fonte(monkeypatch, [http(codigo)])
    with pytest.raises(P.Recusada) as e:
        t.lista("160285")
    assert len(pedidos) == 1 and mud.motivo(e.value) == "recusa"


def test_429_espera_o_tempo_pedido_e_longo_demais_vira_recusa(monkeypatch):
    t, pedidos = fonte(monkeypatch, [http(429, "7"), {"recordsFiltered": 1, "data": [linha(1)]}])
    esperas = []
    monkeypatch.setattr(P.time, "sleep", esperas.append)
    assert len(t.lista("160285")) == 1 and esperas == [7]
    for pedido in ("3600", email.utils.format_datetime(dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1))):
        t, pedidos = fonte(monkeypatch, [http(429, pedido)])
        with pytest.raises(P.Recusada):
            t.lista("160285")
        assert len(pedidos) == 1


def test_429_sem_tempo_pedido_espera_quinze_segundos(monkeypatch):
    t, _ = fonte(monkeypatch, [http(429), {"recordsFiltered": 1, "data": [linha(1)]}])
    esperas = []
    monkeypatch.setattr(P.time, "sleep", esperas.append)
    assert len(t.lista("160285")) == 1 and esperas == [15]


def test_defeito_do_servidor_repete_e_e_de_rede(monkeypatch):
    t, pedidos = fonte(monkeypatch, [http(503)])
    with pytest.raises(RuntimeError) as e:
        t.lista("160285")
    assert len(pedidos) == 2 and mud.motivo(e.value) == "rede"


def test_pagina_que_mudou_e_formato_nao_rede(monkeypatch):
    with pytest.raises(RuntimeError) as e:
        fonte(monkeypatch, [ValueError("a página mudou")])[0].lista("160285")
    assert mud.motivo(e.value) == "formato"


def test_prazo_total_interrompe_a_repeticao_e_a_resposta_lenta(monkeypatch):
    relogio = [0.0]
    monkeypatch.setattr(P.time, "monotonic", lambda: relogio[0])
    t = P.Transparencia(ate=100)
    assert t._resta() == P.LIMITE
    relogio[0] = 70
    assert t._resta() == 30

    class Gota(io.BytesIO):
        def read1(self, n=-1):
            relogio[0] += 10
            return b"x"
    with pytest.raises(P.SemTempo):
        t._repetir(lambda: t._corpo(Gota()))
    assert relogio[0] <= 100
    relogio[0], chamadas = 99.5, []

    def cai():
        chamadas.append(1)
        raise OSError("caiu")
    with pytest.raises(P.SemTempo) as e:
        t._repetir(cai)
    assert len(chamadas) == 1 and mud.motivo(e.value) == "tempo"


def test_conexao_que_cai_no_meio_e_defeito_de_rede():
    class Meio(io.BytesIO):
        length = 5
    with pytest.raises(OSError, match="interrompida"):
        P.Transparencia()._corpo(Meio(b"abc"))
    assert P.Transparencia()._corpo(io.BytesIO("ação".encode())) == "ação"
