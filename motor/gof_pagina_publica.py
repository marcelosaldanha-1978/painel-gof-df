# -*- coding: utf-8 -*-
"""
gof_pagina_publica.py (v1.1, 24dez2026) — leitura da página pública de Transparência do Contratos.gov.br, sem login.

É a consulta que qualquer cidadão faz em contratos.comprasnet.gov.br/transparencia/contratos; não é a API desativada em
dezembro de 2026 (chamado 66265181). Uma pesquisa por UG gestora traz todos os contratos com situação «Ativo», inclusive os de
origem 167, com prazo, valor, histórico de termos, garantias, empenhos vinculados e responsáveis. O contrato que deixa a lista
tem a ficha própria lida pelo id, que diz a situação (Encerrado, Rescindido, Inativo).

Cuidados medidos em 24/12/2026:
  - a página mistura designações de responsáveis antigas e atuais e não diz quais estão ativas;
  - a data do «Termo de Encerramento» do histórico é a do dia da consulta, não a do ato;
  - prazo pode vir «Indeterminado»; o amparo traz só a lei, sem o artigo.
Coluna faltando, total que não fecha, contrato repetido ou de outra UG -> ValueError: leitura pela metade nunca passa por boa.
Recusa do site (401, 403, ou 429 com espera longa) encerra a leitura na hora: não se insiste nem se contorna. Em 429, espera-se o
tempo pedido. `ate` é o prazo total (time.monotonic) das leituras da montagem; vale também para resposta que chega aos poucos.
"""
import datetime as dt
import email.utils
import http.cookiejar
import json
import re
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser

import gof_http as cap

PAGINA = "https://contratos.comprasnet.gov.br/transparencia/contratos"
AGENTE = "Mozilla/5.0 (compatible; leitor-de-dados-publicos)"
LOTE = 100
LIMITE = 60       # segundos por resposta
TENTATIVAS = 3
ILEGIVEIS_MAXIMO = 0.1
CAMPOS = ("Unidade da Prestação do Serviço", "Unidade Gestora Origem do Contrato", "Receita / Despesa", "Número Contrato",
          "PNCP", "Número da Compra", "Modalidade da Compra", "Amparo Legal", "Tipo", "Categoria", "Fornecedor", "Objeto",
          "Vig. Início", "Vig. Fim", "Situação", "Valor Global", "Histórico", "Empenhos", "Garantias", "Itens", "Responsáveis",
          "Processo")
OPCIONAIS = ("PNCP", "Processo")  # a ficha de contrato fora do PNCP não traz a linha


class Recusada(RuntimeError):
    """O site recusou o acesso."""
    classe = "recusa"


class SemTempo(RuntimeError):
    """O prazo total das leituras acabou."""
    classe = "tempo"


def espera_pedida(e):
    """Retry-After (segundos ou data) da resposta 429 -> segundos; sem ele, None."""
    v = str((e.headers or {}).get("Retry-After") or "").strip()
    if v.isdigit():
        return int(v)
    try:
        return max(0.0, (email.utils.parsedate_to_datetime(v) - dt.datetime.now(dt.timezone.utc)).total_seconds())
    except (TypeError, ValueError):
        return None


def limpo(s):
    return " ".join(str(s or "").split())


class _Tabelas(HTMLParser):
    """Tabelas aninhadas -> linhas de células {texto, titulo, link, sub}."""

    def __init__(self):
        super().__init__()
        self.pilha, self.fora = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.pilha.append({"linhas": [], "linha": None, "cel": None})
        elif self.pilha:
            t = self.pilha[-1]
            if tag == "tr":
                t["linha"] = []
            elif tag in ("td", "th"):
                t["cel"] = {"texto": "", "titulo": None, "link": None, "sub": None}
            elif t["cel"] is not None:
                a = dict(attrs)
                if tag == "span" and a.get("title") and "<a " not in a["title"]:
                    t["cel"]["titulo"] = t["cel"]["titulo"] or a["title"]
                elif tag == "a":
                    t["cel"]["link"] = t["cel"]["link"] or a.get("href")

    def handle_endtag(self, tag):
        if not self.pilha:
            return
        t = self.pilha[-1]
        if tag in ("td", "th"):
            if t["cel"] is not None and t["linha"] is not None:
                t["linha"].append(t["cel"])
            t["cel"] = None
        elif tag == "tr":
            if t["linha"] is not None:
                t["linhas"].append(t["linha"])
            t["linha"] = None
        elif tag == "table":
            self.pilha.pop()
            if self.pilha and self.pilha[-1]["cel"] is not None:
                self.pilha[-1]["cel"]["sub"] = t["linhas"]
            else:
                self.fora.append(t["linhas"])

    def handle_data(self, dado):
        if self.pilha and self.pilha[-1]["cel"] is not None:
            self.pilha[-1]["cel"]["texto"] += dado


