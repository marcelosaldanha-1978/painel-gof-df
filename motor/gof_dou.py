# -*- coding: utf-8 -*-
"""
gof_dou.py (v1.0, 24dez2026) — conferência de PUBLICAÇÃO dos contratos no Diário Oficial da União (Seção 3).

A leitura do DOU (INLABS, da Imprensa Nacional) é feita fora daqui, em serviço próprio na nuvem, que entrega um JSON
pequeno, só com UG, número, ato, data, página e fim de vigência. Este módulo confere esse JSON contra a carteira do painel.

Regras (24/12/2026):
  - o DOU não muda prazo nem valor: prazo diferente vira «DOU a conferir» no contrato;
  - rescisão publicada tira o contrato das contagens e o leva para «a conferir»;
  - extrato de contrato que a lista não tem aparece como aviso da OMDS;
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
         "numero_ato": _numero(x.get("numero_ato")), "data": _data(x.get("data_dou")),
         "pagina": re.sub(r"\D", "", str(x.get("pagina") or ""))[:5], "fim": _data(x.get("vigencia_fim"))}
    if r["ato"] not in ATOS or not r["numero"] or not r["data"] or not re.fullmatch(r"\d{6}", r["ug"]):
        raise ValueError("extrato fora do formato")
    if x.get("vigencia_fim") and not r["fim"]:
        raise ValueError("fim de vigência ilegível no extrato")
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
        lidas = sorted(k for k, e in edicoes.items() if e == "lido")
        return {"estado": "lido" if lidas else "nao_lido", "de": min(edicoes), "ate": max(edicoes),
                "ultima_lida": lidas[-1] if lidas else None,
                "nao_lidas": sorted(k for k, e in edicoes.items() if e == "nao_lido"),
                "extratos": [_extrato(x) for x in d["extratos"]]}
    except (RuntimeError, OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        print("DOU: não lido (%s)" % str(e)[-120:])
        return {"estado": "nao_lido", "extratos": [], "nao_lidas": []}


def _br(iso):
    return "/".join(reversed(iso.split("-")))


def _rotulo(x):
    pag = ", p. %s" % x["pagina"] if x["pagina"] else ""
    ato = ATOS[x["ato"]] + (" %s" % x["numero_ato"] if x["numero_ato"] and x["ato"] != "contrato" else "")
    return "%s no DOU de %s%s" % (ato, _br(x["data"]), pag)


def conferir(ug, contratos, a_conferir, fora, dou):
    """Anota cada contrato com o último extrato publicado. -> (contratos, a_conferir, extratos sem contrato na lista)."""
    for c in contratos + a_conferir:
        c.pop("dou", None)
    if not dou or dou["estado"] != "lido":
        return contratos, a_conferir, []
    por = {}
    for x in sorted(dou["extratos"], key=lambda x: x["data"]):
        if x["ug"] == str(ug):
            por.setdefault(x["numero"], []).append(x)
    seguem = []
    for c in contratos + a_conferir:
        xs = por.pop(c["numero"], [])
        resc = next((x for x in xs if x["ato"] == "rescisao"), None)
        com_fim = [x for x in xs if x["fim"]]
        if resc:
            c["dou"] = {"texto": _rotulo(resc).capitalize().replace("dou", "DOU"), "conferir": True}
        elif com_fim:
            x = com_fim[-1]
            igual = x["fim"] == c["vigencia_fim"]
            c["dou"] = {"texto": "Publicado: %s%s" % (_rotulo(x), "" if igual else
                                                     ", com fim em %s; diferente do prazo desta lista" % _br(x["fim"])),
                        "conferir": not igual}
        elif xs:
            c["dou"] = {"texto": "Publicado: %s, sem fim de vigência no extrato" % _rotulo(xs[-1]), "conferir": False}
        if any(c is k for k in contratos):
            if resc:
                c["motivo"] = "rescisão publicada no DOU de %s" % _br(resc["data"])
                a_conferir = a_conferir + [c]
            else:
                seguem.append(c)
    encerrados = {f["numero"] for f in fora}
    sem = [{"numero": n, "texto": _rotulo(xs[-1])} for n, xs in sorted(por.items()) if n not in encerrados]
    return seguem, a_conferir, sem
