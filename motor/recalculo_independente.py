# -*- coding: utf-8 -*-
"""
recalculo_independente.py (v3, 30nov2026; v2 de 09nov2026 no painel-mãe) — portão 3 do painel GOF-DF.

Recalcula, SEM importar o motor, os números que o `dados.json` publica, a partir das mesmas fontes brutas (extrato sem
pessoa e os blocos publicados), e compara com tolerância de R$ 0,01. Se um número não bater, sai com código 1 e a
publicação não acontece (CI e montagem do `painel-gof-df`).

O que se recalcula:
  B1  total e nº de NE das 3 OMDS; por OMDS, UG 160 e 167; cada mês e a soma dos meses = total da OMDS. Extrato versão 2 = base
      LÍQUIDA; NE com valor 0,00 (anulada por inteiro) fora da contagem; emissão bruta de apoio; total líquido =
      total_item23 declarado no extrato.
  rp_por_ano, liquidacao e contratos, quando presentes: somas por OMDS/ano, índice, a liquidar = item 43 da régua,
      detalhe por NE, recontagem dos contratos e os campos de pessoa que o config permite (CPF sempre mascarado).
Uso: python recalculo_independente.py --dados saida/dados.json --extrato dados/execucao/ultimo.json
"""
import argparse
import datetime as dt
import json
import re
import sys
from collections import defaultdict
from pathlib import Path as _Path

sys.path.insert(0, str(_Path(__file__).resolve().parent))
import gof_config as cfg  # noqa: E402

TOL = 0.01
# UG -> OMDS (sempre as duas UG de cada OMDS)
UGS = cfg.ug_para_chave_intercalado()  # config/om.json


def _data(s):
    s = str(s or "").strip()
    for f in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(s[:10], f).date()
        except ValueError:
            pass
    return None


def igual(a, b):
    return abs(float(a) - float(b)) <= TOL