def tabelas(html):
    p = _Tabelas()
    p.feed(html)
    p.close()
    return p.fora


def _texto(cel):
    """O atributo title traz o texto inteiro; a célula mostra só o começo dos textos longos."""
    return limpo(cel["titulo"] or cel["texto"])


def _sub(cel):
    """Tabela dentro da célula -> [{coluna: texto}]; a linha «Nenhum registro encontrado» não entra."""
    if not cel["sub"]:
        return []
    cab = [limpo(x["texto"]) for x in cel["sub"][0]]
    return [dict(zip(cab, map(_texto, linha), strict=True)) for linha in cel["sub"][1:] if len(linha) == len(cab)]


def data(v):
    """'20/04/2027' ou '2027-04-20' -> ISO; «Indeterminado», vazio ou ilegível -> None."""
    v = limpo(v)
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(v[:10], formato).date().isoformat()
        except ValueError:
            continue
    return None


def dinheiro(v):
    """'R$ 1.234,56' ou '1234.56' -> 1234.56; ilegível ou ambíguo ('844.020') -> None (nulo não é zero)."""
    v = limpo(v).replace("R$", "").strip()
    if not re.fullmatch(r"-?[\d.,]+", v) or re.fullmatch(r"-?\d{1,3}(\.\d{3})+", v):
        return None
    try:
        return round(cap.num(v) if "," in v else float(v), 2)
    except ValueError:
        return None


def decimal(v):
    """Preço unitário do item, com todas as casas ('0.796'); ilegível -> None."""
    v = limpo(v)
    return float(v) if re.fullmatch(r"\d+(\.\d+)?", v) else None


def acrescimo(texto):
    """'... O ACRÉSCIMO NO VALOR DE R$ 1.904,29 (...)' -> 1904.29. Só o número sai do texto livre do termo."""
    m = re.search(r"ACR[ÉE]SCIMO\s+(?:NO|DO|DE)\s+(?:VALOR\s+)?(?:DE\s+)?R\$\s*([\d.]+,\d{2})", str(texto or "").upper())
    return dinheiro(m.group(1)) if m else None


def _ug(v):
    m = re.match(r"\d{6}\b", v)
    return m.group(0) if m else ""


