"""Conferência dos restos a pagar. Nenhuma chamada externa ou modificação de valores do TG."""

import hashlib
import re
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal

import gof_config as cfg

CHAVES = {
    "26": "liquidado_a_pagar",
    "43": "rpnp_a_liquidar",
    "45": "rpnp_liquidado_a_pagar",
    "47": "rpnp_total_informado",
    "48": "rpnp_bloqueado",
}


def centavos(n):
    if n is None:
        return None
    v = Decimal(str(n)) * 100
    if not v.is_finite() or v != v.to_integral_value():
        raise ValueError("valor fora da precisão de centavos")
    return int(v)


def real(c):
    return None if c is None else c / 100


def ler_campo(row, cab, k):
    from gof_rp_por_ano import num

    if not row:
        return None, "sem linha"
    if k not in cab:
        return None, "coluna ausente"
    i = cab.index(k)
    if i >= len(row):
        return None, "linha truncada"
    s = row[i].strip().strip('"').strip()
    if not s:
        return None, "branco"
    try:
        valor = centavos(num(s))
    except (ValueError, OverflowError):
        return None, "ilegível"
    return valor, "zero" if valor == 0 else "informado"


def situacao(v):
    if any(v[k] is None for k in ("43", "45", "47", "48")):
        return "não verificável"
    return "confere" if v["43"] + v["45"] + v["48"] == v["47"] else "divergente"


def unidades(g):
    return {u: x for om in g["por_omds"].values() for u, x in om["por_ug"].items()}


def reter(g, anterior, u):
    if not anterior or not anterior.get("controle_rp"):
        return None
    meta = anterior["controle_rp"]
    ant = unidades(anterior).get(u, {})
    r = ant.get("rp") or {}
    if set(unidades(anterior)) != set(cfg.ug_para_chave_intercalado()):
        return None
    prev = r.get("anterior") or {}
    if r.get("conferencia") == "confere" and meta.get("corte") == anterior.get("data_dado"):
        prev = {**meta, "ug": u, "valores": {k: ant.get(key) for k, key in CHAVES.items()}}
    try:
        vs = {k: centavos(prev["valores"][k]) for k in CHAVES}
        if (
            prev["ug"] == u
            and prev["fonte"]
            and date.fromisoformat(prev["corte"]) <= date.fromisoformat(g["data_dado"])
            and re.fullmatch(r"[0-9a-f]{64}", prev["revisao"])
            and None not in vs.values()
            and min(vs.values()) >= 0
            and situacao(vs) == "confere"
        ):
            return prev
    except (TypeError, ValueError, KeyError):
        return None
    return None


def anexar(g, bruto, anterior=None, fonte="TG • régua por UG"):
    """Lê o CSV original antes de aceitar os zeros da normalização das demais métricas."""
    import gof_regua_tg

    linhas = gof_regua_tg.linhas(bruto)
    i = next(j for j, linha_csv in enumerate(linhas) if any(k in linha_csv for k in ("15", "19", "23")))
    cab = linhas[i]
    if i + 2 >= len(linhas) or any(
        j >= len(linhas[i + 2]) or "Saldo - R$" not in linhas[i + 2][j] for j, k in enumerate(cab) if k in CHAVES
    ):
        raise ValueError("métrica da régua incompatível")
    if any(cab.count(k) > 1 for k in CHAVES):
        raise ValueError("régua com coluna repetida")
    esperado = set(cfg.ug_para_chave_intercalado())
    registros = {}
    for linha in linhas[i + 1 :]:
        u = next((t for t in linha[:3] if t.isdigit() and len(t) == 6), None)
        if not u or "Total" in linha[:3]:
            continue
        if u not in esperado or u in registros:
            raise ValueError("UG repetida ou alheia na régua")
        registros[u] = linha
    us = unidades(g)
    if set(us) != esperado or set(registros) != esperado:
        raise ValueError("régua sem a lista exata das UG")
    g["controle_rp"] = {"corte": g["data_dado"], "fonte": fonte, "revisao": hashlib.sha256(bruto).hexdigest()}
    for u, x in us.items():
        v, est = {}, {}
        for k, ch in CHAVES.items():
            v[k], est[k] = ler_campo(registros[u], cab, k)
            if k != "47" and (v[k] or 0) != centavos(x.get(ch) or 0):
                raise ValueError("régua incompatível com a conferência de " + k + " na UG " + u)
            x[ch] = real(v[k])
        if any(val is not None and val < 0 for val in v.values()):
            raise ValueError("saldo negativo na régua • " + u)
        if v["26"] is None:
            raise ValueError("parcela do exercício ausente • manter régua anterior")
        if "25" in cab and "28" in cab:
            pago, liquidado = (ler_campo(registros[u], cab, k)[0] for k in ("28", "25"))
            if pago is not None and liquidado is not None and liquidado - pago != v["26"]:
                raise ValueError("item 26 divergente de 25 menos 28 na UG " + u)
        estado = situacao(v)
        if estado == "divergente":
            raise ValueError("47 divergente • preservar régua anterior")
        x["rp"] = {
            "estados": est,
            "conferencia": estado,
            "anterior": reter(g, anterior, u) if estado != "confere" else None,
        }
    for bloco in [*g["por_omds"].values(), g["total"]]:
        for ch in CHAVES.values():
            vals = [centavos(x[ch]) for x in bloco.get("por_ug", us).values()]
            bloco[ch] = None if None in vals else real(sum(vals))


