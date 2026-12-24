# -*- coding: utf-8 -*-
"""
gof_dou.py (v1.0, 24dez2026) — conferência de PUBLICAÇÃO dos contratos no Diário Oficial da União (Seção 3).

A leitura do DOU (INLABS, da Imprensa Nacional) é feita fora daqui, em serviço próprio na nuvem, que entrega um JSON
pequeno, só com UG, número, ato, data, página e fim de vigência. Este módulo confere esse JSON contra a carteira do painel.

Regras (24/12/2026):
  - o DOU não muda prazo nem valor: prazo diferente vira «DOU a conferir» no contrato; valor diferente no extrato do último
    termo vira «valor a conferir» e sai do teto da OMDS (gof_contratos.conferir_valor);
  - rescisão publicada tira o contrato das contagens e o leva para «a conferir», e assim fica se o DOU faltar no dia seguinte;
  - extrato de contrato que a lista não tem, e extrato sem número legível, aparecem como aviso da OMDS;
  - dia não lido aparece como «não lido», nunca como «nada publicado»; arquivo ausente, velho ou fora do formato -> o DOU
    inteiro sai como «não lido» e a montagem segue;
  - do JSON só passam os campos conhecidos, com formato conferido: nenhum texto livre de fora chega à página.
"""
import datetime as dt
import json
import re
from pathlib import Path

import gof_http as cap

VALIDADE = 5  # dias: cobre fim de semana com feriado encostado; mais velho que isso = não lido
DIAS_AVISO = 60  # extrato sem contrato na lista, ou sem número legível, deixa de ser avisado depois disso
ATOS = {"contrato": "contrato", "aditivo": "termo aditivo", "apostilamento": "apostila", "rescisao": "rescisão"}
RE_NUM = re.compile(r"\d{1,6}/\d{4}")
ESTADOS = ("lido", "nao_lido", "sem_edicao")


def _data(v):
    try:
        return dt.date.fromisoformat(str(v or "")[:10]).isoformat()
    except ValueError:
        return None


def _numero(v):
    """Número com 5 algarismos, como no cadastro: '45/2024' -> '00045/2024'."""
    v = str(v or "").strip()
    return "%05d/%s" % (int(v.split("/")[0]), v.split("/")[1]) if RE_NUM.fullmatch(v) else None


def _extrato(x):
    r = {"ug": str(x.get("ug") or ""), "numero": _numero(x.get("numero")), "ato": x.get("ato"),
         "processo": re.sub(r"\D", "", str(x.get("processo") or "")),
         "numero_ato": _numero(x.get("numero_ato")), "data": _data(x.get("data_dou")),
         "pagina": re.sub(r"\D", "", str(x.get("pagina") or ""))[:5], "fim": _data(x.get("vigencia_fim")),
         "valor": x.get("valor") if isinstance(x.get("valor"), (int, float)) and not isinstance(x.get("valor"), bool) else None}
    if r["ato"] not in ATOS or not r["numero"] or not r["data"] or not re.fullmatch(r"\d{6}", r["ug"]):
        raise ValueError("extrato fora do formato")
    if x.get("vigencia_fim") and not r["fim"]:
        raise ValueError("fim de vigência ilegível no extrato")
    return r


def _a_ler(x):
    """Retificação ou extrato fora do padrão, em que o número não foi lido com segurança: só UG, data e página."""
    r = {"ug": str(x.get("ug") or ""), "data": _data(x.get("data_dou")), "pagina": re.sub(r"\D", "", str(x.get("pagina") or ""))[:5]}
    if not r["data"]:
        raise ValueError("item a ler sem data")
    return r