def registro(id_, cel):
    """Células por rótulo -> contrato no formato que a rotina usa. Número, situação e UG são obrigatórios; prazo ou valor
    ilegível marca só este contrato (`ilegivel`), para não derrubar a lista inteira."""
    t = {k: _texto(cel[k]) for k in CAMPOS if k in cel}
    doc, _, nome = t["Fornecedor"].partition(" - ")
    m = re.search(r"/contratos/(\d{14})/(\d{4})/(\d+)", str((cel.get("PNCP") or {}).get("link") or ""))
    r = {"id": int(id_), "numero": t["Número Contrato"], "tipo": t["Tipo"], "ug": _ug(t["Unidade da Prestação do Serviço"]),
         "ug_origem": _ug(t["Unidade Gestora Origem do Contrato"]), "situacao": t["Situação"],
         "receita_despesa": t["Receita / Despesa"], "objeto": t["Objeto"], "categoria": t["Categoria"],
         "modalidade": t["Modalidade da Compra"], "licitacao_numero": t["Número da Compra"], "amparo_legal": t["Amparo Legal"],
         "fornecedor": {"nome": nome.strip(), "cnpj_cpf_idgener": doc.strip()},
         "vigencia_inicio": data(t["Vig. Início"]), "vigencia_fim": data(t["Vig. Fim"]),
         "indeterminado": t["Vig. Fim"].lower().startswith("indetermin"), "valor_global": dinheiro(t["Valor Global"]),
         "controle_pncp": "%s-2-%06d/%s" % (m.group(1), int(m.group(3)), m.group(2)) if m else None,
         "historico": [{"tipo": h.get("Tipo"), "numero": h.get("Número"), "data_assinatura": data(h.get("Data Assinatura")),
                        "vigencia_inicio": data(h.get("Data Início")), "vigencia_fim": data(h.get("Data Fim")),
                        "valor_global": dinheiro(h.get("Vlr. Global")), "acrescimo": acrescimo(h.get("Observação"))} for h in _sub(cel["Histórico"])],
         "garantias": [{"tipo": g.get("Tipo"), "fim": data(g.get("Vencimento")), "valor": dinheiro(g.get("Valor"))}
                       for g in _sub(cel["Garantias"])],
         "empenhos": [{"ug": e.get("UG"), "ne": e.get("Número")} for e in _sub(cel["Empenhos"])],
         "itens": [{"item": i.get("Item"), "unitario": decimal(i.get("Valor Unitário"))} for i in _sub(cel["Itens"])],
         "processo": re.sub(r"\D", "", t.get("Processo") or "") or None,
         "responsaveis": [{"funcao_id": x.get("Tipo"), "usuario": x.get("Nome")} for x in _sub(cel["Responsáveis"])]}
    if not r["numero"] or not r["situacao"] or not r["ug"]:
        raise ValueError("contrato %s sem número, situação ou UG legível" % id_)
    r["ilegivel"] = " e ".join(["valor"] * (r["valor_global"] is None) + ["prazo"] * (not (r["vigencia_fim"] or r["indeterminado"])))
    return r