def conferir_v24(D):
    """Recalcula, SEM o motor, as somas dos blocos rp_por_ano e contratos publicados no dados.json.

    RP: por OMDS e ano = soma das UG; total da OMDS = soma dos anos; índice = (liquidado + cancelado) ÷ inscrito; a liquidar
    por UG = RPNP a liquidar (item 43) da régua publicada na mesma página, quando a régua for do mesmo dia.
    Contratos: quantidade, teto e contagens de vencimento = recontagem da lista; nenhum fornecedor nem CNPJ."""
    falhas = []
    rp = D.get("rp_por_ano")
    if rp and not rp.get("ausente"):
        campos = ("inscrito", "liquidado", "cancelado", "a_liquidar", "em_liquidacao", "bloqueado", "excetuado")
        soma = defaultdict(lambda: defaultdict(float))
        for x in rp["por_ug"]:
            for k in (x["ano"], "total"):
                for c in campos:
                    soma[(x["omds"], k)][c] += x[c]
        for x in rp["por_omds"]:
            for c in campos:
                if not igual(soma[(x["omds"], x["ano"])][c], x[c]):
                    falhas.append("RP %s %s %s: recalculado %.2f, publicado %.2f" % (x["omds"], x["ano"], c, soma[(x["omds"], x["ano"])][c], x[c]))
            ind = round(100 * (x["liquidado"] + x["cancelado"]) / x["inscrito"], 2) if abs(x["inscrito"]) > 0.005 else None
            if (ind is None) != (x["indice"] is None) or (ind is not None and abs(ind - x["indice"]) > 0.01):
                falhas.append("RP %s %s índice: recalculado %s, publicado %s" % (x["omds"], x["ano"], ind, x["indice"]))
        g = D.get("regua") or {}
        if g.get("data_dado") == rp.get("data_dado"):
            item43 = {u: v["rpnp_a_liquidar"] for o in (g.get("por_omds") or {}).values() for u, v in o["por_ug"].items()}
            aliq = defaultdict(float)
            for x in rp["por_ug"]:
                aliq[x["ug"]] += x["a_liquidar"]
            for u in sorted(set(item43) | set(aliq)):
                if not igual(item43.get(u, 0.0), aliq.get(u, 0.0)):
                    falhas.append("RP UG %s a liquidar: régua %.2f, por NE %.2f" % (u, item43.get(u, 0.0), aliq.get(u, 0.0)))
        if rp.get("por_ne") is not None:
            dp = cfg.dados_pessoais()
            if not dp["favorecido"]:
                falhas.append("RP: detalhe por NE publicado sem permissão do config")
            soma_ne = defaultdict(float)
            for x in rp["por_ne"]:
                soma_ne[x["ug"]] += x["a_liquidar"]
            al_ug = defaultdict(float)
            for x in rp["por_ug"]:
                al_ug[x["ug"]] += x["a_liquidar"]
            for u in sorted(set(soma_ne) | set(al_ug)):
                if abs(soma_ne.get(u, 0.0) - al_ug.get(u, 0.0)) > 0.01 + 0.005 * len(rp["por_ne"]):
                    falhas.append("RP UG %s: detalhe por NE %.2f, por ano %.2f" % (u, soma_ne.get(u, 0.0), al_ug.get(u, 0.0)))
            if any(cfg._RE_CPF.search(str(x.get("favorecido") or "")) for x in rp["por_ne"]):
                falhas.append("RP: CPF inteiro no favorecido do detalhe por NE")
    lq = D.get("liquidacao") or {}
    if lq.get("por_ne") is not None:
        dp = cfg.dados_pessoais()
        if not dp["favorecido"]:
            falhas.append("Liquidação: detalhe por NE publicado sem permissão do config")
        soma_ne = defaultdict(float)
        for x in lq["por_ne"]:
            soma_ne[x["ug"]] += x["a_liquidar"]
        pub = {u: r["a_liquidar"] for o in (lq.get("por_omds") or {}).values() for u, r in (o.get("por_ug") or {}).items()}
        for u in sorted(set(soma_ne) | set(pub)):
            if abs(soma_ne.get(u, 0.0) - pub.get(u, 0.0)) > 0.01 + 0.005 * len(lq["por_ne"]):
                falhas.append("Liquidação UG %s: detalhe por NE %.2f, por UG %.2f" % (u, soma_ne.get(u, 0.0), pub.get(u, 0.0)))
        cpf = cfg._RE_CPF
        if any(cpf.search(str(x.get(k) or "")) for x in lq["por_ne"] for k in ("favorecido", "documento")):
            falhas.append("Liquidação: CPF inteiro no detalhe por NE")
    ct = D.get("contratos")
    if ct and not ct.get("ausente"):
        for o in ct["por_omds"]:
            if o.get("indisponivel"):
                continue
            cs, ac = o["contratos"], o.get("a_conferir") or []
            if any((c["dias_para_vencer"] is None) != bool(c.get("prazo_texto")) or (c["dias_para_vencer"] or 0) < 0 for c in cs):
                falhas.append("Contratos %s: prazo vencido ou sem data na lista de vigentes" % o["omds"])
            # sem data de fim ou com valor diferente do cadastro, só com a conferência escrita no cartão (24/12/2026)
            if any((c.get("prazo_texto") or "valor_cadastro" in c) and not c.get("conferido") for c in cs + ac):
                falhas.append("Contratos %s: valor ou prazo trocado sem a conferência no cartão" % o["omds"])
            if ct.get("contado_em"):  # dias contados do dia da montagem, não do dia da coleta
                dia = dt.date.fromisoformat(D["meta"]["hoje"])
                if any((dt.date.fromisoformat(c["vigencia_fim"]) - dia).days != c["dias_para_vencer"] for c in cs
                       if not c.get("prazo_texto")):
                    falhas.append("Contratos %s: dias para vencer não conferem com a data da montagem" % o["omds"])
            # o id do cadastro identifica o contrato; sem ele, número e fornecedor: o número pode repetir entre instrumentos
            ids = [str(c.get("id_api") or (c["numero"], c.get("documento"))) for c in cs + ac + (o.get("fora") or [])]
            if len(ids) != len(set(ids)) or any(not c.get("motivo") for c in ac):
                falhas.append("Contratos %s: a conferir repetido entre os vigentes ou sem motivo" % o["omds"])
            dias = [c["dias_para_vencer"] for c in cs if c["dias_para_vencer"] is not None]
            for nome, esp, pub in (("quantidade", len(cs), o["quantidade"]),
                                   ("teto", round(sum(c["valor_global_teto"] for c in cs if not c.get("valor_conferir")), 2),
                                    o["teto_total"]),
                                   ("vencem_90", sum(d <= 90 for d in dias), o["vencem_90"]),
                                   ("vencem_180", sum(d <= 180 for d in dias), o["vencem_180"]),
                                   ("vencem_365", sum(d <= 365 for d in dias), o["vencem_365"])):
                if not igual(esp, pub):
                    falhas.append("Contratos %s %s: recalculado %s, publicado %s" % (o["omds"], nome, esp, pub))
            dp = cfg.dados_pessoais()
            vetadas = ("cnpj_cpf_idgener", "empenhado", "empenhado_ano") + (() if dp["favorecido"] else ("fornecedor", "cnpj", "documento"))
            if any(k in c for c in cs + ac for k in vetadas):
                falhas.append("Contratos %s: campo vetado pelo config na saída (fornecedor/CNPJ/empenhado)" % o["omds"])
            if dp["favorecido"]:
                doc = cfg._RE_CPF
                campos = ("objeto", "documento", "fornecedor")
            else:
                doc = re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
                campos = ("objeto",)
            if doc and any(doc.search(str(c.get(k) or "")) for c in cs + ac for k in campos):
                falhas.append("Contratos %s: CPF/CNPJ indevido no texto" % o["omds"])
            # gestor e fiscais (01/12/2026): só nome, nunca dígito ou asterisco de CPF mascarado
            nomes = [n for c in cs + ac for r in c.get("responsaveis") or [] for n in [r.get("nome")] + list(r.get("subst") or []) if n]
            if any(any(ch.isdigit() or ch == "*" for ch in n) for n in nomes):
                falhas.append("Contratos %s: nome de gestor ou fiscal com dígito ou CPF" % o["omds"])
    return falhas


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dados", required=True)
    ap.add_argument("--extrato", required=True)
    o = ap.parse_args(argv)
    D = json.load(open(o.dados, encoding="utf-8"))
    ext = json.load(open(o.extrato, encoding="utf-8"))
    falhas = []

    def chk(nome, esperado, obtido, numerico=True):
        ok = igual(esperado, obtido) if numerico else esperado == obtido
        if not ok:
            falhas.append("%s: recalculado %s, publicado %s" % (nome, esperado, obtido))

    # ---- B1 a partir do extrato
    liquido = ext.get("versao") == 2 and ext.get("base") == "liquido_6229201"
    if liquido:
        base_esperada = "liquido"
    elif D["meta"].get("fonte_b1") == "portal":
        base_esperada = "portal"
    else:
        base_esperada = "emissao"
    chk("B1 base", base_esperada, D["b1"].get("base", "emissao"), numerico=False)
    por = defaultdict(lambda: {"160": 0.0, "167": 0.0, "n160": 0, "n167": 0, "meses": [0.0] * 12})
    docs, n_contadas, emitido, anuladas = set(), 0, 0.0, 0
    for x in ext["ne"]:
        if x["documento"] in docs:
            falhas.append("NE repetida no extrato: " + x["documento"])
        docs.add(x["documento"])
        omds = UGS[x["ug"]]
        if liquido:
            emitido += float(x["valor_emitido"])
            if float(x["valor"]) == 0.0:
                anuladas += 1
                continue
        n_contadas += 1
        lado = "160" if x["ug"].startswith("160") else "167"
        por[omds][lado] += float(x["valor"])
        por[omds]["n" + lado] += 1
        d = _data(x.get("data"))
        if d and d.year == cfg.exercicio():
            por[omds]["meses"][d.month - 1] += float(x["valor"])
    total = round(sum(v["160"] + v["167"] for v in por.values()), 2)
    chk("B1 total", total, D["b1"]["total"])
    chk("B1 ne", n_contadas, D["b1"]["ne"])
    if liquido:
        chk("B1 liquido = item 23 declarado", round(float(ext["total_item23"]), 2), total)
        chk("B1 emissao bruta", round(emitido, 2), D["b1"]["apoio"]["emissao_bruta"])
        chk("B1 NE anuladas", anuladas, D["b1"]["apoio"]["ne_anuladas"])
        chk("B1 NE emitidas", len(docs), D["b1"]["apoio"]["ne_emitidas"])
    chk("B1 data_dado", ext["data_execucao"], D["b1"]["data_dado"], numerico=False)
    for linha in D["b1"]["omds"]:
        v = por[linha["omds"]]
        chk("B1 %s UG160" % linha["omds"], round(v["160"], 2), linha["valor160"])
        chk("B1 %s UG167" % linha["omds"], round(v["167"], 2), linha["valor167"])
        chk("B1 %s total" % linha["omds"], round(v["160"] + v["167"], 2), linha["total"])
        chk("B1 %s ne" % linha["omds"], v["n160"] + v["n167"], linha["ne"])
        chk("B1 %s soma dos meses" % linha["omds"], round(sum(v["meses"]), 2), round(sum(linha["por_mes"]), 2))
        # mês a mês (14/12/2026): a soma não pega valor trocado ou deslocado de um mês para outro; conferido com os 20
        # dias de histórico versionado (dados/painel x dados/execucao), sem divergência acima de R$ 0,01
        if len(linha["por_mes"]) != 12:
            falhas.append("B1 %s por_mes com %d posições, esperado 12" % (linha["omds"], len(linha["por_mes"])))
        else:
            for m in range(12):
                chk("B1 %s mês %02d" % (linha["omds"], m + 1), round(v["meses"][m], 2), linha["por_mes"][m])
    falhas += conferir_v24(D)  # blocos do encerramento: só age sobre os que o dados.json tiver
    if falhas:
        print("RECALCULO: %d divergencia(s)" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("RECALCULO: confere ao centavo (B1 R$ %.2f, %d NE)" % (total, n_contadas))
    return 0

if __name__ == "__main__":
    sys.exit(main())
