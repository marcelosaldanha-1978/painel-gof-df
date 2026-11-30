# -*- coding: utf-8 -*-
"""
gof_extrato_tg.py (v2, 30nov2026; v1 de 09nov2026 no painel-mãe) — extrato SEM PESSOA da execução, versão 2:
EMPENHADO LÍQUIDO (contas 6229201xx = item 23 «despesas empenhadas» do TG = emissão + reforço − anulação).

A emissão bruta (522920101) vai junto, como apoio do B1. A ponte (gof_ponte_tg.py) monta as duas entradas a partir das
assinaturas do TG e chama `gerar()`; a conferência líquido 6229201xx = soma do item 23 é feita aqui, ao centavo.

Entradas (só onde os CSV do TG estão; nunca vão ao repositório):
  --liquido  CSV com uma linha por NE: emissão, reforço, anulação, líquido 6229201, modalidade e data de emissão.
  --chaves   CSV do TG «NE Informação Complementar» (item 23 por NE). Confere: soma do item 23 = soma do líquido.
Saída: JSON com {"versao": 2, "data_execucao", "origem", "base": "liquido_6229201", "total_item23", "ne": [...]}
       cada NE: documento, ug, data, valor (LÍQUIDO), valor_emitido (522920101), modalidade.
Sem favorecido, sem texto da NE. v2 (DF): sem o vínculo NE -> pregão da carteira GCALC do painel-mãe.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gof_config as cfg  # noqa: E402

RE_NE = re.compile(r"^(\d{6})\d{5}\d{4}NE\d{6}$")
CAMPOS = ("documento", "ug", "data", "valor", "valor_emitido", "modalidade")
UGS = cfg.ug_para_chave_160_depois_167()


def num(s):
    t = str(s or "").strip().replace('"', "")
    neg = t.startswith("(") or t.startswith("-")
    t = t.strip("()-").replace(".", "").replace(",", ".")
    v = float(t) if t else 0.0
    return -v if neg else v


def ler_liquido(caminho):
    linhas = list(csv.DictReader(open(caminho, encoding="utf-8-sig", newline=""), delimiter=";"))
    out = {}
    for r in linhas:
        doc = r["ne"].strip()
        if doc in out:
            raise ValueError("NE repetida no CSV do liquido: %s" % doc)
        out[doc] = r
    return out


def ler_chaves(caminho):
    """CSV do TG (cp1252, tab): colunas Ano, UG, nome, modalidade cod, modalidade nome, NE, Inf. Complementar, Descricao, item23."""
    texto = Path(caminho).read_bytes().decode("cp1252")
    out = {}
    for r in csv.reader(io.StringIO(texto), delimiter="\t"):
        if len(r) >= 9 and RE_NE.match(r[5].strip()):
            doc = r[5].strip()
            if doc in out:
                raise ValueError("NE repetida no CSV das chaves: %s" % doc)
            out[doc] = {"chave": r[6].strip(), "item23": num(r[8])}
    return out


def gerar(liquido, chaves, data_execucao, origem):
    so_liq = sorted(set(liquido) - set(chaves))
    so_cha = sorted(d for d in set(chaves) - set(liquido) if abs(chaves[d]["item23"]) > 0.005)
    if so_liq or so_cha:
        raise ValueError("NE sem par entre os dois CSV (liquido %d, chaves %d com valor): %s" % (len(so_liq), len(so_cha), (so_liq + so_cha)[:5]))
    t_liq = round(sum(num(r["empenhado_liquido_6229201"]) for r in liquido.values()), 2)
    t_23 = round(sum(c["item23"] for c in chaves.values()), 2)
    if abs(t_liq - t_23) > 0.01:
        raise ValueError("liquido 6229201 (%.2f) diferente do item 23 (%.2f)" % (t_liq, t_23))
    ne = []
    for doc in sorted(liquido):
        r = liquido[doc]
        ug = r["ug"].strip()
        if ug not in UGS:
            raise ValueError("UG fora das %d da OM: %s (%s)" % (len(UGS), ug, doc))
        ne.append({"documento": doc, "ug": ug, "data": r["dia_emissao"].strip(), "valor": round(num(r["empenhado_liquido_6229201"]), 2),
                   "valor_emitido": round(num(r["emissao_522920101"]), 2), "modalidade": r["modalidade"].strip()})
    return {"versao": 2, "data_execucao": data_execucao, "origem": origem,
            "base": "liquido_6229201", "total_item23": t_23, "campos": list(CAMPOS), "ne": ne}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--liquido", required=True)
    ap.add_argument("--chaves", required=True)
    ap.add_argument("--data-execucao", required=True)
    ap.add_argument("--saida", required=True)
    o = ap.parse_args(argv)
    origem = [{"arquivo": Path(c).name, "sha256": hashlib.sha256(Path(c).read_bytes()).hexdigest()} for c in (o.liquido, o.chaves)]
    ext = gerar(ler_liquido(o.liquido), ler_chaves(o.chaves), o.data_execucao, origem)
    Path(o.saida).write_text(json.dumps(ext, ensure_ascii=False, indent=0), encoding="utf-8")
    print("extrato v2: %d NE, liquido R$ %.2f, emitido R$ %.2f -> %s"
          % (len(ext["ne"]), sum(x["valor"] for x in ext["ne"]), sum(x["valor_emitido"] for x in ext["ne"]), o.saida))
    return 0


if __name__ == "__main__":
    sys.exit(main())