class Transparencia:
    """Sessão na página pública: uma abertura (cookie e chave do formulário) e uma pesquisa por UG."""

    def __init__(self, limite=LIMITE, tentativas=TENTATIVAS, ate=None):
        self.limite, self.tentativas, self.sessao = limite, tentativas, None
        self.ate = float("inf") if ate is None else ate

    def _resta(self):
        """Segundos para a próxima espera de rede; prazo esgotado -> SemTempo."""
        resta = self.ate - time.monotonic()
        if resta <= 1:
            raise SemTempo("Transparência do Contratos.gov.br: prazo das leituras esgotado")
        return min(self.limite, resta)

    def _corpo(self, r):
        return cap.corpo(r, self._resta).decode("utf-8")

    def _repetir(self, f):
        for i in range(self.tentativas):
            try:
                return f()
            except SemTempo:
                raise
            except Exception as e:  # noqa: BLE001 (rede pública instável; repete com espera)
                self.sessao = None
                codigo, espera = cap.codigo_do_site(e, PAGINA, registrar=False), 2 * (i + 1)
                if codigo == 429:
                    pedida = espera_pedida(e)
                    espera = 15 * (i + 1) if pedida is None else pedida
                ultima = i == self.tentativas - 1
                if codigo in (401, 403) or codigo == 429 and (ultima or espera > cap.ESPERA_MAXIMA):
                    cap.RECUSOU.add(cap.site_de(PAGINA))
                    raise Recusada("Transparência do Contratos.gov.br recusou o acesso (HTTP %s)" % codigo) from e
                if ultima:
                    raise RuntimeError("Transparência do Contratos.gov.br: %s" % str(e)[-160:]) from e
                if time.monotonic() + espera >= self.ate:
                    raise SemTempo("Transparência do Contratos.gov.br: prazo das leituras esgotado") from e
                time.sleep(espera)
                # Outra leitura pode ter registrado recusa durante a espera.
                if cap.site_de(PAGINA) in cap.RECUSOU:
                    raise Recusada("Acesso recusado em outra consulta ao site") from e

    def _abrir(self):
        jarro = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(urllib.request.HTTPSHandler(context=cap.TLS),
                                         urllib.request.HTTPCookieProcessor(jarro))
        op.addheaders = [("User-Agent", AGENTE)]
        onde, mais = cap.rota(PAGINA)
        with op.open(urllib.request.Request(onde, headers=mais), timeout=self._resta()) as r:
            html = self._corpo(r)
        chave = re.search(r'name="csrf-token"\s+content="([^"]+)"', html)
        colunas = [limpo(x) for x in re.findall(r"<th[^>]*data-orderable[^>]*>\s*([^<]*)", html)]
        if not chave or not set(CAMPOS) - {"Processo"} <= set(colunas):
            raise ValueError("a página mudou: chave ou colunas não localizadas")
        self.sessao = op, chave.group(1), colunas

    def _pesquisar(self, ug, inicio):
        if not self.sessao:
            self._abrir()
        op, chave, colunas = self.sessao
        corpo = [("draw", 1), ("start", inicio), ("length", LOTE), ("search[value]", ""), ("search[regex]", "false")]
        for i in range(len(colunas)):
            corpo += [("columns[%d][data]" % i, i), ("columns[%d][searchable]" % i, "true"),
                      ("columns[%d][orderable]" % i, "true"), ("columns[%d][search][value]" % i, "")]
        onde, mais = cap.rota("%s/search?%s" % (PAGINA, urllib.parse.urlencode({"unidade": ug})))
        req = urllib.request.Request(onde,
                                     data=urllib.parse.urlencode(corpo).encode(),
                                     headers={"X-CSRF-TOKEN": chave, "X-Requested-With": "XMLHttpRequest",
                                              "Accept": "application/json", **mais})
        with op.open(req, timeout=self._resta()) as r:
            return json.loads(self._corpo(r)), colunas

    def lista(self, ug):
        """Contratos «Ativo» da UG gestora, conferidos: total que fecha, sem repetição, todos da UG pedida."""
        out, total = {}, None
        while total is None or len(out) < total:
            inicio = len(out)
            d, colunas = self._repetir(lambda i=inicio: self._pesquisar(ug, i))
            linhas = d.get("data") if isinstance(d, dict) else None
            if not isinstance(linhas, list):
                raise ValueError("resposta da Transparência fora do formato")
            total = int(d["recordsFiltered"])
            for linha in linhas:
                r = linha_lista(linha, colunas)
                if r["ug"] != str(ug) or r["id"] in out:
                    raise ValueError("contrato de outra UG ou repetido na lista")
                out[r["id"]] = r
            if len(out) == inicio and total > inicio:
                raise ValueError("Transparência informou %d contrato(s) e entregou %d" % (total, inicio))
        if len(out) != total:
            raise ValueError("Transparência informou %d contrato(s) e entregou %d" % (total, len(out)))
        ruins = sum(bool(r["ilegivel"]) for r in out.values())
        if ruins > max(2, ILEGIVEIS_MAXIMO * total):  # não é um cadastro ruim: a página mudou
            raise ValueError("%d de %d contratos sem prazo ou valor legível" % (ruins, total))
        return list(out.values())

    def ficha(self, id_):
        """Ficha de um contrato, qualquer que seja a situação."""
        def buscar():
            onde, mais = cap.rota("%s/%d" % (PAGINA, int(id_)))
            req = urllib.request.Request(onde, headers={"User-Agent": AGENTE, **mais})
            with urllib.request.urlopen(req, timeout=self._resta(), context=cap.TLS) as r:
                return self._corpo(r)
        return ler_ficha(id_, self._repetir(buscar))


def linha_lista(linha, colunas):
    """Linha da pesquisa (uma célula HTML por coluna) -> registro. O id vem da coluna de ações."""
    if len(linha) != len(colunas):
        raise ValueError("linha da Transparência com %d colunas, esperadas %d" % (len(linha), len(colunas)))
    m = re.search(r"/transparencia/contratos/(\d+)", linha[-1])
    if not m:
        raise ValueError("linha da Transparência sem o id do contrato")
    cel = {}
    for nome, html in zip(colunas, linha, strict=True):
        if nome in CAMPOS:
            cel[nome] = tabelas("<table><tr><td>%s</td></tr></table>" % html)[0][0][0]
    return registro(m.group(1), cel)


def ler_ficha(id_, html):
    ts = tabelas(html)
    cel = {limpo(x[0]["texto"]): x[1] for x in (ts[0] if ts else []) if len(x) >= 2}
    if not set(CAMPOS) - set(OPCIONAIS) <= set(cel):
        raise ValueError("ficha do contrato %s fora do formato" % id_)
    return registro(id_, cel)
