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
  - Art. 191 (texto lido no Planalto em 08/12/2026): o caput deixava «licitar ou contratar diretamente» pela lei antiga
    até o decurso do prazo; o parágrafo único só garante a lei antiga «durante toda a vigência» do contrato quando a
    Administração optou por «licitar». Por isso o contrato da 8.666 assinado depois de 30/12/2023 sai sem alerta só quando
    a data da licitação de origem foi conferida e é anterior ao corte (`regime_conferido` na tabela, decisão do usuário,
    opção A de 08/12/2026); contratação direta com contrato posterior ao corte continua com «conferir o art. 191, caput».

Normas complementares (texto lido no portal Compras.gov.br em 30/11/2026): IN SEGES/MPDG 5/2017, art. 15 (conceito de
serviço contínuo) e Anexo IX, itens 1.1 (prazo indeterminado: energia, água e esgoto, Correios e Imprensa Nacional),
2 (escopo), 3 (60 meses) e 6 (excepcional de até 12 meses); IN SEGES/ME 98/2022, art. 1º (aplica a IN 5/2017, no que
couber, às contratações da Lei 14.133).

Decisões do usuário (30/11/2026): primeiro só fatos (opção B); depois, alerta dos 60 meses (8.666) e dos 10 anos
(14.133) no próprio cartão, verificado contrato a contrato. O cadastro público não informa se o objeto é contínuo ou
de escopo (categoria e «prorrogável» erram nos dois sentidos): a natureza vem de `config/contratos_natureza.json`,
montada pela leitura do objeto e dos aditivos; contrato fora da tabela tem a natureza presumida pelo objeto e pelo amparo, com a marca «(presumida)».
"""
import calendar
import datetime as dt
import json
import re
from pathlib import Path

TABELA = Path(__file__).resolve().parents[1] / "config" / "contratos_natureza.json"

FIM_8666 = "2023-12-30"   # Lei 14.133, art. 193, II (LC 198/2023): Leis 8.666 e 10.520 revogadas em 30/12/2023
INICIO_14133 = "2021-04-01"
MES = 365.25 / 12
UM_DIA = dt.timedelta(days=1)  # contrato que termina no mesmo dia do início (27/12/2023 a 27/12/2028) conta 60 meses
TIPOS_TERMO = ("Termo Aditivo", "Termo de Apostilamento")


def mais_meses(d, m):
    """Data `m` meses depois de `d`, menos um dia (60 meses de 05/01/2022 -> 04/01/2027)."""
    y, mo = divmod(d.month - 1 + m, 12)
    y += d.year
    mo += 1
    return dt.date(y, mo, min(d.day, calendar.monthrange(y, mo)[1])) - dt.timedelta(days=1)


def br(d):
    return d.strftime("%d/%m/%Y") if d else ""


def tabela(caminho=None):
    """Natureza de cada contrato por UG 160 e número; arquivo ausente -> tudo «a classificar»."""
    p = Path(caminho) if caminho else TABELA
    if not p.exists():
        return {"por_ug": {}, "conferir": {}}
    return json.loads(p.read_text(encoding="utf-8"))


def artigo(a):
    """'LEI 8.666 / 1993 - Artigo: 25 - Inciso: II' -> 'amparo: art. 25, II' (o cadastro às vezes só traz a lei)."""
    m = re.search(r"ARTIGO:\s*(\w+)", a)
    if not m:
        return "amparo cadastrado sem artigo"
    partes = ["art. %s" % m.group(1)]
    for rot in ("INCISO", "ALINEA"):
        x = re.search(rot + r":\s*(\w+)", a)
        if x and x.group(1) != "CAPUT":
            partes.append(x.group(1).lower() if rot == "ALINEA" else x.group(1))
    return "amparo: " + ", ".join(partes)


DIRETA = ("INEXIGIBILIDADE", "DISPENSA")


def lei(c, regime=None):
    """-> (codigo, rotulo, como_se_sabe, alerta). `codigo` é "8666", "14133" ou None.

    `regime`: origem conferida da licitação, {"data_origem": "AAAA-MM-DD", "origem": texto}, da tabela
    `regime_conferido` (chave UG|modalidade|número da licitação)."""
    a = str(c.get("amparo_legal") or "").upper()
    ass = str(c.get("data_assinatura") or c.get("vigencia_inicio") or "")[:10]
    alerta = None
    if "14.133" in a:
        cod, como = "14133", artigo(a)
    elif "8.666" in a:
        cod, como = "8666", artigo(a)
    elif "10.520" in a or "10.024" in a:
        cod, como = "8666", "pregão (Lei 10.520); o contrato segue a 8.666"
    elif ass and ass < INICIO_14133:
        cod, como = "8666", "assinado antes da Lei 14.133 (art. 190)"
    else:
        return None, "lei não informada nas fontes públicas", "", "amparo legal não localizado: conferir"
    if cod == "8666" and ass > FIM_8666:
        quando = br(dt.date.fromisoformat(ass))
        origem = str((regime or {}).get("data_origem") or "")[:10]
        direta = str(c.get("modalidade") or "").upper() in DIRETA
        if origem and not direta and origem < FIM_8666:
            como += "; art. 191, parágrafo único: %s de %s" % (regime.get("origem") or "licitação",
                                                                br(dt.date.fromisoformat(origem)))
        elif origem and not direta:
            alerta = "Licitação de origem em %s, depois da revogação da 8.666 (30/12/2023): conferir" % br(
                dt.date.fromisoformat(origem))
        elif direta:
            alerta = ("Contratação direta pela 8.666 com contrato assinado em %s, após 30/12/2023: "
                      "conferir o art. 191, caput" % quando)
        else:
            alerta = ("Contrato pela 8.666 assinado em %s, após a revogação: conferir a data do edital "
                      "(art. 191)" % quando)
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


# Presunção para contrato fora da tabela (decisão do usuário, opção A de 30/11/2026): a natureza é deduzida do objeto e
# do amparo, o cartão sai com o limite e a marca «natureza presumida», e a rotina semanal propõe a confirmação num PR.
ESCOPO = re.compile(r"AQUISI|COMPRA|OBTEN|FORNECIMENTO DE (BENS|MATERIA|PE[ÇC]A)|REFORMA|ADEQUA|RETROFIT|CONSTRU|OBRA|"
                    r"PINTURA|REPARA|PESQUISA E DESENVOLV|DESENVOLVIMENTO DE|MODERNIZA|ATUALIZA[ÇC][AÃ]O TECNOL|"
                    r"PROJETO B[AÁ]SICO|PROJETO EXECUTIVO|CONFEC[ÇC][AÃ]O|PROT[OÓ]TIPO|CURSO|INSUMOS|G[EÊ]NEROS|"
                    r"BRUNIMENTO|SUPORTE LOG[IÍ]STICO INICIAL|NACIONALIZA")
CONTINUO = re.compile(r"CONT[IÍ]NU|CONTINUAD|LIMPEZA|CONSERVA[ÇC][AÃ]O|VIGIL[AÂ]NCIA|AGENCIAMENTO|TELEFONIA|SERVI[ÇC]O M[OÓ]VEL|"
                      r"MANUTEN[ÇC][AÃ]O PREVENTIVA|MANUTEN[ÇC][AÃ]O (CORRETIVA )?DE (VE[IÍ]CULOS|VIATURAS)|DESINSETIZA|"
                      r"DEDETIZA|LAVANDERIA|COLETA|OUTSOURCING|LOCA[ÇC][AÃ]O|CREDENCI|M[EÉ]DIC|HOSPITALAR|AMBULATORI|"
                      r"TELECONSULTA|POSTA(L|IS|GEM)|PUBLICA[ÇC][AÃ]O|PUBLICIDADE LEGAL|TRANSPORTE|ENERGIA EL[EÉ]TRICA|"
                      r"LICEN[ÇC]AS? DE (USO|SOFTWARE)|SUPORTE LOG[IÍ]STICO|CORRESPOND[EÊ]NCIA|REVISTA")
MONOPOLIO = re.compile(r"CONCESS[AÃ]O DE SERVI|DISTRIBUI[ÇC][AÃ]O D[OE] G[AÁ]S|G[AÁ]S (NATURAL )?CANALIZADO|"
                       r"USO DO SISTEMA DE DISTRIBUI|[AÁ]GUA E (COLETA DE )?ESGOTO")


# Marcas que decidem antes das demais (medido contra os 128 classificados em 30/11/2026).
ESCOPO_FORTE = re.compile(r"MANUTEN[ÇC][AÃ]O D[OA]S? (BANHEIRO|ALOJAMENTO|TELHADO|CAIXA|PR[EÉ]DIO|PAVILH)|RECONDICIONAMENTO|"
                          r"TRATAMENTO SUPERFICIAL")
CONTINUO_FORTE = re.compile(r"POR MEIO DE PACOTE|PACOTE DE SERVI|MANUTEN[ÇC][AÃ]O E REPARO")


def presumir(c):
    """Natureza deduzida do objeto e do amparo (contrato fora da tabela). Na dúvida, contínuo: o alerta sai antes."""
    a = str(c.get("amparo_legal") or "").upper()
    if "14.133" in a and re.search(r"ARTIGO:\s*75 - INCISO:\s*(IV - ALINEA:\s*[FG]\b|V\b|VI\b|XII\b|XVI\b)", a):
        return "art108"
    o = " ".join(str(c.get("objeto") or "").upper().split())
    if MONOPOLIO.search(o):
        return "monopolio" if "14.133" in a else "continuo"
    # energia comprada da distribuidora por inexigibilidade (art. 74, I) é monopólio; no mercado livre, contínuo
    if re.search(r"ENERGIA EL[EÉ]TRICA", o) and "14.133" in a and re.search(r"ARTIGO:\s*74\b", a):
        return "monopolio"
    if ESCOPO_FORTE.search(o):
        return "escopo"
    if CONTINUO_FORTE.search(o):
        return "continuo"
    cont, esc = CONTINUO.search(o), ESCOPO.search(o)
    if esc and not cont:
        return "escopo"
    if cont and not esc:
        return "continuo"
    if cont and esc:  # as duas marcas: vale a que aparece primeiro no objeto
        return "continuo" if cont.start() < esc.start() else "escopo"
    if str(c.get("categoria") or "") in ("Obras", "Compras"):
        return "escopo"
    return "continuo"


NATUREZA = {"continuo": "serviço contínuo", "escopo": "escopo", "monopolio": "serviço público em monopólio",
            "art108": "escopo (art. 108)"}


def limite(cod, nat, ini, fim, hoje, fim_original=None):
    """-> dict com limite, base, situação, ação ("nova" ou "excepcional") e cor."""
    r = {"limite": "", "base": "", "situacao": "", "acao": None, "cor": ""}
    if not cod or nat not in NATUREZA:
        r["limite"] = "natureza a classificar"
        return r
    if nat == "escopo":
        if cod == "8666":
            r.update(limite="sem teto fixo", base="Lei 8.666, art. 57, §1º; IN 5/2017, Anexo IX, item 2",
                     situacao="prorrogação só pelos motivos do §1º, pelo prazo necessário à conclusão")
        else:
            r.update(limite="sem teto fixo", base="Lei 14.133, art. 111",
                     situacao="prorrogação automática enquanto o objeto não for concluído")
        return r
    if nat == "monopolio":
        if cod == "14133":
            r.update(limite="admite prazo indeterminado", base="Lei 14.133, art. 109",
                     situacao="exige comprovar os créditos a cada exercício")
        else:
            r.update(limite="indeterminado só se justificado no processo",
                     base="Lei 8.666, art. 57, §3º; IN 5/2017, Anexo IX, item 1.1",
                     situacao="o item 1.1 cobre energia, água e esgoto, Correios e Imprensa Nacional: conferir o processo")
        return r
    dias = (fim - hoje).days
    if nat == "art108":
        teto = mais_meses(ini, 120)
        r.update(limite="10 anos em %s" % br(teto), base="Lei 14.133, arts. 108 e 111")
        r["situacao"] = ("vigência além de 10 anos: conferir" if fim > teto + UM_DIA else
                         "se a entrega atrasar, verificar a prorrogação pelo art. 111")
        return r
    if cod == "8666":
        teto, exc = mais_meses(ini, 60), mais_meses(ini, 72)
        r.update(limite="60 meses em %s · excepcional até %s" % (br(teto), br(exc)),
                 base="Lei 8.666, art. 57, II e §4º; IN 5/2017, Anexo IX, itens 3 e 6")
        if fim > exc + UM_DIA:
            r.update(situacao="vigência além de 72 meses: conferir", acao="nova")
        elif fim > teto + UM_DIA:
            r.update(situacao="em prorrogação excepcional: ao fim, só contratação nova", acao="nova")
        elif (teto - fim).days <= 31:
            r.update(situacao="60 meses ao fim deste termo: depois, só a excepcional (até 12 meses) ou contratação nova",
                     acao="excepcional")
        else:
            r["situacao"] = "cabe prorrogação ordinária"
    else:
        teto = mais_meses(ini, 120)
        r.update(limite="10 anos em %s" % br(teto), base="Lei 14.133, arts. 106 e 107; IN 98/2022 c/c IN 5/2017")
        if fim > teto + UM_DIA:
            r.update(situacao="vigência além de 10 anos: conferir", acao="nova")
        elif (teto - fim).days <= 31:
            r.update(situacao="10 anos ao fim deste termo: depois, só contratação nova (a 14.133 não tem excepcional)",
                     acao="nova")
        else:
            r["situacao"] = "cabe prorrogação ordinária"
        if fim_original and (fim_original - ini).days > 5 * 365.25 + 1:
            r["situacao"] += "; %s: conferir" % MARCA_ART_106
    if r["acao"]:
        alem = "além" in r["situacao"]  # limite legal já vencido: vermelho, qualquer que seja o fim cadastrado
        r["cor"] = "red" if alem or dias <= 90 else "orange"  # régua única: vermelho até 90 dias, laranja depois
    return r


def chave_regime(ug, c):
    """Chave da tabela `regime_conferido`: UG 160 | modalidade | número da licitação (cobre todos os contratos da ata)."""
    return "%s|%s|%s" % (ug, str(c.get("modalidade") or "").strip(), str(c.get("licitacao_numero") or "").strip())


CODIGO_LEI = {"Lei 8.666/93": "8666", "Lei 14.133/21": "14133"}
MARCA_ART_106 = "contrato inicial acima de 5 anos (art. 106)"


def atualizar(v, fim, hoje, natureza=None, conferir=None, termo=None):
    """Bloco `vigencia` já enquadrado -> o mesmo, recontado para `hoje` e para o fim `fim` (24/12/2026).

    Serve ao contrato da última leitura pública do Contratos.gov.br: lei, amparo e alerta continuam os daquela leitura;
    meses, limite, situação e cor são refeitos. `natureza` e `conferir` vêm da tabela e valem sobre os guardados."""
    v = dict(v)
    ini = dt.datetime.strptime(v["inicio"], "%d/%m/%Y").date()
    if natureza in NATUREZA:
        v.pop("presumida", None)
        v["natureza"] = NATUREZA[natureza]
        v.pop("conferir", None)
        if conferir:
            v["conferir"] = conferir
    else:
        guardada = str(v.get("natureza") or "").replace(" (presumida)", "")
        natureza = next((k for k, r in NATUREZA.items() if r == guardada), None)
    v["meses_total"] = round((fim - ini).days / MES)
    v["meses_corridos"] = max(int((hoje - ini).days // MES), 0)
    longo = MARCA_ART_106 in str(v.get("situacao") or "")
    v.update(limite(CODIGO_LEI.get(v.get("lei")), natureza, ini, fim, hoje, mais_meses(ini, 72) if longo else None))
    if termo:
        v["termo"] = termo
    return v


def enquadrar(c, hist, hoje, natureza=None, conferir=None, regime=None):
    """Contrato da API + histórico + natureza da tabela -> bloco `vigencia` do contrato."""
    cod, rot, como, alerta = lei(c, regime)
    ini = dt.date.fromisoformat(str(c.get("vigencia_inicio"))[:10])
    fim = dt.date.fromisoformat(str(c.get("vigencia_fim"))[:10])
    meses = round((fim - ini).days / MES)  # 01/11/2012 a 01/11/2027 -> 180; 05/01/2022 a 04/01/2027 -> 60
    corre = int((hoje - ini).days // MES)
    t = termo_vigente(c, hist)
    orig = next((h for h in (hist if isinstance(hist, list) else [])
                 if h.get("tipo") == c.get("tipo") and h.get("numero") == c.get("numero")), None)
    try:
        fim_orig = dt.date.fromisoformat(str((orig or {}).get("vigencia_fim"))[:10])
    except ValueError:
        fim_orig = None
    v = {"lei": rot, "lei_como": como, "inicio": br(ini), "meses_total": meses, "meses_corridos": max(corre, 0),
         "termo": ("%s, de %s" % (t["rotulo"], t["data"]) if t["data"] else t["rotulo"]) if t else "contrato original",
         "natureza": None}
    presumida = natureza not in NATUREZA
    if presumida:
        natureza = presumir(c)
    v["natureza"] = NATUREZA[natureza] + (" (presumida)" if presumida else "")
    if presumida:
        v["presumida"] = True
        conferir = conferir or ("natureza presumida pelo objeto, ainda fora da tabela; "
                                "a rotina semanal propõe a confirmação")
    v.update(limite(cod, natureza, ini, fim, hoje, fim_orig))
    if alerta:
        v["alerta"] = alerta
    if conferir:
        v["conferir"] = conferir
    return v