def analisar_r6(b, linhas, regua):
    """Comprovar ano, subtotal 6312 e conta 6313 antes de usar o detalhe agregado."""
    import gof_rp_por_ano as rp

    linha_csv = rp.linhas(b)
    i = next(j for j, r in enumerate(linha_csv) if sum(bool(rp.RE_CONTA.fullmatch(k)) for k in r) >= 2)
    cab = linha_csv[i]
    cols = {c: j for j, c in enumerate(cab) if rp.RE_CONTA.fullmatch(c)}
    if any(cab.count(c) != 1 for c in cols) or not {"631100000", "631200000", "631300000"} <= cols.keys():
        raise ValueError("conta de RPNP ausente ou repetida")
    if i + 2 >= len(linha_csv) or any(
        j >= len(linha_csv[i + 2]) or "Movim. Líquido" not in linha_csv[i + 2][j] for j in cols.values()
    ):
        raise ValueError("métrica do R6 incompatível")
    sub = Counter()
    sub3 = set()
    ano5 = set()
    ano1, ano9, ne9 = set(), set(), set()
    cobertura = defaultdict(set)
    anos = set()
    conta5 = set()
    subtotal5 = set()
    ne5 = set()
    ne3 = set()
    ne1 = set()
    movimentos = defaultdict(list)
    jf = cab.index("NE CCor - Favorecido") if cab.count("NE CCor - Favorecido") == 1 else None
    cancela = {}
    dia = next((j for j, v in enumerate(linha_csv[i + 2]) if v.strip() == "NE - Dia Emissão"), None)
    for r in linha_csv[i + 1 :]:
        chaves = r[: min(cols.values())]
        ne = next((c for c in chaves if rp.RE_NE.match(c)), None)
        u = next((t for t in chaves[:3] if t in unidades(regua)), None)
        if not u:
            continue
        cent = {k: centavos(rp.num(r[j])) for k, j in cols.items() if j < len(r) and r[j].strip()}
        total = any(t.lower() == "total" for t in chaves)
        if ne and not total:
            favorecido = r[jf].strip() if jf is not None and jf < len(r) else ""
            movimentos[u, ne].append((r[dia] if dia is not None and dia < len(r) else "", cent, favorecido, len(r)))
        for conta, montante in cent.items():
            if montante >= 0:
                continue
            # Exceção apenas para Movim. Líquido do R6. Não se aplica a saldos do TG.
            if (
                conta == "631100000"
                and ne
                and ne[:6] == u
                and not total
                and dia is not None
                and dia < len(r)
                and re.fullmatch(r"[0-9]{2}/[0-9]{2}/" + ne[11:15], r[dia])
                and cent.get("631980000") == -montante
                and all(not n for k, n in cent.items() if k not in {"631100000", "631980000"})
            ):
                date(int(ne[11:15]), int(r[dia][3:5]), int(r[dia][:2]))
                cancela[u, ne] = -montante
            else:
                raise ValueError(
                    ("6312 / item 43" if conta.startswith("6312") else conta)
                    + " • negativo sem contrapartida verificável na UG "
                    + u
                )
        val, estado = ler_campo(r, cab, "631200000")
        tem5 = any(k.startswith("6315") and j < len(r) and r[j].strip() for k, j in cols.items())
        if any(t.lower() == "total" for t in chaves):
            if not ne and ler_campo(r, cab, "631300000")[0] is not None:
                sub3.add(u)
            if not ne and tem5:
                subtotal5.add(u)
            if not ne and val is not None:
                sub[u] += 1
            continue
        if not ne:
            continue
        if int(ne[11:15]) >= int(regua["data_dado"][:4]):
            raise ValueError("ano de emissão incompatível com restos a pagar")
        if ne[6:11] != "00001":
            raise ValueError("gestão da NE não mapeada")
        if tem5:
            conta5.add(u)
            ne5.add(ne)
            ano5.add((u, ne[11:15]))
        if ler_campo(r, cab, "631300000")[0] is not None:
            ne3.add(ne)
        if ler_campo(r, cab, "631100000")[0] is not None:
            ne1.add(ne)
            ano1.add((u, ne[11:15]))
        if any(k.startswith("6319") and j < len(r) and r[j].strip() for k, j in cols.items()):
            ano9.add((u, ne[11:15]))
            ne9.add(ne)
        if val or estado not in ("zero", "branco"):
            raise ValueError("6312 / item 43 material ou indisponível antes da soma • manter posição identificada")
        if any(rp.num(r[j]) for k, j in cols.items() if k.startswith(("5316", "6316")) and j < len(r)):
            raise ValueError("transferência 5316/6316 a classificar")
        if estado == "zero":
            anos.add((u, ne[11:15]))
        cobertura[ne].add(estado)
    for chave, valor in cancela.items():
        partes = movimentos[chave]
        favorecidos = {f for _, _, f, _ in partes}
        if len(favorecidos) != 1 or "" in favorecidos or any(largura != len(cab) for *_, largura in partes):
            raise ValueError("6311 • titularidade ou largura sem confirmação na UG " + chave[0])
        base = [x for d, x, _, _ in partes if d == "NAO SE APLICA"]
        if len(partes) != 2 or len(base) != 1:
            raise ValueError("6311 • cancelamento sem par único na UG " + chave[0])
        m = base[0]
        if (
            m.get("631100000") != valor
            or m.get("631980000", 0) != 0
            or any(
                n for k, n in m.items() if k not in {"531110100", "531210000", "631100000", "631300000", "631400000"}
            )
            or sum(n for k, n in m.items() if k.startswith("531"))
            != sum(n for k, n in m.items() if k.startswith("631"))
        ):
            raise ValueError("6311 • cancelamento sem fechamento na própria nota da UG " + chave[0])
    grupos = defaultdict(Counter)
    por_ano = defaultdict(Counter)
    itens = []
    for nota in linhas:
        u = nota["ug"]
        ano = str(nota["ano"])
        ne = nota["ne"]
        if sub[u] != 1 or (u, ano) not in anos or not cobertura[ne]:
            raise ValueError("6312 sem subtotal ou sem dado no ano • UG " + u)
        c = nota["contas"]
        if any(v < -0.005 for k, v in c.items() if k.startswith(("6311", "6312", "6313", "6315", "6318"))):
            raise ValueError("saldo negativo na NE")
        # 6318: saldo excetuado do cancelamento automático; a régua o mantém no item 43 (medido na posição de 28/12/2026).
        col = {"43": ("6311", "6312", "6318"), "45": ("6313",), "48": ("6315",)}
        for k, prefixos in col.items():
            v = sum(centavos(round(valor, 2)) for conta, valor in c.items() if conta.startswith(prefixos))
            grupos[u][k] += v
            por_ano[(u, ano)][k] += v
        estado = "misto" if len(cobertura[ne]) > 1 else next(iter(cobertura[ne]))
        if any(abs(v) > 0.005 for k, v in c.items() if k.startswith(("6311", "6312", "6313", "6315", "6318"))):
            itens.append(
                {
                    "ne": ne,
                    "estado_6312": estado,
                    "sem_6319": ne not in ne9,
                    "a_liquidar": round(c["631100000"], 2) if ne in ne1 else None,
                    "excetuado": round(sum(v for k, v in c.items() if k.startswith("6318")), 2),
                    "liquidado_a_pagar": round(c["631300000"], 2) if ne in ne3 else None,
                    "bloqueado": round(sum(v for k, v in c.items() if k.startswith("6315")), 2) if ne in ne5 else None,
                }
            )
    for u, x in unidades(regua).items():
        if u in grupos:
            if x[CHAVES["45"]] is not None and (u not in sub3 or not any(ne.startswith(u) for ne in ne3)):
                raise ValueError("45 sem evidência de 6313")
            if x[CHAVES["48"]] is not None and (u not in conta5 or u not in subtotal5):
                raise ValueError("48 sem evidência de 6315")
            total = centavos(x[CHAVES["47"]])
            if total is not None and sum(grupos[u].values()) != total:
                raise ValueError("47 divergente de R6 na UG " + u)
        elif x[CHAVES["47"]]:
            raise ValueError("47 sem par em R6 na UG " + u)
        for k in ("43", "45", "48"):
            v = centavos(x[CHAVES[k]])
            if (u in grupos and v is not None and grupos[u][k] != v) or (u not in grupos and v):
                raise ValueError("R6 divergente do item " + k + " na UG " + u)
    return {
        "cancelamentos_movimento": [{"ne": ne, "centavos": v} for (_, ne), v in sorted(cancela.items())],
        "observado_48": sorted(conta5 & subtotal5),
        "cobertura_6312": dict(Counter("misto" if len(v) > 1 else next(iter(v)) for v in cobertura.values())),
        "lacunas_6312": {
            ne: ("misto" if len(v) > 1 else "branco") for ne, v in sorted(cobertura.items()) if "branco" in v
        },
        "revisao_regua": regua["controle_rp"]["revisao"],
        "revisao": hashlib.sha256(b).hexdigest(),
        "por_ano": [
            {
                "ug": u,
                "ano": int(a),
                "tem_6315": (u, a) in ano5,
                "tem_6311": (u, a) in ano1,
                "tem_6319": (u, a) in ano9,
                "itens": {k: real(v) for k, v in x.items()},
            }
            for (u, a), x in sorted(por_ano.items())
        ],
        "detalhe": sorted(itens, key=lambda x: x["ne"]) if cfg.dados_pessoais()["favorecido"] else [],
    }


