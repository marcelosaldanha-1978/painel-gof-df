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


def conferir_lote_tg(dados, regua, b1):
    """A régua da montagem deve ser a mesma que o leitor de empenhos validou."""
    erros = []
    controle = regua.get("controle_rp")
    divulgado = dados.get("regua") or {}
    if not controle or divulgado.get("controle_rp") != controle:
        return ["RP: controle ausente ou diferente do extrato da régua"]
    corte = controle.get("corte") or ""
    if (
        corte != regua.get("data_dado")
        or corte != divulgado.get("data_dado")
        or corte != b1.get("data_execucao")
        or corte[:4] != str(cfg.exercicio())
        or corte > dados["meta"]["hoje"]
    ):
        erros.append("RP: corte do B1, da régua ou do exercício incompatível")
    revisoes = [
        x["sha256"]
        for x in b1.get("origem", [])
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}_regua_por_ug\.(csv|zip)", x.get("arquivo", ""))
    ]
    if revisoes != [controle.get("revisao_arquivo", controle.get("revisao"))]:
        erros.append("RP: régua sem correspondência com B1 validado")
    for om, bloco in regua["por_omds"].items():
        for u, x in bloco["por_ug"].items():
            atual = divulgado.get("por_omds", {}).get(om, {}).get("por_ug", {}).get(u, {})
            if any(
                atual.get(ch) != x.get(ch)
                for ch in (
                    "liquidado_a_pagar",
                    "rpnp_a_liquidar",
                    "rpnp_liquidado_a_pagar",
                    "rpnp_total_informado",
                    "rpnp_bloqueado",
                )
            ):
                erros.append("RP: parcela diferente da fonte na UG " + u)
            if any(
                atual.get("rp", {}).get(ch) != x.get("rp", {}).get(ch) for ch in ("estados", "conferencia", "anterior")
            ):
                erros.append("RP: cobertura diferente da fonte na UG " + u)
    return erros


def conferir_extrato_rp(dados, extrato):
    """Comparar origem e saída sem usar os totais produzidos pela página como referência."""
    rp = dados.get("rp_por_ano") or {}
    if not extrato.get("controle") and not rp.get("controle"):
        return []
    erros = []
    if not extrato.get("controle") or rp.get("controle") != extrato["controle"]:
        erros.append("RP: controle da página difere do arquivo de entrada")
    if rp.get("data_dado") != extrato.get("data_dado") or rp.get("fonte") != extrato.get("fonte"):
        erros.append("RP: origem ou corte divergente")
    for nome, campos in [("por_ne", ("ne",)), ("por_ug", ("ug", "ano")), ("por_omds", ("omds", "ano"))]:
        linhas = rp.get(nome) or []
        tabela = {tuple(x[k] for k in campos): x for x in linhas}
        if len(tabela) != len(linhas):
            erros.append("RP: duplicidade em " + nome)
        for base in extrato.get(nome) or []:
            atual = tabela.get(tuple(base[k] for k in campos))
            if not atual or any(k not in atual or atual[k] != v for k, v in base.items()):
                erros.append("RP: linha de origem ausente ou alterada em " + nome)
                break
    return erros


