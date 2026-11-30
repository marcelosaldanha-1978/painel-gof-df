# -*- coding: utf-8 -*-
"""
gof_vigencia.py (v1.0, 30nov2026) — lei, limite de vigência e termo vigente de cada contrato (bloco `contratos`).

Pedido do usuário (30/11/2026): em cada contrato, qual lei o rege, até quando a vigência pode ir e em que termo o
contrato está, para saber quando é preciso iniciar contratação nova ou se cabe a prorrogação excepcional.

Textos legais conferidos no Planalto em 30/11/2026:
  - Lei 8.666/93, art. 57: caput (crédito do exercício), I (projetos do PPA), II (contínuos, 60 meses), IV (informática,
    48 meses), V (art. 24, IX, XIX, XXVIII e XXXI: 120 meses), §1º (prorrogação de prazos de escopo), §3º (vedado prazo
    indeterminado), §4º (excepcional: + 12 meses só no inciso II);
  - Lei 14.133/21: arts. 106 (contínuos, até 5 anos), 107 (prorrogação até 10 anos), 108 (art. 75, IV, f e g, V, VI,
    XII e XVI: até 10 anos), 109 (monopólio: prazo indeterminado), 111 (escopo: prorrogação automática), 190 (contrato
    assinado antes da Lei segue a lei revogada) e 191 (opção até 30/12/2023, LC 198/2023).

Decisão do usuário (30/11/2026, opção B): só fatos, sem teto. O Contratos.gov.br não informa se o objeto é contínuo
ou de escopo, e é isso que define o limite; o enquadramento fica com o OD. Mostra-se a lei (e como se sabe), o termo
vigente (último aditivo ou apostila que estendeu o fim) e há quantos meses o contrato corre.
"""
import calendar
import datetime as dt

FIM_8666 = "2023-12-30"   # Lei 14.133, art. 193, II (LC 198/2023): Leis 8.666 e 10.520 revogadas em 30/12/2023
INICIO_14133 = "2021-04-01"
MES = 365.25 / 12
TIPOS_TERMO = ("Termo Aditivo", "Termo de Apostilamento")


def mais_meses(d, m):
    """Data `m` meses depois de `d`, menos um dia (60 meses de 05/01/2022 -> 04/01/2027)."""
    y, mo = divmod(d.month - 1 + m, 12)
    y += d.year
    mo += 1
    return dt.date(y, mo, min(d.day, calendar.monthrange(y, mo)[1])) - dt.timedelta(days=1)


def br(d):
    return d.strftime("%d/%m/%Y") if d else ""


def lei(c):
    """-> (codigo, rotulo, como_se_sabe, alerta). `codigo` é "8666", "14133" ou None."""
    a = str(c.get("amparo_legal") or "").upper()
    ass = str(c.get("data_assinatura") or c.get("vigencia_inicio") or "")[:10]
    alerta = None
    if "14.133" in a:
        cod, como = "14133", "amparo legal"
    elif "8.666" in a:
        cod, como = "8666", "amparo legal"
    elif "10.520" in a or "10.024" in a:
        cod, como = "8666", "pregão da Lei 10.520 (contrato regido pela 8.666)"
    elif ass and ass < INICIO_14133:
        cod, como = "8666", "assinado antes da Lei 14.133 (art. 190)"
    else:
        return None, "lei não informada no Contratos.gov.br", "", "amparo legal não cadastrado: conferir"
    if cod == "8666" and ass > FIM_8666:
        alerta = "Amparo da lei revogada num contrato assinado em %s: conferir" % br(dt.date.fromisoformat(ass))
    return cod, ("Lei 8.666/93" if cod == "8666" else "Lei 14.133/21"), como, alerta


def termo_vigente(c, hist):
    """Último termo (aditivo ou apostila) que estendeu o fim da vigência; a marca «vigência» do cadastro não é usada
    porque erra nos dois sentidos. -> dict ou None (contrato original)."""
    hist = hist if isinstance(hist, list) else []
    orig = next((h for h in hist if h.get("tipo") == c.get("tipo") and h.get("numero") == c.get("numero")), None)
    corre = str((orig or {}).get("vigencia_fim") or c.get("vigencia_inicio") or "")[:10]
    ultimo = None
    termos = [h for h in hist if isinstance(h, dict) and h.get("tipo") in TIPOS_TERMO]
    for h in sorted(termos, key=lambda h: (str(h.get("data_assinatura") or ""), str(h.get("numero") or ""))):
        f = str(h.get("vigencia_fim") or "")[:10]
        if f and f > corre:
            corre, ultimo = f, h
    if not ultimo:
        return None
    rot = "TA" if ultimo["tipo"] == "Termo Aditivo" else "Apostila"
    try:
        data = br(dt.date.fromisoformat(str(ultimo.get("data_assinatura"))[:10]))
    except ValueError:
        data = ""
    return {"rotulo": "%s %s" % (rot, ultimo.get("numero") or "s/n"), "data": data}


def enquadrar(c, hist, hoje):
    """Contrato da API + histórico -> bloco `vigencia` do contrato: só fatos (decisão do usuário, opção B, 30/11/2026)."""
    cod, rot, como, alerta = lei(c)
    ini = dt.date.fromisoformat(str(c.get("vigencia_inicio"))[:10])
    fim = dt.date.fromisoformat(str(c.get("vigencia_fim"))[:10])
    meses = round((fim - ini).days / MES)  # 01/11/2012 a 01/11/2027 -> 180; 05/01/2022 a 04/01/2027 -> 60
    corre = int((hoje - ini).days // MES)
    t = termo_vigente(c, hist)
    v = {"lei": rot, "lei_como": como, "inicio": br(ini), "meses_total": meses, "meses_corridos": max(corre, 0),
         "termo": ("%s, de %s" % (t["rotulo"], t["data"]) if t["data"] else t["rotulo"]) if t else "contrato original"}
    if alerta:
        v["alerta"] = alerta
    return v