def preparar(g, rp, bloco_ligado=True):
    """Explicitar a cobertura no JSON público e distinguir um corte anterior de um par contemporâneo.
    Com o bloco rp_por_ano desligado no config não há R6 a exigir: a página sai só com a régua, sem par."""
    us = unidades(g)
    controle = g.get("controle_rp") or {}
    ativo = bool(controle.get("revisao") and controle.get("corte") == g["data_dado"])
    mesmo = bool(
        ativo
        and rp
        and rp.get("data_dado") == g["data_dado"]
        and (rp.get("controle") or {}).get("revisao_regua") == controle["revisao"]
    )
    if ativo and bloco_ligado and (not mesmo or not re.fullmatch(r"[0-9a-f]{64}", str(rp["controle"].get("revisao")))):
        raise ValueError("R1 e R6 sem par de corte e revisão • preservar publicação anterior")
    if mesmo:
        observados = {(v["ug"], v["ano"]) for v in rp["controle"]["por_ano"] if v.get("tem_6315")}
        for t in rp.get("por_ug", []):
            t["sem_6315"] = (t["ug"], t["ano"]) not in observados
            for conta in ("6311", "6319"):
                t["sem_" + conta] = not any(
                    v.get("tem_" + conta) and v["ug"] == t["ug"] and v["ano"] == t["ano"]
                    for v in rp["controle"]["por_ano"]
                )
        for t in rp.get("por_omds", []):
            linhas = [
                v
                for v in rp["por_ug"]
                if v["omds"] == t["omds"] and (v["ano"] == t["ano"] or t["ano"] == "total") and not v.get("sem_linha")
            ]
            for conta in ("6311", "6315", "6319"):
                t["sem_" + conta] = any(v["sem_" + conta] for v in linhas) or not linhas
    anos = {x["ug"] for x in (rp or {}).get("por_ug", []) if not x.get("sem_linha")}
    for u, x in us.items():
        if not ativo or not x.get("rp"):
            x["rp"] = {
                "estados": dict.fromkeys(CHAVES, "legado sem confirmação"),
                "conferencia": "não verificável",
                "anterior": None,
            }
        x["rp"]["par_r6"] = bool(mesmo and u in anos and x.get("rpnp_a_liquidar") is not None)
        x["rp"]["bloqueio_r6"] = None
        if mesmo and (
            u in rp["controle"]["observado_48"]
            or any(z["ug"] == u and z["itens"]["48"] > 0 for z in rp["controle"]["por_ano"])
        ):
            x["rp"]["bloqueio_r6"] = real(
                sum(centavos(z["itens"]["48"]) for z in rp["controle"]["por_ano"] if z["ug"] == u)
            )

    def confirmado(x, k):
        return x["rp"]["estados"].get(k) in ("zero", "informado") and x.get(CHAVES[k]) is not None

    g["cobertura_rp"] = {}
    for k, ch in CHAVES.items():
        vals = [centavos(x[ch]) for x in us.values() if confirmado(x, k)]
        g["cobertura_rp"][k] = {"informadas": len(vals), "subtotal": real(sum(vals)) if vals else None}
    g["cobertura_rp"]["esperadas"] = len(cfg.ug_para_chave_intercalado())
    g["cobertura_rp"]["sem_bloqueio"] = set(us) == set(cfg.ug_para_chave_intercalado()) and all(
        confirmado(x, "48") and x["rpnp_bloqueado"] == 0 and x["rp"]["bloqueio_r6"] == 0 and x["rp"]["par_r6"]
        for x in us.values()
    )
    if rp and not rp.get("ausente"):
        detalhado = {x["ne"]: x for x in (rp.get("controle") or {}).get("detalhe", [])}
        for x in rp.get("por_ne") or []:
            ref = detalhado.get(x["ne"], {})
            x["sem_6315"] = ref.get("bloqueado") is None
            x["sem_6319"] = ref.get("sem_6319", True)
            x["estado_6312"] = {"branco": "Não informado", "misto": "Zero e branco", "zero": "R$ 0,00"}.get(
                ref.get("estado_6312"), "Não verificável"
            )
        rp["conferencia"] = (
            "Conferência por UG disponível na régua." if mesmo else "Sem par de corte e revisão com a régua."
        )
