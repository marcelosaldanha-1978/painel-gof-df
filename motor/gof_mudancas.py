# -*- coding: utf-8 -*-
"""
gof_mudancas.py (v1.0, 24dez2026) — o que mudou no cadastro de cada contrato desde a última leitura, e o registro das leituras.

Pedido do usuário em 24/12/2026 (salvaguardas da C30 na rotina atual). Só avisa: nenhuma mudança tira contrato das contagens nem
altera valor ou prazo. A comparação é do cadastro com o próprio cadastro (id da ficha), lido nas duas vezes na página pública;
prazo trazido pelo Compras ou pelo PNCP e valor provado no contrato assinado não entram nela. O aviso fica DIAS_MUDANCA dias no
cartão, porque há várias montagens por dia.

Registro (`leituras.json`, ao lado de contratos.json): unidade, hora, resultado e motivo de cada leitura da página pública. Serve
para decidir com medida se faz falta uma segunda via: dois dias, em 30, terminados com unidade sem leitura por defeito de rede,
ou dois dias úteis seguidos. Só guarda a classe da falha, nunca o texto do erro nem endereço.
"""
import datetime as dt
import json
import re

DIAS_MUDANCA = 15
MAXIMO = 10              # mudanças guardadas por contrato
DIAS_REGISTRO = 60
JANELA_CRITERIO = 30
AVISO, MARCA = "Mudou no cadastro", ["mudou no cadastro", "orange"]


def _dia(v):
    try:
        return dt.date.fromisoformat(str(v or "")[:10])
    except ValueError:
        return None


def _br(iso):
    return "/".join(reversed(str(iso or "")[:10].split("-")))


def _reais(v):
    return "R$ " + f"{v:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


def _data(v):
    return _br(v) if v else "sem data"


def _digitos(v):
    return re.sub(r"\D", "", str(v or ""))


def _nome(v):
    return re.sub(r"\W+", " ", str(v or "")).strip().casefold()


# campo no contrato, nome no aviso, forma de comparar, forma de mostrar
CAMPOS = (("numero", "número", str, str),
          ("documento", "CNPJ ou CPF do fornecedor", _digitos, str),
          ("fornecedor", "nome do fornecedor", _nome, str),
          ("ug_origem", "UG de origem", str, str),
          ("vigencia_inicio", "início da vigência", lambda v: v or "", _data),
          ("fim_lido", "fim do prazo", lambda v: v or "", lambda v: _br(v) if v else "indeterminado"),
          ("valor_global_teto", "valor global", lambda v: round(v or 0.0, 2), _reais))
PESSOAIS = ("fornecedor", "documento")


def comparar(antes, c, hoje):
    """Leitura anterior e atual do mesmo contrato, as duas da página pública -> [{em, campo, de, para, ato}].
    `sem_base`: a leitura anterior tinha valor ou prazo ilegível, sem outra antes dela. Campo que ela não guardava não conta."""
    if not antes or not antes.get("id_api") or antes["id_api"] != c.get("id_api") or antes.get("sem_base"):
        return []
    ato = None  # a leitura anterior não guardava os termos: nada se diz deles
    if "termos" in antes:
        ato = "; ".join(t for t in c.get("termos") or [] if t not in antes["termos"])
    out, bons = [], antes.get("ultimo_bom") or {}
    for k, nome, igual, mostra in CAMPOS:
        velho, novo = antes.get(k), c.get(k)
        if k != "fim_lido":  # nele, vazio é prazo indeterminado; nos outros, campo que não veio: vale o último lido
            velho = bons.get(k) if velho in (None, "") else velho
            if velho in (None, ""):
                continue
            if novo in (None, ""):
                c.setdefault("ultimo_bom", {})[k] = velho
                continue
        if igual(velho) != igual(novo):
            out.append({"em": hoje.isoformat(), "campo": k, "texto": "%s, de %s para %s" % (nome, mostra(velho), mostra(novo)), "ato": ato})
    return out


def avisar(c, hoje):
    """Escreve no cartão as mudanças ainda recentes e esquece as antigas. Pode rodar mais de uma vez sobre o mesmo contrato."""
    vale = [m for m in c.get("mudancas") or [] if _dia(m["em"]) and 0 <= (hoje - _dia(m["em"])).days <= DIAS_MUDANCA][-MAXIMO:]
    c["notas"] = [n for n in c.get("notas") or [] if not n.startswith(AVISO)]
    c["marcas"] = [m for m in c.get("marcas") or [] if m != MARCA]
    if not vale:
        c.pop("mudancas", None)
        return c
    c["mudancas"] = vale
    grupos = {}
    for m in vale:
        grupos.setdefault((m["em"], m["ato"]), []).append(m["texto"])
    c["notas"] = ["%s, visto em %s: %s%s." % (AVISO, _br(em), "; ".join(ts), "" if ato is None else " (termo novo no histórico: %s)" % ato
                                               if ato else " (sem termo novo no histórico)")
                  for (em, ato), ts in grupos.items()] + c["notas"]
    c["marcas"].append(MARCA)
    return c


# ---------------------------------------------------------------- registro das leituras
def motivo(e):
    """Exceção da leitura -> classe da falha: 'recusa', 'tempo', 'formato' ou 'rede'."""
    while e is not None:
        classe = getattr(e, "classe", None)
        if classe:
            return classe
        if isinstance(e, ValueError):
            return "formato"
        e = e.__cause__
    return "rede"


def _dias_sem_leitura(registro, hoje):
    """Dias da janela em que a última leitura de alguma unidade falhou por defeito de rede."""
    ultima = {}
    for x in registro:
        ultima[x["em"][:10], x["ug"]] = x
    return sorted({d for (d, _), x in ultima.items() if x["resultado"] != "lida" and x["motivo"] in ("rede", "tempo")
                   and 0 <= (hoje - _dia(d)).days < JANELA_CRITERIO})


def precisa_segunda_via(registro, hoje):
    """Critério de 24/12/2026: dois dias na janela, o que já cobre dois dias úteis seguidos. -> os dias, ou []."""
    dias = [d for d in _dias_sem_leitura(registro, hoje) if d < hoje.isoformat()]  # o dia de hoje ainda pode ter outra montagem
    return dias if len(dias) >= 2 else []


def registrar(arquivo, leituras, hoje):
    """Junta as leituras de hoje ao arquivo e apaga dele as de mais de DIAS_REGISTRO dias. Arquivo ilegível recomeça."""
    try:
        velho = json.loads(arquivo.read_text(encoding="utf-8"))["leituras"]
        velho = [x for x in velho if (hoje - _dia(x["em"])).days <= DIAS_REGISTRO and x["ug"] and x["resultado"] and "motivo" in x]
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        velho = []
    tudo = velho + leituras
    linhas = ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in tudo)
    arquivo.write_text('{"versao": 1, "leituras": [\n%s\n]}\n' % linhas, encoding="utf-8")
    return tudo