def ler(origem, hoje):
    """`origem`: endereço https ou arquivo; vazio -> None (conferência desligada). Nunca levanta exceção."""
    if not origem:
        return None
    try:
        d = cap.http(origem, tentativas=2, limite=40) if str(origem).startswith("https://") else json.loads(
            Path(origem).read_text(encoding="utf-8"))
        if d.get("versao") != 1:
            raise ValueError("versão desconhecida")
        gerado = dt.date.fromisoformat(str(d["gerado_em"])[:10])
        if not 0 <= (hoje - gerado).days <= VALIDADE:
            raise ValueError("leitura de %s" % gerado)
        edicoes = {_data(e["data"]): e["estado"] for e in d["edicoes"]}
        if not edicoes or None in edicoes or any(e not in ESTADOS for e in edicoes.values()):
            raise ValueError("edições fora do formato")
        # a leitura pode ter parado sem o arquivo dizer: dia útil depois da última edição informada também é «não lido»
        ultima = dt.date.fromisoformat(max(edicoes))
        if (hoje - ultima).days > VALIDADE:
            raise ValueError("última edição informada é de %s" % ultima)
        for i in range(1, (hoje - ultima).days):
            d_i = ultima + dt.timedelta(days=i)
            if d_i.weekday() < 5:
                edicoes[d_i.isoformat()] = "nao_lido"
        lidas = sorted(k for k, e in edicoes.items() if e == "lido")
        return {"estado": "lido" if lidas else "nao_lido", "de": lidas[0] if lidas else min(edicoes), "ate": max(edicoes),
                "ultima_lida": lidas[-1] if lidas else None,
                "nao_lidas": sorted(k for k, e in edicoes.items() if e == "nao_lido"),
                "extratos": [_extrato(x) for x in d["extratos"]],
                "a_ler": [_a_ler(x) for x in d.get("a_ler") or []]}
    except (RuntimeError, OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        print("DOU: não lido (%s)" % str(e)[-120:])
        return {"estado": "nao_lido", "extratos": [], "nao_lidas": []}


def _br(iso):
    return "/".join(reversed(iso.split("-")))


def _rotulo(x):
    pag = ", p. %s" % x["pagina"] if x["pagina"] else ""
    ato = ATOS[x["ato"]] + (" %s" % x["numero_ato"] if x["numero_ato"] and x["ato"] != "contrato" else "")
    return "%s no DOU de %s%s" % (ato, _br(x["data"]), pag)


def conferir(ug, contratos, fora, dou, hoje):
    """Anota cada contrato com o último extrato publicado. -> (contratos, avisos: extratos sem contrato na lista e a ler).

    O extrato é do contrato de mesmo número e mesmo processo; faltando o processo num dos lados, vale o número, se for único.
    Rescisão publicada fica guardada em `trava`: um dia sem leitura do DOU não devolve o contrato às contagens. A leitura
    cobre os últimos meses: o que veio de extrato anterior a ela (`data`) também fica."""
    if dou is False:
        return contratos, []
    lido = bool(dou) and dou["estado"] == "lido"
    for c in contratos:
        x = c.get("dou") or {}
        if not (x.get("data", "9999") < dou["de"] if lido else dou and not x.get("conferir")):
            c.pop("dou", None)  # `trava` e `valor_dou` ficam: vêm da última leitura boa
    if not lido:
        return contratos, []

    def do_contrato(x, c):
        return x["numero"] == c["numero"] and (not x["processo"] or not c.get("processo") or x["processo"] == c["processo"])
    por = {}
    for x in sorted(dou["extratos"], key=lambda x: x["data"]):
        if x["ug"] == str(ug):
            por.setdefault(x["numero"], []).append(x)
    for c in contratos:
        xs = [x for x in por.get(c["numero"], []) if do_contrato(x, c)]
        if (c.get("trava") or {}).get("fonte") == "DOU" and c["trava"].get("data", "9999") >= dou["de"]:
            c.pop("trava")
        if (c.get("valor_dou") or {}).get("data", "9999") >= dou["de"]:
            c.pop("valor_dou", None)
        if not xs:
            continue
        if any(sum(do_contrato(x, y) for y in contratos) > 1 for x in xs):  # não dá para saber de qual dos contratos ele é
            c["dou"] = {"data": xs[-1]["data"],
                        "texto": "%s; há mais de um contrato com este número" % _rotulo(xs[-1]).capitalize(), "conferir": True}
            continue
        x = next((x for x in reversed(xs) if x["valor"] is not None), None)
        if x and x["data"] >= (c.get("ultimo_termo") or ""):  # extrato do último termo: tem de repetir o valor do cadastro
            c["valor_dou"] = {"valor": round(float(x["valor"]), 2), "data": x["data"], "texto": "DOU de %s%s" % (
                _br(x["data"]), ", p. %s" % x["pagina"] if x["pagina"] else "")}
        resc = next((x for x in xs if x["ato"] == "rescisao"), None)
        com_fim = [x for x in xs if x["fim"]]
        if resc:
            c["dou"] = {"data": resc["data"], "texto": "Publicado: %s" % _rotulo(resc), "conferir": True}
            c.setdefault("trava", {"fonte": "DOU", "data": resc["data"], "texto": "rescisão publicada no DOU de %s" % _br(resc["data"])})
        elif com_fim:
            x = com_fim[-1]
            fim = c.get("vigencia_fim") or ""
            # extrato antigo, já superado por prorrogação posterior, não é divergência
            divergente = x["fim"] > fim or (x["fim"] < fim and x is xs[-1] and x["data"] >= (c.get("ultimo_termo") or ""))
            c["dou"] = {"data": x["data"], "texto": "Publicado: %s%s" % (_rotulo(x), ", com fim em %s; diferente do prazo desta lista" % _br(x["fim"])
                                                     if divergente else ""), "conferir": divergente}
        else:
            c["dou"] = {"data": xs[-1]["data"], "texto": "Publicado: %s, sem fim de vigência no extrato" % _rotulo(xs[-1]), "conferir": False}
    baixados = {f["numero"] for f in fora}
    corte = (hoje - dt.timedelta(days=DIAS_AVISO)).isoformat()
    sobra = {n: [x for x in xs if not any(do_contrato(x, c) for c in contratos)] for n, xs in por.items() if n not in baixados}
    avisos = [{"numero": n, "texto": _rotulo(xs[-1])} for n, xs in sorted(sobra.items())
              if xs and xs[-1]["data"] >= corte and (xs[-1]["fim"] or "9999") >= hoje.isoformat()]  # vencido e fora da lista: já encerrado
    avisos += [{"numero": "extrato sem número legível", "texto": "DOU de %s%s" % (_br(x["data"]), ", p. %s" % x["pagina"]
                                                                              if x["pagina"] else "")}
               for x in dou.get("a_ler") or [] if x["ug"] == str(ug) and x["data"] >= corte]
    return contratos, avisos
