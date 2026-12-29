# -*- coding: utf-8 -*-
"""
gof_painel.py (v0.5, 30nov2026) — motor do painel GOF-DF (herdado do painel-mãe GOF-BaApLog em 26/11/2026).

Python determinístico: lê as fontes, calcula os blocos e grava um `dados.json` e um `index.html` único, com os dados
embutidos, sem pedido externo. O navegador só desenha e calcula a idade do dado; nenhum número nasce no navegador.

Blocos (config/om.json liga os opcionais):
  B1           empenhado LÍQUIDO por OMDS (contas 6229201xx = item 23 do TG), UG 160 e 167 separadas, ritmo mensal; a
               emissão bruta (522920101) fica como apoio. Vem do EXTRATO SEM PESSOA (`--extrato`, gerado pela ponte do
               TG em gof_ponte_tg.py). O Portal da Transparência é reserva (`--extrato-portal`), só com o TG parado.
  encerramento marcos da Portaria do encerramento, com a contagem de dias úteis (config/calendario).
  liquidacao   empenhos a liquidar por OMDS e por NE, com o favorecido liberado no config (CPF mascarado).
  regua        crédito em tela, RPNP e etiqueta de cada UG pela data da Portaria (gof_estado_tela.py).
  rp_por_ano   restos a pagar por ano de inscrição (gof_rp_por_ano.py).
  contratos    contratos vigentes e responsáveis (gof_contratos.py).
  avisos       avisos do encerramento por OMDS e UG (gof_avisos.py), com o aviso 8 (vedados_rpnp).

v0.5 (30/11/2026): saem os blocos do painel-mãe que a DF não usa (carteira GCALC, atas do PNCP, capacidade em atas,
dispensa, pendências do coordenador e o vínculo NE -> pregão), e a leitura direta do CSV do TG com pessoa.
Uso: python motor/gof_painel.py --extrato dados/execucao/ultimo.json --saida saida [--hoje AAAA-MM-DD]
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gof_avisos  # noqa: E402
import gof_config as cfg  # noqa: E402
import gof_contratos  # noqa: E402
import gof_estado_tela  # noqa: E402
import gof_rp_por_ano  # noqa: E402
import gof_transparencia as tr  # noqa: E402

VERSAO_MOTOR = "0.5"  # gravada em meta; o rodapé mostra junto o commit do código (versao_codigo), nunca só este texto
DIAS_UTEIS_FRESCO = 2  # até 2 dias úteis o dado do TG é fresco; depois, o Portal pode entrar como reserva
COBERTURA_MIN_PORTAL = 0.9  # o Portal só substitui o TG com pelo menos esta fração das NE dele (em 29/12/2026: 258 de 1.924)
# OMDS, rótulos, exercício e calendário vêm de config/om.json: nada da OM fica fixo no código
OMDS = cfg.chaves_omds()
UG_CONFIG = {o["chave"]: (o["ug160"], o.get("ug167")) for o in cfg.omds()}  # UG sem NE ainda aparece no card
ROTULO_OMDS = cfg.rotulos_curtos_diferentes()
EXERCICIO = cfg.exercicio()
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def sha256(caminho):
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def dias_uteis(desde, ate):
    """Dias uteis (seg a sex) entre duas datas, excluido o dia inicial e incluido o final. Sem feriados (declarado)."""
    if desde is None or ate is None or ate <= desde:
        return 0
    n, d = 0, desde
    while d < ate:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


# Calendário do encerramento do exercício (config/calendario/encerramento_<ano>.json), só o que toca a UGE.
FERIADOS = cfg.feriados()
FERIADOS_2026 = FERIADOS  # nome antigo, mantido para compatibilidade
MARCOS_ENCERRAMENTO = cfg.marcos_encerramento()
NORMA_ENCERRAMENTO = cfg.calendario()["diploma"]


def dias_uteis_com_feriados(desde, ate, feriados=FERIADOS):
    """Dias úteis depois de `desde` até `ate` (inclusive), sem sábado, domingo e os feriados nacionais listados."""
    if ate <= desde:
        return 0
    n, d = 0, desde
    while d < ate:
        d += dt.timedelta(days=1)
        if d.weekday() < 5 and d not in feriados and (d.month, d.day) != (1, 1):
            n += 1
    return n


def bloco_encerramento(hoje, leitura=None):
    """Marcos da Portaria 399-SEF com a contagem de dias úteis e, se houver, a leitura de NE a liquidar há mais de 60 dias."""
    marcos = []
    for data, ev, texto in MARCOS_ENCERRAMENTO:
        d = dt.date.fromisoformat(data)
        marcos.append({"data": data, "evento": ev, "texto": texto, "vencido": d < hoje,
                       "dias_uteis": dias_uteis_com_feriados(hoje, d), "dias_corridos": (d - hoje).days})
    enc = {"norma": NORMA_ENCERRAMENTO, "marcos": marcos,
           "feriados_considerados": sorted(f.isoformat() for f in FERIADOS),
           "dias_uteis_ate_limite_ne": marcos[0]["dias_uteis"], "ne60": None, "rpnp": None, "credito_por_ugr": None, "vedadas": None}
    if leitura:
        enc["ne60"] = {"fonte": leitura.get("fonte"), "posicao_siafi": leitura.get("posicao_siafi"), "hoje": leitura.get("hoje"),
                       "regra": leitura.get("regra"), "total": leitura.get("total"), "por_omds": leitura.get("por_omds"),
                       "maiores": (leitura.get("ne") or [])[:10]}
        enc["rpnp"] = leitura.get("rpnp")
        enc["vedadas"] = leitura.get("vedadas")
        enc["credito_por_ugr"] = leitura.get("credito_por_ugr")
    return enc


# ------------------------------------------------------------------ B1 execucao
BASES_B1 = {
    "liquido": ("Tesouro Gerencial, empenhado LÍQUIDO (contas 6229201xx = item 23 «despesas empenhadas»: emissão + reforço "
                "− anulação), NE emitidas em %d, UG 160xxx e 167xxx" % EXERCICIO, "Empenhado líquido nas %d OMDS" % len(OMDS)),
    "emissao": ("Tesouro Gerencial, conta 522920101 (EMISSÃO BRUTA, sem reforço nem anulação), NE emitidas em %d, "
                "UG 160xxx e 167xxx" % EXERCICIO, "Emissão bruta nas %d OMDS (não é o empenhado líquido)" % len(OMDS)),
    "portal": ("Portal da Transparência (RESERVA): valor da NE no Portal, que mistura emissão e valor atualizado; "
               "não comparável ao líquido do TG", "Valor das NE no Portal (reserva; base mista)"),
}


def bloco_b1(regs, data_dado, base="emissao"):
    """Empenhado por OMDS (UG 160 e 167 separadas) e por mes de emissao. regs = saída de ler_extrato.
    base: "liquido" (extrato v2 do TG), "emissao" (extrato v1) ou "portal". Na base liquida, NE com valor 0,00
    (anulada por inteiro) nao entra na contagem de NE; o valor emitido vai ao apoio."""
    por = {o: {"omds": o, "rotulo": ROTULO_OMDS.get(o, o), "ug160": UG_CONFIG[o][0], "ug167": UG_CONFIG[o][1], "ne160": 0, "valor160": 0.0,
               "ne167": 0, "valor167": 0.0, "por_mes": [0.0] * 12, "ne_anuladas": 0, "emitido": 0.0} for o in OMDS}
    docs = set()
    for r in regs:
        if r["documento"] in docs:
            raise ValueError("NE repetida na entrada (CSV duplicado?): %s" % r["documento"])
        docs.add(r["documento"])
        ug = r["_ug"]
        o = por[tr.UGS[ug]]
        v = tr._num(r["valor"])
        lado = "160" if ug.startswith("160") else "167"
        o["ug" + lado] = ug
        if r.get("_emitido") is not None:
            o["emitido"] += r["_emitido"]
        if base == "liquido" and v == 0.0:
            o["ne_anuladas"] += 1
            continue
        o["ne" + lado] += 1
        o["valor" + lado] += v
        d = tr._data(r.get("data"))
        if d and d.year == EXERCICIO:
            o["por_mes"][d.month - 1] += v
    linhas = []
    for o in OMDS:
        x = por[o]
        x["valor160"], x["valor167"] = round(x["valor160"], 2), round(x["valor167"], 2)
        x["total"] = round(x["valor160"] + x["valor167"], 2)
        x["ne"] = x["ne160"] + x["ne167"]
        x["por_mes"] = [round(v, 2) for v in x["por_mes"]]
        x["emitido"] = round(x["emitido"], 2) if base == "liquido" else None
        linhas.append(x)
    fonte, rotulo = BASES_B1[base]
    out = {"fonte": fonte, "base": base, "rotulo_total": rotulo,
           "data_dado": data_dado, "omds": linhas, "total": round(sum(x["total"] for x in linhas), 2),
           "ne": sum(x["ne"] for x in linhas),
           "marco": cfg.texto("b1_marco"),
           "lastro": "exato (TG, conferido ao centavo com o item 23)" if base == "liquido" else
                     ("exato (TG), mas é emissão bruta" if base == "emissao" else "reserva com lacunas")}
    if base == "liquido":
        out["apoio"] = {"emissao_bruta": round(sum(x["emitido"] for x in linhas), 2),
                        "ne_emitidas": len(docs), "ne_anuladas": sum(x["ne_anuladas"] for x in linhas),
                        "nota": "Líquido = emissão + reforço − anulação. A emissão bruta não soma os reforços nem desconta "
                                "as anulações (inclusive de NE anuladas e reemitidas). O ritmo mensal usa o mês de emissão da NE."}
    return out


# ------------------------------------------------------------------ extrato sem pessoa (ponte para a nuvem)
CAMPOS_EXTRATO = ("documento", "ug", "data", "valor", "modalidade")


def _br(v):
    """1234.5 -> '1.234,50' (formato do CSV do TG, que o leitor espera)."""
    return f"{v:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


def gerar_extrato(regs, data_execucao, origem):
    """Extrato SEM PESSOA (formato v1, base emissão): uma linha por NE. Usado pelo Portal (reserva). Sem favorecido nem texto."""
    linhas = [{"documento": r["documento"], "ug": r["_ug"], "data": r.get("data"), "valor": round(tr._num(r["valor"]), 2),
               "modalidade": r.get("modalidade") or ""} for r in regs]
    return {"versao": 1, "data_execucao": data_execucao, "origem": origem, "campos": list(CAMPOS_EXTRATO), "ne": linhas}


def ler_extrato(extrato):
    """Extrato -> regs no formato do leitor. Versão 2: valor = LÍQUIDO e valor_emitido no _emitido."""
    return [{"documento": x["documento"], "valor": _br(x["valor"]), "data": x["data"], "_ug": x["ug"], "_nome": tr.UGS[x["ug"]],
             "modalidade": x.get("modalidade", ""), "_emitido": x.get("valor_emitido")} for x in extrato["ne"]]


def base_do_extrato(extrato):
    return "liquido" if extrato.get("versao") == 2 and extrato.get("base") == "liquido_6229201" else "emissao"


# ------------------------------------------------------------------ apresentação (pedido do usuário, 02/12/2026)
TOL = 0.005


def ne_curta(ne):
    """160336000012026NE000193 -> 160336…26NE000193 (UG, os 2 últimos dígitos do ano e o número da NE: o ano distingue
    NE de mesmo número em anos diferentes, decisão do usuário de 02/12/2026; o meio omitido é a gestão)."""
    ne = str(ne or "")
    return "%s…%s" % (ne[:6], ne[-10:]) if len(ne) > 14 else ne


def concentracao(liq, limiar=None):
    """Nota dos cartões «Liquidado do empenhado» e «A liquidar há mais de 60 dias»: quando UMA NE responde por mais de
    `limiar`% do empenhado (1º) ou do a liquidar há mais de 60 dias (2º), o cartão mostra o número sem ela.
    1º: % liquidado sem a NE = (liquidado − liquidado da NE) ÷ (empenhado − empenhado da NE); empenhado da NE = a liquidar
    + liquidado (contas 6229201xx). 2º: a liquidar há mais de 60 dias menos o a liquidar da NE.
    Só olha `liquidacao.por_ne` (NE com saldo a liquidar). Sem caso, a chave vem None e a linha não aparece."""
    limiar = cfg.limiar_concentracao() if limiar is None else float(limiar)
    out = {"limiar_pct": limiar, "liquidado": None, "mais60": None}
    L = (liq or {}).get("por_ne") or []
    t = (liq or {}).get("total") or {}
    if not L or not t:
        return out

    def base(x, valor, pct):
        return {"ne": x["ne"], "ne_curta": ne_curta(x["ne"]), "omds": x.get("omds"), "ug": x.get("ug"),
                "contrato": x.get("contrato"), "valor": round(valor, 2), "pct_do_total": round(pct, 2)}

    emp = t.get("empenhado") or 0.0
    if emp > TOL:
        x = max(L, key=lambda r: ((r.get("a_liquidar") or 0) + (r.get("liquidado") or 0), r["ne"]))
        e_ne = (x.get("a_liquidar") or 0) + (x.get("liquidado") or 0)
        resto = emp - e_ne
        if 100 * e_ne / emp > limiar and resto > TOL:
            d = base(x, e_ne, 100 * e_ne / emp)
            d["pct_liquidado_sem"] = round(100 * ((t.get("liquidado") or 0) - (x.get("liquidado") or 0)) / resto, 2)
            out["liquidado"] = d
    m60 = t.get("mais60_valor") or 0.0
    M = [r for r in L if (r.get("dias") or 0) > 60 and (r.get("a_liquidar") or 0) > TOL]
    if m60 > TOL and M:
        x = max(M, key=lambda r: (r["a_liquidar"], r["ne"]))
        if 100 * x["a_liquidar"] / m60 > limiar:
            d = base(x, x["a_liquidar"], 100 * x["a_liquidar"] / m60)
            d["mais60_sem"] = round(m60 - x["a_liquidar"], 2)
            d["mais60_ne_sem"] = max(0, (t.get("mais60_ne") or 0) - 1)
            out["mais60"] = d
    return out


def enriquecer_por_ne(liq, extrato):
    """Completa `liquidacao.por_ne` com a modalidade do extrato do TG quando a ponte ainda não a trouxe (dados de antes
    de 02/12/2026). Não muda valor nenhum."""
    if not liq or not liq.get("por_ne") or not extrato:
        return liq
    mod = {x["documento"]: x.get("modalidade") or "" for x in extrato.get("ne") or []}
    for x in liq["por_ne"]:
        if not x.get("modalidade") and mod.get(x["ne"]):
            x["modalidade"] = mod[x["ne"]]
    return liq


# ------------------------------------------------------------------ rodapé «Fontes e método» (P-021, 02/12/2026)
# rótulo legível de cada fonte do meta.fontes: o nome do arquivo sozinho («ultimo.json») repetia e não dizia o bloco
ROTULO_FONTE = {"execucao_tg": "execução (B1, TG)", "execucao_portal": "execução (B1, Portal da Transparência, reserva)",
                "liquidacao": "liquidação", "regua": "régua (crédito em tela e RPNP)", "rp_por_ano": "restos a pagar por ano",
                "contratos": "contratos", "vedados_rpnp": "aviso 8 (diárias, ajuda de custo e suprimento)"}


def caminho_legivel(caminho):
    """Caminho da fonte relativo à raiz do repositório (dados/execucao/ultimo.json); fora dela, o caminho dado."""
    p = Path(caminho)
    try:
        return p.resolve().relative_to(cfg.RAIZ).as_posix()
    except ValueError:
        return p.as_posix()


def fonte(nome, caminho, data_dado, **extra):
    """Entrada de meta.fontes: bloco (nome e rótulo), caminho legível, arquivo, sha256 e data do dado."""
    d = {"nome": nome, "bloco": ROTULO_FONTE.get(nome, nome), "caminho": caminho_legivel(caminho),
         "arquivo": Path(caminho).name, "sha256": sha256(caminho), "data_dado": data_dado}
    d.update(extra)
    return d


def versao_codigo():
    """Commit do código que montou a página: GITHUB_SHA na montagem; fora dela, `git rev-parse`. Sem nenhum: None
    (o portão do rodapé reprova: a versão nunca é um texto parado)."""
    sha = (os.environ.get("GITHUB_SHA") or "").strip()
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha):
        try:
            sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cfg.RAIZ, capture_output=True, text=True,
                                 timeout=10, check=True).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            sha = ""
    return sha[:12] if re.fullmatch(r"[0-9a-f]{7,40}", sha) else None


def fonte_liquidacao(c=None):
    """Fonte do bloco de liquidação com os nomes do config da OM (assinatura e ponte), nunca os do painel-mãe."""
    nome, ponte = cfg.nome_assinatura("execucao_por_ne", c), cfg.nome_ponte(c)
    return "TG, assinatura %s (contas 6229201xx), pela %s" % (
        "«%s»" % nome if nome else "de emissão × execução por NE", "«%s»" % ponte if ponte else "ponte do TG")


VIGIA_HORAS_MAX = 24  # batimento do vigia mais velho que isto: o vigia parou (D-4 do vigia único, LOG-191)
BRT = dt.timezone(dt.timedelta(hours=-3))  # Brasília, sem horário de verão desde 2019


# estado do vigia em palavras de leitor (29/12/2026); as chaves são as de gof_batimento.ESTADOS (conferido em teste)
TEXTO_ESTADO = {
    "OK": "tudo em dia", "PAGINA_INACESSIVEL": "a página não abriu", "DISPARO_RECUSADO": "a montagem não pôde ser acionada",
    "MONTAGEM_ATRASADA": "a página ainda não tinha o último lote do Tesouro Gerencial",
    "BLOCO_PARADO": "parte da página ainda não tinha o último lote do Tesouro Gerencial",
    "PONTE_NAO_GRAVOU": "um arquivo do Tesouro Gerencial chegou e não foi gravado",
    "TG_NAO_ENTREGOU": "o Tesouro Gerencial não entregou os arquivos do dia",
    "TG_INCOMPLETO": "o Tesouro Gerencial entregou só parte dos arquivos",
    "AGUARDANDO_TG": "aguardando os arquivos do dia", "AGUARDANDO_MONTAGEM": "aguardando a montagem do dia",
    "DISPARO_SEM_TOKEN": "a montagem segue só pela agenda", "FONTE_PARADA": "uma fonte pública sem leitura nova"}


def situacao_montagem(caminho):
    """dados/vigia/montagem.json (montar_com_reserva.py) -> meta.situacao: partes que ficaram com a última leitura
    aprovada, e desde quando. Ausente, ilegível ou tudo novo: None."""
    try:
        v = json.load(open(caminho, encoding="utf-8"))
        partes = [p for p in v.get("partes") or [] if p in ("tg", "publicas")]
        return {"partes": partes, "desde": {p: dt.date.fromisoformat(v["desde"][p]).isoformat() for p in partes}} if partes else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def vigia_meta(caminho, agora):
    """dados/vigia/estado.json (gof_batimento.py) -> meta.vigia: {hora, estado, nivel, atrasado} ou {ausente: True}.
    `agora`: datetime de Brasília da montagem. Sem a idade em horas: ela mudaria a cada montagem sem mudar o dado."""
    try:
        v = json.load(open(caminho, encoding="utf-8"))
        hora = dt.datetime.strptime(v["hora"], "%Y-%m-%d %H:%M").replace(tzinfo=BRT)
    except (OSError, ValueError, KeyError, TypeError):
        return {"ausente": True}
    idade = round((agora - hora).total_seconds() / 3600, 1)
    return {"hora": v["hora"], "estado": v.get("estado") or "", "nivel": v.get("nivel") or "", "atrasado": idade > VIGIA_HORAS_MAX}


def texto_vigia(vg, gerado_em=None):
    """Frase do batimento no rodapé (visível, fora de «Fontes e método»). `gerado_em` 'AAAA-MM-DD HH:MM': se a página saiu
    depois de uma conferência com falha, diz isso; o vigia só confere de manhã e a correção pode ter vindo à tarde."""
    if not vg or vg.get("ausente"):
        return "Vigia da ponte: batimento não lido nesta montagem."
    d, h = vg["hora"][:10], vg["hora"][11:16]
    t = "Vigia da ponte: última conferência em %s/%s/%s às %s (%s)." % (d[8:10], d[5:7], d[:4], h.replace(":", "h"),
                                                                                TEXTO_ESTADO.get(vg["estado"], vg["estado"]))
    if vg.get("nivel") == "FALHA" and gerado_em and gerado_em > vg["hora"]:
        if int(gerado_em[:4]) > EXERCICIO and vg["estado"] in ("MONTAGEM_ATRASADA", "BLOCO_PARADO"):
            t += " Os lotes com dados do ano novo aguardam a abertura do exercício."  # o vigia segue cobrando até lá
        else:
            t += " Esta página foi gerada depois dessa conferência."
    if vg.get("atrasado"):
        t += " Atenção: o vigia não confere há mais de %d horas." % VIGIA_HORAS_MAX
    return t


def rodape(dados, c=None):
    """Texto do rodapé, gerado dos dados e do config; o navegador só desenha. Conferido por verificar_rodape.py."""
    m = dados["meta"]
    linhas = []
    g, lq = dados.get("regua"), dados.get("liquidacao")
    if g:
        rv = g.get("regra_vencido") or ""
        t = "Crédito em tela e RPNP: %s. %s." % (g.get("posicao_siafi") or "", rv[:1].upper() + rv[1:])
        if g.get("regra_estado"):
            t += " Etiqueta pela Portaria: %s." % g["regra_estado"]
        linhas.append(t)
    if lq:
        linhas.append("Empenho e liquidação: %s; %s." % (lq.get("fonte") or "", lq.get("regra") or ""))
        for k in ("ressalva_contas", "ressalva_identidade"):  # conta nova sem papel; NE que não fecha 5229 x 6229 (P-019)
            if lq.get(k):
                linhas.append("Ressalva da liquidação: %s." % lq[k])
    commit = m.get("commit")
    return {"dado_pessoal": cfg.frase_dado_pessoal(c),
            "fontes": [{k: f.get(k) for k in ("nome", "bloco", "caminho", "data_dado", "sha256")} for f in m.get("fontes") or []],
            "linhas": linhas,
            "vigia": texto_vigia(m.get("vigia"), m.get("gerado_em")), "vigia_atrasado": bool((m.get("vigia") or {}).get("atrasado")),
            "versao": "Motor v%s · código %s" % (m.get("versao_motor"), commit or "sem commit")}


# ------------------------------------------------------------------ montagem e HTML
def montar(regs, data_execucao, hoje, fontes, base="emissao"):
    idade_b1 = dias_uteis_com_feriados(dt.date.fromisoformat(data_execucao), hoje)
    return {"meta": {"versao_motor": VERSAO_MOTOR, "base_b1": base, "hoje": hoje.isoformat(), "fase": "A", "fontes": fontes,
                     "fonte_b1": "tg", "idade_b1_dias_uteis": idade_b1, "b1_fresco": idade_b1 <= DIAS_UTEIS_FRESCO,
                     "dias_uteis_fresco": DIAS_UTEIS_FRESCO},
            "b1": bloco_b1(regs, data_execucao, base)}



def json_canonico(dados):
    return json.dumps(dados, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def render_html(dados):
    corpo = json_canonico(dados)
    h = hashlib.sha256(corpo.encode("utf-8")).hexdigest()
    # brasões das OM (config/brasoes_<om>.json: PNG 128 px em data URI); bloco próprio, fora do hash dos dados
    pb = cfg.brasoes_caminho()
    brasoes = pb.read_text(encoding="utf-8").replace("</", "<\\/") if pb and pb.exists() else "{}"
    ref = cfg.referencia_regional() or {}
    cal = cfg.calendario()
    # textos e tabelas da OM injetados no modelo (config/om.json e calendário)
    trocas = {"__NOME_JS__": cfg.js_objeto(cfg.rotulo_por_chave()), "__ORDEM_JS__": cfg.js_lista(cfg.ordem_rotulos()),
              "__UGNOME_JS__": cfg.js_objeto(cfg.ug_nome()), "__EYEBROW__": html.escape(cfg.eyebrow(), quote=False),
              "__EXTRAS_JS__": cfg.js_objeto(cfg.brasoes_extras()),
              "__TITULO_H1__": html.escape(cfg.texto("titulo"), quote=False),
              "__NORMA_CURTA__": html.escape(cal.get("diploma_curto", ""), quote=False),
              "__NORMA_RODAPE__": html.escape(cal.get("diploma_rodape", ""), quote=False),
              "__REF_REGIONAL__": html.escape(ref.get("resumo", ""), quote=False)}
    modelo = Path(__file__).with_name("gof_painel_modelo.html").read_text(encoding="utf-8")
    for k, v in trocas.items():
        modelo = modelo.replace(k, v)
    # blocos do encerramento (restos a pagar por ano, contratos, liquidação por NE): JS próprio, antes do fim do script
    js = Path(__file__).with_name("gof_painel_v24.js").read_text(encoding="utf-8")
    fim = modelo.rindex("})();\n</script>")
    modelo = modelo[:fim] + js + modelo[fim:]
    # texto livre (objeto de contrato, favorecido) não pode casar com marcador nem abrir tag: os dados entram por último,
    # numa passada só, com «<» escapado no JSON
    modelo = (modelo.replace("__BRASOES__", brasoes).replace("__HASH__", h)
              .replace("__TITULO__", html.escape(cfg.texto("titulo_pagina"))))
    return modelo.replace("__DADOS__", corpo.replace("<", "\\u003c"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Motor do painel GOF-DF")
    ap.add_argument("--extrato", required=True, help="extrato SEM PESSOA da execução (gof_ponte_tg.py -> dados/execucao)")
    ap.add_argument("--extrato-portal", default=None, help="extrato SEM PESSOA do Portal (gof_portal.py); reserva do B1")
    ap.add_argument("--encerramento", default="dados/encerramento/ultimo.json",
                    help="leitura SEM PESSOA de NE a liquidar há mais de 60 dias (TG); ausente = só o calendário")
    ap.add_argument("--liquidacao", default="dados/liquidacao/ultimo.json",
                    help="liquidação por OMDS gerada todo dia pela ponte do TG (gof_ponte_tg.py); ausente = sem o bloco")
    ap.add_argument("--regua", default="dados/encerramento/regua.json",
                    help="crédito em tela e régua por OMDS (gof_regua_tg.py); ausente = sem o bloco")
    ap.add_argument("--rp-por-ano", default="dados/encerramento/rp_por_ano.json",
                    help="RPNP por ano de inscrição (gof_rp_por_ano.py); só com o bloco rp_por_ano ligado")
    ap.add_argument("--vedados", default="dados/encerramento/vedados_rpnp.json",
                    help="aviso 8: diárias, ajuda de custo e suprimento a liquidar (gof_vedados_rpnp.py); bloco vedados_rpnp")
    ap.add_argument("--contratos", default="dados/contratos/contratos.json",
                    help="contratos vigentes (gof_contratos.py); só com o bloco contratos ligado")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--hoje", default=dt.date.today().isoformat())
    ap.add_argument("--vigia", default="dados/vigia/estado.json", help="batimento do vigia da ponte (gof_batimento.py)")
    ap.add_argument("--situacao", default="dados/vigia/montagem.json", help="partes mantidas na última leitura (montar_com_reserva.py)")
    o = ap.parse_args(argv)
    hoje = dt.date.fromisoformat(o.hoje)
    ext = json.load(open(o.extrato, encoding="utf-8"))
    regs = ler_extrato(ext)
    data_exec = ext["data_execucao"]
    fonte_b1, motivo_b1, data_portal, base = "tg", None, None, base_do_extrato(ext)
    fontes = [fonte("execucao_tg", o.extrato, data_exec, nota="extrato sem pessoa")]
    # o Portal só substitui o TG parado há mais de DIAS_UTEIS_FRESCO dias úteis, mais atual que ele, do mesmo exercício e com
    # quase todas as NE: trocar 1.924 notas por 258 reduziria a página em silêncio (29/12/2026)
    if o.extrato_portal and Path(o.extrato_portal).exists():
        ext_p = json.load(open(o.extrato_portal, encoding="utf-8"))
        data_portal = ext_p.get("data_execucao")
        idade_tg = dias_uteis_com_feriados(dt.date.fromisoformat(data_exec), hoje)
        n_portal, n_tg = len(ext_p.get("ne") or []), len(ext.get("ne") or [])
        mais_atual = idade_tg > DIAS_UTEIS_FRESCO and data_portal and data_portal > data_exec
        if mais_atual and hoje.year > EXERCICIO:
            motivo_b1 = "exercicio encerrado: vale a ultima posicao do TG"
        elif mais_atual and n_portal < COBERTURA_MIN_PORTAL * n_tg:
            motivo_b1 = "TG parado, mas o Portal so tem %d de %d NE" % (n_portal, n_tg)
        elif mais_atual:
            regs = ler_extrato(ext_p)
            fonte_b1, data_exec, base = "portal", data_portal, "portal"
            motivo_b1 = "TG parado ha %d dias uteis e Portal mais atual (%s > %s)" % (idade_tg, data_portal, ext["data_execucao"])
            fontes = [fonte("execucao_portal", o.extrato_portal, data_exec,
                            nota="RESERVA: Portal da Transparencia, lacunas e atraso de ~7 dias; extrato sem pessoa")]
        else:
            motivo_b1 = "TG fresco (%d dias uteis)" % idade_tg if idade_tg <= DIAS_UTEIS_FRESCO else "TG parado, mas Portal nao e mais atual (%s <= %s)" % (data_portal, data_exec)
    dados = montar(regs, data_exec, hoje, fontes, base=base)
    dados["meta"].update({"fonte_b1": fonte_b1, "fonte_b1_motivo": motivo_b1, "data_portal": data_portal,
                          "data_tg": ext["data_execucao"]})
    leitura = json.load(open(o.encerramento, encoding="utf-8")) if o.encerramento and Path(o.encerramento).exists() else None
    dados["encerramento"] = bloco_encerramento(hoje, leitura)
    # Encerramento do exercício (Portaria 399-SEF): liquidação diária (ponte) e crédito em tela/régua (leitura datada)
    for chave, caminho in (("liquidacao", o.liquidacao), ("regua", o.regua)):
        dados[chave] = json.load(open(caminho, encoding="utf-8")) if caminho and Path(caminho).exists() else None
        if chave == "regua" and dados[chave]:  # etiqueta de cada UG/OMDS pela data da Portaria (decisão de 26/11/2026)
            gof_estado_tela.aplicar(dados[chave], hoje, MARCOS_ENCERRAMENTO,
                                    cfg.carregar().get("prorrogacoes_tela") or [])
        if dados[chave]:
            dados["meta"]["fontes"].append(fonte(chave, caminho, dados[chave].get("data_dado")))
            if chave == "liquidacao":  # nome da assinatura e da ponte do config da OM (P-021)
                dados[chave]["fonte"] = fonte_liquidacao()
    enriquecer_por_ne(dados.get("liquidacao"), ext)
    dados["concentracao"] = concentracao(dados.get("liquidacao"))
    # blocos opcionais: a chave só entra no dados.json com o bloco ligado no config
    for bloco, caminho, data_campo, ressalva in (
            ("rp_por_ano", o.rp_por_ano, "data_dado",
             "Restos a pagar por ano de inscrição: a leitura do TG por NE ainda não chegou ou não passou na conferência "
             "(soma por NE = item 43 da régua); a página segue com a régua."),
            ("contratos", o.contratos, "data_coleta",
             "Contratos vigentes: coleta ainda não disponível (nenhuma fonte pública respondeu até agora).")):
        if not cfg.bloco_ligado(bloco):
            continue
        try:
            lido = json.load(open(caminho, encoding="utf-8")) if caminho and Path(caminho).exists() else None
        except (OSError, ValueError):
            lido = None  # arquivo ilegível: o bloco sai com ressalva e a página publica
        if isinstance(lido, dict):
            if bloco == "rp_por_ano" and not lido.get("ausente"):  # mesmos anos e as duas UG em toda OMDS (02/12/2026)
                lido = gof_rp_por_ano.completar_anos(lido, cfg.rp_ano_inicial())
            if bloco == "contratos":  # coleta de outro dia (o passo caiu): dias e contagens refeitos para hoje
                lido = gof_contratos.recontar(lido, hoje)
            dados[bloco] = lido
            dados["meta"]["fontes"].append(fonte(bloco, caminho, lido.get(data_campo)))
        else:
            dados[bloco] = {"ausente": True, "ressalva": ressalva}
    # avisos do encerramento por OMDS e UG, recalculados a cada montagem (decisão do usuário de 26/11/2026, opção B)
    rp_ok = dados.get("rp_por_ano") if isinstance(dados.get("rp_por_ano"), dict) else None
    ved = None
    if cfg.bloco_ligado("vedados_rpnp") and o.vedados and Path(o.vedados).exists():
        try:
            ved = json.load(open(o.vedados, encoding="utf-8"))
            dados["meta"]["fontes"].append(fonte("vedados_rpnp", o.vedados, ved.get("data_dado")))
        except (OSError, ValueError):
            ved = None  # ilegível: o aviso 8 não sai e a página publica
    if dados.get("regua"):
        import gof_rp_controle

        gof_rp_controle.preparar(dados["regua"], rp_ok, cfg.bloco_ligado("rp_por_ano"))
    dados["avisos"] = gof_avisos.montar(hoje, cfg.exercicio(), dados.get("regua"), dados.get("liquidacao"), rp_ok,
                                        cfg.calendario(), gof_estado_tela.data_recolhimento(MARCOS_ENCERRAMENTO), ved)
    agora = dt.datetime.now(BRT)
    dados["meta"]["vigia"] = vigia_meta(o.vigia, agora)
    dados["meta"].update({"gerado_em": agora.strftime("%Y-%m-%d %H:%M"), "situacao": situacao_montagem(o.situacao),
                          "exercicio": EXERCICIO,
                          "liquidar_ate": gof_avisos.datas(cfg.calendario(), EXERCICIO)["liquidar_para_pagar"].isoformat()})
    dados["meta"]["commit"] = versao_codigo()
    dados["meta"]["rodape"] = rodape(dados)
    s = Path(o.saida)
    s.mkdir(parents=True, exist_ok=True)
    (s / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    (s / "index.html").write_text(render_html(dados), encoding="utf-8")
    print("B1: %d NE, R$ %.2f | blocos: %s" % (dados["b1"]["ne"], dados["b1"]["total"],
                                             ", ".join(k for k in dados if k not in ("meta", "b1") and dados[k])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