def conferir_rp(D, g, rp):
    """Recálculo em centavos das parcelas, grade e detalhes, independente dos agregadores."""
    from decimal import Decimal

    def cents(v):
        return None if v is None else Decimal(str(v)) * 100

    erros = []
    us = {u: x for om in g["por_omds"].values() for u, x in om["por_ug"].items()}
    if not str(g.get("controle_rp", {}).get("fonte") or "").strip():
        erros.append("RP: origem não identificada")
    if set(us) != set(UGS):
        return ["RP: lista de UG inválida"]
    anuais = {(v["ug"], v["ano"]): v for v in rp["por_ug"] if not v.get("sem_linha")}
    if len(anuais) != sum(not x.get("sem_linha") for x in rp["por_ug"]):
        erros.append("RP: ano repetido")
    info = rp.get("controle", {})
    for fonte in (info, g["controle_rp"]):
        if not re.fullmatch(r"[0-9a-f]{64}", str(fonte.get("revisao"))):
            erros.append("RP: revisão ausente ou ilegível")
    pares = {(v["ug"], v["ano"]): v["itens"] for v in info.get("por_ano", [])}
    if pares.keys() != anuais.keys() or len(pares) != len(info.get("por_ano", [])):
        erros.append("RP: anos sem correspondência")
    for key, x in anuais.items():
        if key in pares and (
            cents(x["a_liquidar"]) + cents(x["em_liquidacao"]) + cents(x["excetuado"]) != cents(pares[key]["43"])
            or cents(x["bloqueado"]) != cents(pares[key]["48"])
        ):
            erros.append("RP anual da UG " + key[0])
    if rp.get("anos") and {(v["ug"], v["ano"]) for v in rp["por_ug"]} != {(u, a) for u in us for a in rp["anos"]}:
        erros.append("RP: grade incompleta")
    esperadas = {(x["omds"], k) for x in rp["por_ug"] for k in (x["ano"], "total")}
    publicadas = [(x["omds"], x["ano"]) for x in rp.get("por_omds", [])]
    if set(publicadas) != esperadas or len(publicadas) != len(esperadas):
        erros.append("RP: grade das organizações incompleta ou duplicada")
    if cfg.dados_pessoais()["favorecido"] and rp.get("por_ne") is None:
        erros.append("RP: detalhe das NE ausente")
    fontes = info.get("detalhe", [])
    if rp.get("por_ne") is not None:
        exp = {x["ne"]: cents(x["a_liquidar"]) for x in fontes if x["a_liquidar"]}
        det = {x["ne"]: cents(x["a_liquidar"]) for x in rp["por_ne"]}
        if exp != det or len(det) != len(rp["por_ne"]) or len({x["ne"] for x in fontes}) != len(fontes):
            erros.append("RP: diferença por nota")
        bloqueios = {x["ne"]: cents(x["bloqueado"]) for x in fontes}
        for nota in rp["por_ne"]:
            total = bloqueios.get(nota["ne"])
            if nota.get("sem_6315") != (total is None) or cents(nota.get("bloqueado")) != (total or 0):
                erros.append("RP: bloqueio por nota ou cobertura 6315 incorretos")
        for (u, a), saldos in pares.items():
            for k, ch in [("43", "a_liquidar"), ("45", "liquidado_a_pagar"), ("48", "bloqueado")]:
                da_ug = [x for x in fontes if x["ne"][:6] == u and x["ne"][11:15] == str(a)]
                soma = sum(cents(x[ch] or 0) + (cents(x.get("excetuado") or 0) if k == "43" else 0) for x in da_ug)
                if soma != cents(saldos[k]):
                    erros.append("RP: detalhe anual de " + k + " em " + u)
            # a soma do 43 não pega troca entre parcelas: o excetuado do ano tem de sair das próprias notas
            exc = sum(cents(x.get("excetuado") or 0) for x in fontes if x["ne"][:6] == u and x["ne"][11:15] == str(a))
            if (u, a) in anuais and exc != cents(anuais[(u, a)]["excetuado"]):
                erros.append("RP: excetuado anual em " + u)
    observados = {(x["ug"], x["ano"]) for x in info.get("por_ano", []) if x.get("tem_6315")}
    if len(rp["por_ug"]) != len({(x["ug"], x["ano"]) for x in rp["por_ug"]}):
        erros.append("RP: ano da grade repetido")
    for x in rp["por_ug"]:
        if x.get("sem_6315") != ((x["ug"], x["ano"]) not in observados):
            erros.append("RP: cobertura de 6315")
    for linha in rp.get("por_omds", []):
        registros = [
            x
            for x in rp["por_ug"]
            if not x.get("sem_linha")
            and x["omds"] == linha["omds"]
            and (linha["ano"] == "total" or x["ano"] == linha["ano"])
        ]
        if bool(linha.get("sem_linha")) != (not registros):
            erros.append("RP: organização sem origem compatível")
        if any(
            linha.get("sem_" + k) != (not registros or any(z.get("sem_" + k) for z in registros))
            for k in ("6311", "6315", "6319")
        ):
            erros.append("RP: cobertura agregada divergente")
    if ("avisos" in D or D.get("meta", {}).get("hoje")) and not D.get("avisos", {}).get("por_omds"):
        erros.append("RP: avisos ausentes")
    mesmo = g["data_dado"] == rp["data_dado"]
    if not mesmo:
        erros.append("RP: cortes incompatíveis")
    if g["cobertura_rp"].get("sem_bloqueio") != all(
        x.get("rpnp_bloqueado") == 0 and x["rp"].get("par_r6") and x["rp"].get("bloqueio_r6") == 0 for x in us.values()
    ):
        erros.append("RP: bloqueio sem confirmação")
    if mesmo and (info.get("revisao_regua") != g["controle_rp"]["revisao"] or not info.get("revisao_regua")):
        erros.append("RP: revisão incompatível")
    if g["controle_rp"].get("corte") != g["data_dado"]:
        erros.append("RP: corte inválido")
    campos = {
        "43": "rpnp_a_liquidar",
        "45": "rpnp_liquidado_a_pagar",
        "47": "rpnp_total_informado",
        "48": "rpnp_bloqueado",
        "26": "liquidado_a_pagar",
    }
    for u, x in us.items():
        v = {k: cents(x[ch]) for k, ch in campos.items()}
        esperado = "não verificável" if any(v[k] is None for k in ("43", "45", "47", "48")) else "confere"
        if x["rp"].get("conferencia") != esperado:
            erros.append("RP: estado de conferência divergente " + u)
        if v["26"] is None or (None not in v.values() and v["47"] - v["48"] != v["43"] + v["45"]):
            erros.append("RP: composição " + u)
        if mesmo:
            somas = {k: sum(cents(f[k]) for (ug, _), f in pares.items() if ug == u) for k in ("43", "45", "48")}
            somas["47"] = sum(somas.values())
            for k, z in somas.items():
                if v[k] is not None and v[k] != z:
                    erros.append("RP: diferença em " + u + " no " + k)
        if x["rp"]["par_r6"] != (mesmo and any(ug == u for ug, _ in pares) and v["43"] is not None):
            erros.append("RP: par R6 incorreto " + u)
        for k, n in v.items():
            if (n is None) != (x["rp"]["estados"][k] not in ("informado", "zero")):
                erros.append("RP: cobertura " + u + " item " + k)
        msgs = [a for avisos in D.get("avisos", {}).get("por_omds", {}).values() for a in avisos if a["ug"] == u]
        anos_bloq = {ano: cents(f["48"]) for (ug, ano), f in pares.items() if ug == u and cents(f["48"]) > 0}
        valor_r6 = sum(anos_bloq.values()) if anos_bloq or u in info.get("observado_48", []) else None
        if cents(x["rp"].get("bloqueio_r6")) != valor_r6:
            erros.append("RP: 6315 da UG incompatível com o detalhe anual " + u)
        for item in ("26", "45"):
            if sum(a["titulo"] == "Liquidado a pagar • parcela " + item for a in msgs) > 1:
                erros.append("RP: parcela repetida " + u)
        if D.get("meta", {}).get("hoje"):
            ref = D["meta"]["hoje"]
            limite = cfg.calendario().get("datas_avisos", {}).get("prazo_final", str(cfg.exercicio()) + "-12-30")
            if ref <= limite and ((v["26"] or 0) > 0 or (v["45"] or 0) > 0):
                if None not in v.values() and x["rp"]["par_r6"]:
                    if sum(a["titulo"].startswith("Liquidado e não pago") for a in msgs) != 1:
                        erros.append("RP: aviso de saldo ausente " + u)
                else:
                    for item in ("26", "45"):
                        if (v[item] or 0) > 0 and not any(
                            a["titulo"] == "Liquidado a pagar • parcela " + item for a in msgs
                        ):
                            erros.append("RP: parcela ausente " + u)
            bloqueado = v["48"] if v["48"] is not None else valor_r6
            avisados = [cents(a.get("valor")) for a in msgs if a["titulo"] == "RPNP bloqueado"]
            if avisados != ([bloqueado] if bloqueado else []):
                erros.append("RP: aviso de bloqueio ausente, indevido ou divergente " + u)
            esperados = {ano: n for ano, n in anos_bloq.items() if ano <= int(g["data_dado"][:4]) - 2}
            alertas = [
                (int(m[1]), cents(a.get("valor")))
                for a in msgs
                if (m := re.fullmatch(r"RPNP de ([0-9]{4}) (?:ainda )?bloqueado", a["titulo"]))
            ]
            if len(alertas) != len(esperados) or dict(alertas) != esperados:
                erros.append("RP: bloqueio anual ausente ou divergente " + u)
        for a in msgs:
            if a["titulo"].startswith("Liquidado e não pago") and (
                None in v.values() or not x["rp"]["par_r6"] or cents(a["valor"]) != v["26"] + v["45"]
            ):
                erros.append("RP: aviso inconsistente " + u)
            if a["titulo"].startswith("Liquidado a pagar • parcela ") and cents(a["valor"]) != v[a["titulo"][-2:]]:
                erros.append("RP: parcela inconsistente " + u)
    for k, ch in campos.items():
        obs = [cents(x[ch]) for x in us.values() if x[ch] is not None]
        ref = g["cobertura_rp"][k]
        if ref["informadas"] != len(obs) or cents(ref["subtotal"]) != (sum(obs) if obs else None):
            erros.append("RP: cobertura " + k)
        if cents(g["total"][ch]) != (sum(obs) if len(obs) == len(us) else None):
            erros.append("RP: total " + k)
    return erros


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
                if round(soma[(x["omds"], x["ano"])][c], 2) != x[c]:
                    falhas.append(
                        "RP %s %s %s: recalculado %.2f, publicado %.2f"
                        % (x["omds"], x["ano"], c, soma[(x["omds"], x["ano"])][c], x[c])
                    )
            ind = (
                round(100 * (x["liquidado"] + x["cancelado"]) / x["inscrito"], 2)
                if abs(x["inscrito"]) > 0.005
                else None
            )
            if (ind is None) != (x["indice"] is None) or (ind is not None and abs(ind - x["indice"]) > 0.01):
                falhas.append("RP %s %s índice: recalculado %s, publicado %s" % (x["omds"], x["ano"], ind, x["indice"]))
        g = D.get("regua") or {}
        if (g.get("controle_rp") or rp.get("controle")) and not (g.get("controle_rp") and g.get("cobertura_rp") and rp.get("controle")):
            falhas.append("RP: controle ausente")
        elif g.get("controle_rp") and g.get("cobertura_rp") and rp.get("controle"):
            falhas.extend(conferir_rp(D, g, rp))
        elif g.get("data_dado") == rp.get("data_dado"):
            item43 = {u: v["rpnp_a_liquidar"] or 0.0 for o in (g.get("por_omds") or {}).values() for u, v in o["por_ug"].items()}
            aliq = defaultdict(float)
            for x in rp["por_ug"]:
                aliq[x["ug"]] += x["a_liquidar"] + x["excetuado"]
            for u in sorted(set(item43) | set(aliq)):
                if round(item43.get(u, 0.0), 2) != round(aliq.get(u, 0.0), 2):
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
                if abs(soma_ne.get(u, 0.0) - al_ug.get(u, 0.0)) > 0.005:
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
    ap.add_argument("--extrato-rp")
    ap.add_argument("--regua-tg")
    ap.add_argument("--b1-tg")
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
    if o.regua_tg and o.b1_tg:
        with open(o.regua_tg,encoding="utf8") as arquivo,open(o.b1_tg,encoding="utf8") as arq_b1:
            falhas.extend(conferir_lote_tg(D,json.load(arquivo),json.load(arq_b1)))
    if o.extrato_rp:
        with open(o.extrato_rp, encoding="utf-8") as origem:
            falhas.extend(conferir_extrato_rp(D, json.load(origem)))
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
