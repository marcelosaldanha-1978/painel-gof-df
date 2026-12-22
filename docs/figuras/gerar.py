# -*- coding: utf-8 -*-
"""gerar3.py (v3, 30/11/2026): as figuras animadas do README e do SECURITY do painel-gof-df.

Uso histórico: python gerar.py <repo-df> <saida>
Edição institucional: python gerar.py --institucional <saida> [--conferir] [--documentos <repo-df>]

Para cada figura saem dois arquivos: <nome>.svg (paleta escura, a padrão) e <nome>-claro.svg (o mesmo desenho na
paleta clara), para o README usar <picture> com prefers-color-scheme.

Regras do GitHub (SVG dentro de <img>): só CSS @keyframes; sem script, SMIL, foreignObject, hover, fonte ou imagem
externa (os brasões vão em data URI); fonte do sistema. Toda animação fica dentro de
@media (prefers-reduced-motion: no-preference). Sem ela, cada figura mostra um estado final estático e legível:
os elementos de classe «so» só aparecem parados e os de classe «ao» só aparecem com movimento.
Nada pisca mais de 3 vezes por segundo; os ciclos têm de 8 a 16 s.

Os números vêm do repositório (dados/painel/ultimo/dados.json, dados/contratos/contratos.json, config/om.json) e as
regras, do código (motor/ e .github/). As larguras de texto são medidas com a métrica da DejaVu Sans, a fonte de
reserva mais larga no Linux; o gerador avisa quando um texto não cabe na caixa.
"""
import datetime as dt
import json
import math
import pathlib
import re
import sys
import xml.dom.minidom
from xml.sax.saxutils import escape as E

# O modo institucional não precisa das bases financeiras do gerador histórico.
if __name__ == "__main__" and sys.argv[1:2] == ["--institucional"]:
    from institucional import main as gerar_institucional
    gerar_institucional(sys.argv[2:])
    raise SystemExit(0)

REPO, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
BR = json.loads((REPO / "config/brasoes_df.json").read_text(encoding="utf-8"))
OM = json.loads((REPO / "config/om.json").read_text(encoding="utf-8"))
CT = json.loads((REPO / "dados/contratos/contratos.json").read_text(encoding="utf-8"))
DJ = json.loads((REPO / "dados/painel/ultimo/dados.json").read_text(encoding="utf-8"))
ORDEM = [o["chave"] for o in OM["omds"]]
NOME_OMDS = {"DF": "Diretoria de Fabricação", "AGR": "Arsenal de Guerra do Rio", "AGSP": "Arsenal de Guerra de São Paulo"}

FONT = '-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Helvetica Neue",Arial,sans-serif'

# ------------------------------------------------------------------ paletas (tokens §X§ trocados na gravação)
PAL = {
    "escuro": dict(G="#30d158", B="#0a84ff", TE="#64d2ff", P="#bf5af2", O="#ff9f0a", R="#ff453a", GR="#8e8e93",
                   AM="#ffd60a", FG="#ffffff", INK="#f5f5f7", TXT="#d9dde3", SUB="#a7adb7", MUT="#8e8e93",
                   PANEL="#0b1220", BG0="#0b1220", BG1="#101a33", BG2="#1a1036", CARD="#ffffff", CARDO=".07",
                   CARDS="#ffffff", CARDSO=".16", CARD2="#ffffff", CARD2O=".045", CHIPO=".09", TT0="#ffffff",
                   TT1="#b9d6ff", SHO=".35", GLO=".38", CURB="#ffffff", CURT="#0b1220", LINE="#3a3a3c",
                   OMDF="#0a84ff", OMAGR="#bf5af2", OMAGSP="#64d2ff"),
    "claro": dict(G="#1a7f37", B="#0969da", TE="#0b7285", P="#8250df", O="#bc4c00", R="#cf222e", GR="#6e7781",
                  AM="#9a6700", FG="#0b1220", INK="#0b1220", TXT="#1f2328", SUB="#4f5a66", MUT="#6e7781",
                  PANEL="#ffffff", BG0="#f8fafd", BG1="#eef3fa", BG2="#f3effa", CARD="#ffffff", CARDO=".9",
                  CARDS="#0b1220", CARDSO=".13", CARD2="#0b1220", CARD2O=".035", CHIPO=".06", TT0="#0b1220",
                  TT1="#1d4ed8", SHO=".08", GLO=".16", CURB="#0b1220", CURT="#ffffff", LINE="#c9d1d9",
                  OMDF="#0969da", OMAGR="#8250df", OMAGSP="#0b7285"),
}
G, B, TE, P, O, R, GR, AM = ("§%s§" % k for k in ("G", "B", "TE", "P", "O", "R", "GR", "AM"))
FG, INK, TXT, SUB, MUT, PANEL, LINE = ("§%s§" % k for k in ("FG", "INK", "TXT", "SUB", "MUT", "PANEL", "LINE"))
CURB, CURT = "§CURB§", "§CURT§"
COR_OMDS = {"DF": "§OMDF§", "AGR": "§OMAGR§", "AGSP": "§OMAGSP§"}
COR = {"red": R, "orange": O, "amber": AM, "green": G, "blue": B, "gray": GR, "": TXT}

# ------------------------------------------------------------------ largura de texto (métrica da DejaVu Sans, por 100 px)
_CH = (' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~'
       'ÀÁÂÃÇÉÊÍÓÔÕÚàáâãçéêíóôõúü·–…›‹→←↑↓✓≥≤Σ×÷º°ª§€≠')
_WR = [32, 40, 46, 84, 64, 95, 78, 27, 39, 39, 50, 84, 32, 36, 32, 34, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 34, 34, 84,
       84, 84, 53, 100, 68, 69, 70, 77, 63, 58, 77, 75, 29, 29, 66, 56, 86, 75, 79, 60, 79, 69, 63, 61, 73, 68, 99, 69, 61,
       69, 39, 34, 39, 84, 50, 50, 61, 63, 55, 63, 62, 35, 63, 63, 28, 28, 58, 28, 97, 63, 61, 63, 63, 41, 52, 39, 63, 59,
       82, 59, 59, 52, 64, 34, 64, 84, 68, 68, 68, 68, 70, 63, 63, 29, 79, 79, 79, 73, 61, 61, 61, 61, 55, 62, 62, 28, 61,
       61, 61, 63, 63, 32, 50, 100, 40, 40, 84, 84, 84, 84, 84, 84, 84, 63, 84, 84, 47, 50, 47, 50, 64, 84]
_WB = [35, 46, 52, 84, 70, 100, 87, 31, 46, 46, 52, 84, 38, 42, 38, 37, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70, 40, 40, 84,
       84, 84, 58, 100, 77, 76, 73, 83, 68, 68, 82, 84, 37, 37, 77, 64, 100, 84, 85, 73, 85, 77, 72, 68, 81, 77, 110, 77,
       72, 73, 46, 37, 46, 84, 50, 50, 67, 72, 59, 72, 68, 44, 72, 71, 34, 34, 67, 34, 104, 71, 69, 72, 72, 49, 60, 48,
       71, 65, 92, 65, 65, 58, 71, 37, 71, 84, 77, 77, 77, 77, 73, 68, 68, 37, 85, 85, 85, 81, 67, 67, 67, 67, 59, 68, 68,
       34, 69, 69, 69, 71, 71, 38, 50, 100, 41, 41, 84, 84, 84, 84, 84, 84, 84, 68, 84, 84, 56, 50, 56, 50, 70, 84]
CLS = {"k": (13, True, 2.0), "h": (17, True, 0.0), "s": (13, False, 0.0), "t": (14, False, 0.0), "ct": (13, True, 0.0),
       "tt": (40, True, -1.0), "n": (13, True, 0.0)}
AVISOS = []


def tw(s, size, bold=False, ls=0.0):
    tab = _WB if bold else _WR
    tot = 0
    for ch in s:
        i = _CH.find(ch)
        tot += tab[i] if i >= 0 else 100
    return tot * size / 100 + ls * len(s)


def plano(s):
    """Texto sem marcação (para medir)."""
    s = re.sub(r"<[^>]+>", "", s)
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def nf(v):
    return ("%.2f" % v).rstrip("0").rstrip(".")


# ------------------------------------------------------------------ formatação brasileira
def brl(v, casas=2):
    s = f"{v:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def rs(v):
    return "R$ " + brl(v)


def mi(v):
    return ("R$ " + brl(v / 1e6) + " mi") if abs(v) >= 1e6 else rs(v)


def pc(v, casas=1):
    return brl(v, casas) + "%"


def dbr(s):
    return dt.date.fromisoformat(str(s)[:10]).strftime("%d/%m/%Y")


# ------------------------------------------------------------------ animação (tudo vai para dentro do @media)
MOT = []
_N = [0]


def nid(p="a"):
    _N[0] += 1
    return "%s%d" % (p, _N[0])


def pct(f):
    return ("%.3f" % max(0.0, min(100.0, f * 100))).rstrip("0").rstrip(".") + "%"


def kf(frames):
    d = {}
    for f, css in frames:
        d[round(max(0.0, min(1.0, f)), 5)] = css
    if 0.0 not in d:
        d[0.0] = d[min(d)]
    if 1.0 not in d:
        d[1.0] = d[max(d)]
    name = nid("k")
    MOT.append("@keyframes %s{%s}" % (name, "".join("%s{%s}" % (pct(f), c) for f, c in sorted(d.items()))))
    return name


def anim(frames, D, timing="linear", delay=0.0):
    """-> nome de classe com a animação (registrada no bloco de movimento)."""
    k = kf(frames)
    c = nid("a")
    MOT.append(".%s{animation:%s %ss %s %ss infinite}" % (c, k, nf(D), timing, nf(delay)))
    return c


def degraus(D, mud, prop="opacity", timing="linear"):
    """Valor em degraus: mud = [(fração, valor)], o valor vale até a próxima mudança; antes da 1ª vale o último."""
    mud = sorted(mud)
    fr = []
    for i, (f, v) in enumerate(mud):
        fr.append((f, "%s:%s" % (prop, v)))
        anterior = mud[i - 1][1] if i else mud[-1][1]
        if f > 0:
            fr.append((f - 0.0006, "%s:%s" % (prop, anterior)))
    if mud[0][0] > 0:
        fr.append((0, "%s:%s" % (prop, mud[-1][1])))
    fr.append((1, "%s:%s" % (prop, mud[-1][1])))
    return anim(fr, D, timing)


def suave(D, pts, prop="opacity", timing="linear"):
    """Valor interpolado: pts = [(fração, valor)]."""
    return anim([(f, "%s:%s" % (prop, v)) for f, v in pts], D, timing)


def lampejo(D, em, larg=0.03, pico=1.0, base=0.0):
    fr = [(0, "opacity:%s" % base), (1, "opacity:%s" % base)]
    for t in em:
        fr += [(t - larg, "opacity:%s" % base), (t, "opacity:%s" % pico), (t + larg * 2.5, "opacity:%s" % base)]
    return anim(fr, D)


def janela(D, a, b, e=0.015):
    """Opacidade 1 entre as frações a e b (com rampa e)."""
    return anim([(0, "opacity:0"), (max(a - e, 0), "opacity:0"), (a, "opacity:1"), (b, "opacity:1"),
                 (min(b + e, 1), "opacity:0"), (1, "opacity:0")], D)


def percurso(D, tp):
    """tp = [(fração, x, y)]: translada entre os pontos (velocidade constante entre marcos consecutivos)."""
    return anim([(f, "transform:translate(%spx,%spx)" % (nf(x), nf(y))) for f, x, y in tp], D)


def tempos(pts, a, b):
    """Poligonal pts percorrida com velocidade constante entre a e b -> [(fração, x, y)]."""
    L = [0.0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L.append(L[-1] + math.hypot(x1 - x0, y1 - y0))
    tot = L[-1] or 1
    return [(a + (b - a) * l / tot, x, y) for (x, y), l in zip(pts, L)]


def bola(cor, r=6):
    return (f'<circle r="{nf(r * 2.6)}" style="fill:{cor};opacity:.18"/><circle r="{nf(r * 1.6)}" style="fill:{cor};opacity:.35"/>'
            f'<circle r="{nf(r)}" style="fill:{cor}"/><circle r="{nf(r * .45)}" style="fill:#fff;opacity:.9"/>')


def pacote(D, tp, corpo=None, cor=B, r=6, fixo=None):
    """Grupo que percorre tp = [(fração, x, y)]; visível só entre o 1º e o último marco.
    Sem movimento: some (fixo=None) ou fica parado em fixo=(x, y)."""
    corpo = corpo or bola(cor, r)
    mv = percurso(D, tp)
    op = janela(D, tp[0][0], tp[-1][0])
    if fixo is None:
        return f'<g class="ao"><g class="{mv}"><g class="{op}">{corpo}</g></g></g>'
    return (f'<g class="{mv}" style="transform:translate({nf(fixo[0])}px,{nf(fixo[1])}px)">'
            f'<g class="{op}" style="opacity:1">{corpo}</g></g>')


# ------------------------------------------------------------------ desenho
def doc(w, h, titulo, desc, body, glow=("B", "P")):
    css = "".join(MOT)
    MOT.clear()
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="ti de">
<title id="ti">{E(titulo)}</title>
<desc id="de">{E(desc)}</desc>
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="§BG0§"/><stop offset=".55" stop-color="§BG1§"/><stop offset="1" stop-color="§BG2§"/></linearGradient>
<radialGradient id="g1" cx=".12" cy=".08" r=".65"><stop offset="0" stop-color="§{glow[0]}§" stop-opacity="§GLO§"/><stop offset="1" stop-color="§{glow[0]}§" stop-opacity="0"/></radialGradient>
<radialGradient id="g2" cx=".92" cy=".95" r=".6"><stop offset="0" stop-color="§{glow[1]}§" stop-opacity="§GLO§"/><stop offset="1" stop-color="§{glow[1]}§" stop-opacity="0"/></radialGradient>
<linearGradient id="tt" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="§TT0§"/><stop offset="1" stop-color="§TT1§"/></linearGradient>
<linearGradient id="flow" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="0"><stop offset="0" stop-color="§G§"/><stop offset=".5" stop-color="§B§"/><stop offset="1" stop-color="§P§"/></linearGradient>
<filter id="sh" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="5" stdDeviation="9" flood-color="#000" flood-opacity="§SHO§"/></filter>
<filter id="gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>
<marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" style="fill:§MUT§"/></marker>
<style>
.f{{font-family:{FONT}}}
.card{{fill:§CARD§;fill-opacity:§CARDO§;stroke:§CARDS§;stroke-opacity:§CARDSO§}}
.card2{{fill:§CARD2§;fill-opacity:§CARD2O§;stroke:§CARDS§;stroke-opacity:§CARDSO§}}
.chip{{fill:§FG§;fill-opacity:§CHIPO§}}
.k{{fill:§MUT§;font-size:13px;font-weight:700;letter-spacing:2px}}
.h{{fill:§INK§;font-size:17px;font-weight:700}}
.s{{fill:§SUB§;font-size:13px}}
.t{{fill:§TXT§;font-size:14px}}
.ct{{fill:§INK§;font-size:13px;font-weight:700}}
.n{{fill:#ffffff;font-size:13px;font-weight:700}}
.tt{{fill:url(#tt);font-size:40px;font-weight:800;letter-spacing:-1px}}
.trk{{fill:§FG§;fill-opacity:.07}}
.grid{{stroke:§FG§;stroke-opacity:.10}}
.zone{{fill-opacity:.05;stroke-width:1.6;stroke-dasharray:10 7}}
.dash{{stroke-dasharray:6 8}}
.dashs{{stroke-dasharray:3 9}}
.ao{{display:none}}
@media (prefers-reduced-motion:no-preference){{
.ao{{display:inline}}
.so{{display:none}}
.dash{{animation:dsh 1.6s linear infinite}}
.dashs{{animation:dsh 2.4s linear infinite}}
@keyframes dsh{{to{{stroke-dashoffset:-28}}}}
.pulse{{animation:pul 2.4s ease-in-out infinite}}
@keyframes pul{{0%,100%{{opacity:.4}}50%{{opacity:1}}}}
{css}
}}
</style>
</defs>
<rect width="{w}" height="{h}" rx="28" style="fill:url(#bg)"/><rect width="{w}" height="{h}" rx="28" style="fill:url(#g1)"/><rect width="{w}" height="{h}" rx="28" style="fill:url(#g2)"/>
<g class="f">
{body}
</g>
</svg>
'''


def txt(x, y, s, cls="t", size=None, fill=None, w=None, anchor=None, maxw=None, ls=None, raw=False, extra="",
        onde=""):
    st = []
    if fill:
        st.append("fill:%s" % fill)
    if size:
        st.append("font-size:%spx" % nf(size))
    if w:
        st.append("font-weight:%s" % w)
    if ls is not None:
        st.append("letter-spacing:%spx" % nf(ls))
    if maxw:
        s0, b0, l0 = CLS.get(cls, (14, False, 0.0))
        z = size or s0
        bold = (int(w) >= 600) if w else b0
        largura = tw(plano(s) if raw else s, z, bold, l0 if ls is None else ls)
        if largura > maxw:
            AVISOS.append("%s: «%s» mede %.0f px e cabe %.0f" % (onde or "?", plano(s) if raw else s, largura, maxw))
    a = ' text-anchor="%s"' % anchor if anchor else ""
    sty = ' style="%s"' % ";".join(st) if st else ""
    return '<text x="%s" y="%s" class="%s"%s%s%s>%s</text>' % (nf(x), nf(y), cls, a, sty, extra, s if raw else E(s))


def largura(s, cls="t", size=None, w=None):
    s0, b0, l0 = CLS.get(cls, (14, False, 0.0))
    return tw(s, size or s0, (int(w) >= 600) if w else b0, l0)


def head(x, y, kicker, title, size=38):
    return (txt(x, y, kicker, "k", maxw=1100, onde="kicker")
            + txt(x - 2, y + size + 8, title, "tt", size=size, maxw=1100, onde="título"))


def card(x, y, w, h, cls="card", r=18, extra=""):
    return '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" class="%s"%s/>' % (nf(x), nf(y), nf(w), nf(h), r, cls, extra)


def cardsh(x, y, w, h, r=18, cls="card"):
    return '<g filter="url(#sh)">%s</g>' % card(x, y, w, h, cls, r)


def dot(x, y, cor, r=7, cls=""):
    c = ' class="%s"' % cls if cls else ""
    return '<circle cx="%s" cy="%s" r="%s" style="fill:%s"%s/>' % (nf(x), nf(y), nf(r), cor, c)


def chip(x, y, s, cor=None, h=30, size=13, fill_txt=None, pulse=True, onde="chip"):
    w = largura(s, "ct", size) + (40 if cor else 28)
    d = dot(x + 16, y + h / 2, cor, 5, "pulse" if pulse else "") if cor else ""
    return card(x, y, w, h, "chip", h / 2) + d + txt(x + (28 if cor else 14), y + h / 2 + size * .36, s, "ct", size=size,
                                                    fill=fill_txt), w


def img(x, y, w, h, key):
    return '<image x="%s" y="%s" width="%s" height="%s" href="%s" xlink:href="%s" preserveAspectRatio="xMidYMid meet"/>' % (
        nf(x), nf(y), nf(w), nf(h), BR[key], BR[key])


def anel(D, x, y, w, h, cor, em, r=18, larg=0.03):
    """Contorno que acende quando algo passa (só com movimento)."""
    return (f'<g class="ao"><rect x="{nf(x - 3)}" y="{nf(y - 3)}" width="{nf(w + 6)}" height="{nf(h + 6)}" rx="{r + 3}" '
            f'class="{lampejo(D, em, larg)}" style="fill:none;stroke:{cor};stroke-width:2.4;opacity:0"/>'
            f'<rect x="{nf(x)}" y="{nf(y)}" width="{nf(w)}" height="{nf(h)}" rx="{r}" class="{lampejo(D, em, larg, .16)}" '
            f'style="fill:{cor};opacity:0"/></g>')


def linha(pts, cor="url(#flow)", w=2.2, cls="dash", seta=True, op=.85, extra=""):
    d = "M%s %s " % (nf(pts[0][0]), nf(pts[0][1])) + " ".join("L%s %s" % (nf(x), nf(y)) for x, y in pts[1:])
    m = ' marker-end="url(#ar)"' if seta else ""
    c = ' class="%s"' % cls if cls else ""
    return f'<path d="{d}"{c}{m} style="fill:none;stroke:{cor};stroke-width:{w};opacity:{op}"{extra}/>'


def save(nome, svg):
    while True:  # dois atributos iguais no mesmo elemento quebram o XML: junta
        novo = re.sub(r'(<[^<>]*?)\sclass="([^"]*)"([^<>]*?)\sclass="([^"]*)"', r'\1 class="\2 \4"\3', svg)
        novo = re.sub(r'(<[^<>]*?)\sstyle="([^"]*)"([^<>]*?)\sstyle="([^"]*)"', r'\1 style="\2;\4"\3', novo)
        if novo == svg:
            break
        svg = novo
    for proibido in ("<script", "foreignObject", "<animate", "<set ", ":hover", "@import", "—", "–", "url(http"):
        if proibido in svg:
            raise SystemExit("%s: contém %s" % (nome, proibido))
    for tema, suf in (("escuro", ""), ("claro", "-claro")):
        s = svg
        for k, v in PAL[tema].items():
            s = s.replace("§%s§" % k, v)
        if re.search(r"§[A-Z0-9]+§", s):
            raise SystemExit("%s: token sem cor: %s" % (nome, re.findall(r"§[A-Z0-9]+§", s)[:3]))
        try:
            xml.dom.minidom.parseString(s.encode("utf-8"))
        except Exception as e:
            (OUT / ("ERRO_" + nome + suf + ".svg")).write_text(s, encoding="utf-8")
            raise SystemExit("%s%s: XML inválido: %s" % (nome, suf, e))
        arq = OUT / ("%s%s.svg" % (nome, suf))
        arq.write_text(s, encoding="utf-8")
        kb = len(s.encode("utf-8")) / 1024
        print("%-26s %6.1f KB%s" % (arq.name, kb, "  ACIMA DE 120 KB" if kb > 120 else ""))


# ================================================================== 1. hero: a capa viva
def hero():
    D = 12.0
    b = [img(56, 44, 54, 72, "DF"), img(118, 44, 54, 72, "AGR"), img(180, 44, 54, 72, "AGSP")]
    b.append(txt(254, 68, "DIRETORIA DE FABRICAÇÃO · 3 OMDS · 6 UG · EXÉRCITO BRASILEIRO", "k", maxw=890, onde="hero"))
    b.append(txt(250, 124, "Painel GOF-DF", "tt", size=56, maxw=560, onde="hero"))
    st = "no ar desde 26/11/2026"
    wst = largura(st, "ct") + 46
    b.append(card(1144 - wst, 90, wst, 34, "chip", 17) + dot(1144 - wst + 20, 107, G, 6, "pulse")
             + f'<circle cx="{nf(1144 - wst + 20)}" cy="107" r="10" class="ao {suave(2.4, [(0, .7), (.7, 0), (1, 0)])}" style="fill:none;stroke:{G};stroke-width:2;opacity:0"/>'
             + txt(1144 - wst + 34, 112, st, "ct"))
    b.append(txt(56, 172, "Encerramento do exercício de 2026 da DF, do AGR e do AGSP: crédito em tela, liquidação, restos",
                 "t", size=18, maxw=1090, onde="hero"))
    b.append(txt(56, 199, 'a pagar, avisos e contratos, do Tesouro Gerencial e do Contratos.gov.br, '
                 f'<tspan style="fill:{G};font-weight:700">na nuvem e sem pessoa na rotina diária</tspan>.', "t", size=18,
                 raw=True, maxw=1090, onde="hero"))
    etapas = [("Tesouro Gerencial", G, "assinaturas do TG", "e-mail antes das 06h"),
              ("Ponte TG DF", TE, "Apps Script · 06h e 11h", "mascara o CPF"),
              ("Drive privado", GR, "pasta da ponte", "lida só com Leitor"),
              ("Montagem", B, "GitHub Actions", "config + 7 portões"),
              ("Página pública", P, "GitHub Pages", "claro, escuro e celular")]
    W, Y, H, trilho = 206, 292, 120, 260
    xs = [56 + i * 222 for i in range(5)]
    cx = [x + W / 2 for x in xs]
    chega = [.04, .20, .34, .48, .76]
    b.append(f'<path d="M{nf(cx[0])} {trilho} H{nf(cx[4])}" class="dash" style="stroke:url(#flow);stroke-width:3;opacity:.85"/>')
    for i, ((t, cor, s1, s2), x) in enumerate(zip(etapas, xs)):
        b.append(f'<path d="M{nf(cx[i])} {trilho} V{Y}" style="stroke:{cor};stroke-opacity:.55;stroke-width:2"/>')
        b.append(cardsh(x, Y, W, H) + anel(D, x, Y, W, H, cor, [chega[i]]))
        b.append(dot(cx[i], trilho, cor, 6) + dot(x + 24, Y + 28, cor, 7, "pulse") + txt(x + 38, Y + 34, t, "h", size=15, maxw=W - 46, onde="hero nó")
                 + txt(x + 20, Y + 62, s1, "s", maxw=W - 32, onde="hero nó") + txt(x + 20, Y + 82, s2, "s", maxw=W - 32, onde="hero nó"))
    # portões da montagem acendem um a um enquanto o pacote espera
    x4 = xs[3]
    for k in range(8):
        gx = x4 + 26 + k * 20
        tk = .50 + k * .03
        b.append(f'<circle cx="{nf(gx)}" cy="{Y + 102}" r="5.5" style="fill:{FG};opacity:.15"/>'
                 f'<circle cx="{nf(gx)}" cy="{Y + 102}" r="5.5" class="{degraus(D, [(0, 0), (tk, 1), (.96, 0)])}" style="fill:{G};opacity:1"/>')
    # página no ar
    x5 = xs[4]
    b.append(f'<g class="{degraus(D, [(0, 0), (chega[4], 1), (.96, 0)])}" style="opacity:1">'
             + card(x5 + 20, Y + 94, 128, 20, "chip", 10) + dot(x5 + 32, Y + 104, G, 4)
             + txt(x5 + 42, Y + 108.5, "06h17 · no ar", "ct", size=11.5, fill=G, maxw=100, onde="hero") + '</g>')

    def pilula(texto, cor, w):
        return (f'<rect x="{nf(-w / 2)}" y="-15" width="{nf(w)}" height="30" rx="15" style="fill:{PANEL};stroke:{cor};stroke-width:1.6"/>'
                f'<circle cx="{nf(-w / 2 + 16)}" cy="0" r="5" style="fill:{cor}"/>'
                + txt(-w / 2 + 28, 4.5, texto, "ct", size=12.5))
    wv, wg = largura("CSV · CPF inteiro", "ct", 12.5) + 44, largura("CPF ***.ddd.ddd-**", "ct", 12.5) + 44
    verm = f'<g class="{degraus(D, [(0, 1), (chega[1], 0)])}">{pilula("CSV · CPF inteiro", R, wv)}</g>'
    verde = f'<g class="{degraus(D, [(0, 0), (chega[1], 1)])}" style="opacity:0">{pilula("CPF ***.ddd.ddd-**", G, wg)}</g>'
    tp = [(chega[0], cx[0], trilho), (chega[1], cx[1], trilho), (chega[2], cx[2], trilho), (chega[3], cx[3], trilho),
          (.64, cx[3], trilho), (chega[4], cx[4], trilho), (.9, cx[4], trilho)]
    b.append(pacote(D, tp, verm + verde))
    # parado: as duas pílulas no trilho, antes e depois da ponte
    b.append(f'<g class="so" transform="translate({nf((cx[0] + cx[1]) / 2)},{trilho})">{pilula("CSV · CPF inteiro", R, wv)}</g>')
    b.append(f'<g class="so" transform="translate({nf((cx[3] + cx[4]) / 2)},{trilho})">{pilula("CPF ***.ddd.ddd-**", G, wg)}</g>')
    n_ct = sum(len(o["contratos"]) for o in CT["por_omds"])
    x = 56
    for s, cor in (("8 grupos de avisos", O), ("%d contratos, prazo e fiscais" % n_ct, TE), ("CPF sempre mascarado", G),
                   ("página por volta de 06h17", B)):
        c, w = chip(x, 434, s, cor)
        b.append(c)
        x += w + 10
    if x - 10 > 1146:
        AVISOS.append("hero: chips passam da borda (%.0f)" % x)
    save("hero", doc(1200, 488, "Painel GOF-DF: do Tesouro Gerencial à página pública, a cada carga, na nuvem",
                     "O CSV do Tesouro Gerencial chega com CPF inteiro, a ponte mascara o CPF, o Drive privado guarda os "
                     "arquivos, a montagem no GitHub Actions passa pelo config e pelos sete portões e a página pública sai "
                     "por volta de 06h17 nos dias de carga.", "".join(b), glow=("R", "B")))


# ================================================================== 2. cadeia: da fonte à tela, em três ambientes
def no(D, x, y, w, h, cor, titulo, linhas, em=(), tam=15, ts=12, onde="nó", cor_anel=None):
    s = cardsh(x, y, w, h, 14) + f'<rect x="{nf(x)}" y="{nf(y + 12)}" width="4" height="{nf(h - 24)}" rx="2" style="fill:{cor}"/>'
    if em:
        s += anel(D, x, y, w, h, cor_anel or cor, em, 14)
    s += txt(x + 16, y + 26, titulo, "h", size=tam, maxw=w - 26, onde=onde)
    for i, l in enumerate(linhas):
        s += txt(x + 16, y + 46 + i * (ts + 5), l, "s", size=ts, maxw=w - 26, onde=onde)
    return s


def portinha(D, cx, cy, n, cor, acende=(), r=10):
    """Círculo numerado de portão; acende em verde nos instantes `acende` (só com movimento)."""
    s = dot(cx, cy, cor, r) + txt(cx, cy + 4.5, n, "n", size=12, anchor="middle")
    for t in acende:
        s += (f'<g class="ao"><g class="{degraus(D, [(0, 0), (t, 1), (min(t + .3, .985), 0)])}" style="opacity:0">'
              + dot(cx, cy, G, r + 1) + txt(cx, cy + 4.5, n, "n", size=12, anchor="middle") + '</g></g>')
    return s


def rotulo_zona(x, y, linhas, cor):
    return "".join(txt(x, y + i * 16, l, "k", size=11, ls=1.2, fill=cor, maxw=140, onde="zona") for i, l in enumerate(linhas))


def cadeia():
    D = 16.0
    b = [head(40, 56, "COMO FUNCIONA · DA FONTE À TELA, SEM PESSOA NA ROTINA DIÁRIA", "Três ambientes, uma cadeia")]
    for y, h, cor in ((126, 136, TE), (300, 306, B), (632, 112, P)):
        b.append(f'<rect x="262" y="{y}" width="896" height="{h}" rx="20" class="zone" style="fill:{cor};stroke:{cor};stroke-opacity:.55"/>')
    b.append(rotulo_zona(280, 150, ["CONTA GOOGLE", "DO RESPONSÁVEL", "PRIVADO"], TE))
    b.append(rotulo_zona(280, 556, ["GITHUB ACTIONS", "MÁQUINA NOVA A", "CADA MONTAGEM"], B))
    b.append(rotulo_zona(280, 672, ["PÚBLICO", "PÁGINA E", "REPOSITÓRIO"], P))
    b.append(txt(40, 134, "FONTES EXTERNAS", "k", size=11, ls=1.2, fill=MUT))
    ciclo = [0.0, 0.5]
    T = lambda f: [c + f for c in ciclo]  # noqa: E731
    # nós
    b.append(no(D, 40, 150, 210, 92, G, "Tesouro Gerencial", ["assinaturas do TG", "CSV por e-mail"], T(.012)))
    b.append(no(D, 40, 424, 214, 62, TE, "Contratos.gov.br", ["API pública, sem chave"], T(.19)))
    b.append(no(D, 40, 498, 214, 62, GR, "Portal da Transparência", ["reserva do B1"], T(.19), tam=13.5))
    b.append(no(D, 430, 148, 160, 96, MUT, "Gmail", ["assinaturas do TG", "antes das 06h"], T(.045)))
    b.append(no(D, 612, 148, 224, 106, TE, "Ponte TG DF", ["Apps Script · 06h e 11h", "mascara o CPF", "B1 sem favorecido"], T(.08)))
    b.append(no(D, 868, 148, 270, 96, MUT, "Drive privado", ["PONTE_TG_SEM_PESSOA_DF", "15 dias e vai à lixeira"], T(.115)))
    b.append(no(D, 430, 346, 170, 96, B, "Portões 7, 2 e 1", [], T(.14)))
    b.append(txt(446, 426, "zizmor · ruff · pytest", "s", size=11.5, maxw=140, onde="S1"))
    for i, n in enumerate("721"):
        b.append(portinha(D, 460 + i * 30, 392, n, B, T(.15 + i * .018)))
    b.append(cardsh(622, 318, 250, 270, 16) + txt(638, 342, "Coleta das fontes", "h", size=15))
    subs = [(350, G, "Leitura do Drive", "conta de serviço (Leitor)"),
            (424, TE, "Contratos.gov.br", "passo próprio, sem chave"),
            (498, GR, "Portal", "reserva do B1, com chave")]
    for y, cor, t, s1 in subs:
        b.append(card(636, y, 222, 62, "card2", 12) + f'<rect x="636" y="{y + 12}" width="3" height="38" rx="1.5" style="fill:{cor}"/>'
                 + anel(D, 636, y, 222, 62, cor, T(.25), 12) + txt(650, y + 25, t, "ct", size=13.5, maxw=200, onde="coleta")
                 + txt(650, y + 45, s1, "s", size=12, maxw=200, onde="coleta"))
    # 2ª volta: o Contratos.gov.br falha e só esse bloco fica com o arquivo anterior
    b.append(f'<g class="ao"><g class="{degraus(D, [(0, 0), (.75, 1), (.97, 0)])}" style="opacity:0">'
             f'<rect x="636" y="424" width="222" height="62" rx="12" style="fill:{PANEL};stroke:{R};stroke-width:2"/>'
             + txt(650, 449, "Contratos.gov.br falhou", "ct", size=13.5, fill=R, maxw=200, onde="falha")
             + txt(650, 469, "fica o arquivo anterior", "s", size=12, fill=O, maxw=200, onde="falha") + '</g></g>')
    b.append(no(D, 894, 330, 246, 120, P, "Monta e confere", ["0 config · 3 recálculo", "4 JSON e hash · 5 dado pessoal"], T(.29), ts=11.5))
    for i, n in enumerate("0345"):
        b.append(portinha(D, 922 + i * 30, 424, n, P, T(.30 + i * .016), r=9.5))
    b.append(no(D, 894, 474, 122, 96, P, "Portão 6", ["navegador", "390 e 1280 px"], T(.37), ts=11.5))
    b.append(no(D, 1030, 474, 110, 96, G, "Publica", ["só com tudo", "verde"], T(.40), ts=11.5))
    b.append(no(D, 430, 652, 230, 74, MUT, "Histórico no git", ["dados/painel/<data>/", "com SHA256SUMS"], T(.41), ts=11.5))
    b.append(no(D, 680, 652, 190, 74, P, "Página", ["index.html e dados.json"], T(.44), ts=11.5))
    b.append(no(D, 894, 652, 246, 74, GR, "Quem consulta", ["no celular ou no computador"], T(.47), ts=11.5))
    # ligações
    lig = [[(250, 196), (430, 196)], [(590, 196), (612, 196)], [(836, 196), (868, 196)],
           [(900, 244), (900, 292), (747, 292), (747, 350)],
           [(254, 455), (636, 455)], [(254, 529), (636, 529)],
           [(600, 394), (622, 394)], [(872, 390), (894, 390)], [(955, 450), (955, 474)], [(1016, 522), (1030, 522)],
           [(955, 570), (955, 598), (545, 598), (545, 652)], [(1085, 570), (1085, 618), (775, 618), (775, 652)],
           [(870, 689), (894, 689)]]
    for pts in lig:
        b.append(linha(pts))
    # disparo da ponte para a montagem
    dsp = [(650, 254), (650, 282), (515, 282), (515, 346)]
    b.append(linha(dsp, O, 2.4, cls="", seta=True, op=.9, extra=' stroke-dasharray="5 5"'))
    d = "M650 254 V282 H515 V346"
    b.append(f'<g class="ao"><path d="{d}" class="{lampejo(D, T(.125), .03)}" style="fill:none;stroke:{O};stroke-width:7;opacity:0" filter="url(#gl)"/></g>')
    wd = largura("disparo csv-chegou", "ct", 11.5) + 22
    b.append(card(582 - wd / 2, 271, wd, 22, "chip", 11) + f'<rect x="{nf(582 - wd / 2)}" y="271" width="{nf(wd)}" height="22" rx="11" style="fill:{PANEL};opacity:.85"/>'
             + txt(582, 286, "disparo csv-chegou", "ct", size=11.5, fill=O, anchor="middle"))
    # pacotes, nas duas voltas
    for c0 in ciclo:
        f = lambda t: c0 + t  # noqa: E731
        b.append(pacote(D, tempos([(145, 196), (510, 196), (724, 196)], f(.012), f(.08)), cor=R, r=5.5))
        b.append(pacote(D, tempos([(724, 196), (1003, 196)], f(.08), f(.115)), cor=G, r=5.5))
        b.append(pacote(D, tempos([(900, 244), (900, 292), (747, 292), (747, 381)], f(.19), f(.25)), cor=G, r=5))
        b.append(pacote(D, tempos([(250, 455), (636, 455)], f(.19), f(.25)), cor=TE if c0 == 0 else R, r=5))
        b.append(pacote(D, tempos([(250, 529), (636, 529)], f(.19), f(.25)), cor=GR, r=5))
        b.append(pacote(D, tempos([(858, 390), (1017, 390)], f(.26), f(.29)), cor=G, r=5))
        b.append(pacote(D, tempos([(955, 450), (955, 522)], f(.35), f(.37)), cor=G, r=5))
        b.append(pacote(D, tempos([(1016, 522), (1085, 522)], f(.38), f(.40)), cor=G, r=5))
        b.append(pacote(D, tempos([(955, 570), (955, 598), (545, 598), (545, 689)], f(.37), f(.41)), cor=G, r=4.5))
        b.append(pacote(D, tempos([(1085, 570), (1085, 618), (775, 618), (775, 689)], f(.40), f(.44)), cor=G, r=5))
        b.append(pacote(D, tempos([(870, 689), (1017, 689)], f(.44), f(.47)), cor=G, r=4.5))
    # legenda
    b.append(dot(48, 772, R, 5) + txt(60, 777, "o CSV como chega do TG, com CPF inteiro", "s", size=12.5)
             + dot(340, 772, G, 5) + txt(352, 777, "CPF mascarado pela ponte", "s", size=12.5)
             + dot(540, 772, O, 5) + txt(552, 777, "a ponte aciona a montagem assim que grava arquivo novo", "s", size=12.5, maxw=600))
    b.append(txt(40, 800, "Na segunda volta da animação, o Contratos.gov.br falha: só o bloco de contratos fica com o arquivo anterior e o resto",
                 "s", size=12.5, maxw=1120, onde="cadeia legenda"))
    b.append(txt(40, 818, "sai atualizado. Se um portão reprova, nada é publicado e a página anterior continua no ar, com a data dela.",
                 "s", size=12.5, maxw=1120, onde="cadeia legenda"))
    save("cadeia", doc(1200, 842, "Como funciona: a cadeia do painel da DF em três ambientes, da fonte à tela",
                       "O CSV do Tesouro Gerencial chega ao Gmail, a ponte mascara o CPF e grava no Drive privado e aciona a "
                       "montagem no GitHub Actions. A montagem roda os portões 7, 2 e 1, coleta o Drive pela conta de serviço "
                       "e, em passos próprios, o Contratos.gov.br e o Portal da Transparência; depois monta, roda os portões "
                       "0, 3, 4, 5 e 6 e só então publica a página e grava o histórico.", "".join(b)))


# ================================================================== 3. omds: as três OMDS, cada uma com duas UG
def sem_dias(rot):
    return re.sub(r"\s+há \d+ dias?$", "", str(rot or ""))


def omds():
    D = 12.0
    rg, lq, b1 = DJ["regua"], DJ["liquidacao"], {x["omds"]: x for x in DJ["b1"]["omds"]}
    data = dbr(rg["data_dado"])
    b = [head(40, 56, "AS TRÊS OMDS · DUAS UG CADA · DADOS DO TG ATÉ " + data, "DF, AGR e AGSP, lado a lado")]
    Y0, CW = 128, 360
    for i, o in enumerate(ORDEM):
        x = 40 + i * 380
        cfg = OM["omds"][i]
        g, l, e = rg["por_omds"][o], lq["por_omds"][o], b1[o]
        b.append(cardsh(x, Y0, CW, 664, 22))
        b.append(img(x + 18, Y0 + 16, 48, 64, o) + txt(x + 80, Y0 + 50, o, "h", size=28, w="800")
                 + txt(x + 80, Y0 + 72, NOME_OMDS[o], "s", size=13, maxw=CW - 96, onde="omds nome"))
        es = g.get("estado") or {}
        cor_es = COR.get(es.get("cor", ""), TXT)
        rot = "Crédito em tela: " + sem_dias(es.get("rotulo"))
        wr = largura(rot, "ct", 12) + 34
        b.append(card(x + 18, Y0 + 92, wr, 24, "chip", 12) + dot(x + 32, Y0 + 104, cor_es, 5, "pulse")
                 + txt(x + 42, Y0 + 108.5, rot, "ct", size=12, fill=cor_es, maxw=CW - 70, onde="omds estado"))
        for j, u in enumerate((cfg["ug160"], cfg["ug167"])):
            by = Y0 + 132 + j * 230
            gu, lu = g["por_ug"].get(u, {}), l["por_ug"].get(u, {})
            b.append(card(x + 12, by, CW - 24, 220, "card2", 14))
            b.append(txt(x + 26, by + 26, "UG", "s", size=13) + txt(x + 50, by + 26, u, "h", size=16))
            if u == cfg["uasg"]:
                b.append(card(x + 136, by + 11, 58, 20, "chip", 10) + txt(x + 165, by + 25, "UASG", "ct", size=11, anchor="middle", fill=SUB))
            # varredura: uma faixa clara passa pelas linhas quando elas acendem
            t0 = .05 + j * .17 + i * .025
            b.append(f'<g class="ao"><g class="{percurso(D, [(t0 - .01, 0, 0), (t0 + .15, 0, 150), (1, 0, 150)])}">'
                     f'<rect x="{x + 14}" y="{by + 34}" width="{CW - 28}" height="28" rx="8" class="{janela(D, t0, t0 + .14)}" '
                     f'style="fill:{FG};fill-opacity:.07;opacity:0"/></g></g>')
            ny = by + 52
            linhas = []
            cor_tela = COR.get((gu.get("estado") or {}).get("cor", ""), TXT)
            tela = gu.get("em_tela") or 0
            linhas.append(("Crédito em tela", rs(tela) if tela > 0.005 else "R$ 0,00", cor_tela, None, None, 26))
            nne = e["ne160"] if u.startswith("160") else e["ne167"]
            linhas.append(("Empenhado", mi(lu.get("empenhado") or 0), INK,
                           "%s NE · %s do recebido" % (brl(nne, 0), pc(gu.get("pct_empenhado") or 0)), SUB, 40))
            linhas.append(("Liquidado", pc(lu.get("pct_liquidado") or 0), INK, mi(lu.get("liquidado") or 0), SUB, 50))
            m60 = lu.get("mais60_valor") or 0
            linhas.append(("A liquidar", mi(lu.get("a_liquidar") or 0), INK,
                           ("%s há +60 dias · %d NE" % (mi(m60), lu.get("mais60_ne") or 0)) if m60 > 0.005 else None, O, 40))
            rp = gu.get("rpnp_a_liquidar") or 0
            linhas.append(("Restos a pagar", mi(rp) if rp > 0.005 else "sem restos a pagar", INK if rp > 0.005 else SUB, None, None, 26))
            for k, (rot, val, cv, sub, cs, alt) in enumerate(linhas):
                tk = t0 + k * .028
                op = f'class="{degraus(D, [(0, .14), (tk, 1), (.95, .14)])}"'
                b.append(f'<g {op}>' + txt(x + 26, ny, rot, "s", size=13)
                         + txt(x + CW - 26, ny, val, "ct", size=14, fill=cv, anchor="end", maxw=200, onde="omds valor"))
                if sub:
                    b.append(txt(x + CW - 26, ny + 16, sub, "s", size=11.5, fill=cs, anchor="end", maxw=CW - 52, onde="omds sub"))
                b.append('</g>')
                if rot == "Liquidado":
                    pl = min(100.0, lu.get("pct_liquidado") or 0)
                    wx = (CW - 52) * pl / 100
                    b.append(f'<rect x="{x + 26}" y="{ny + 24}" width="{CW - 52}" height="7" rx="3.5" class="trk"/>')
                    gr = anim([(0, "transform:scaleX(0)"), (tk, "transform:scaleX(0)"), (tk + .08, "transform:scaleX(1)"),
                               (.95, "transform:scaleX(1)"), (.97, "transform:scaleX(0)")], D, "ease-out")
                    b.append(f'<rect x="{x + 26}" y="{ny + 24}" width="{nf(max(wx, 3))}" height="7" rx="3.5" class="{gr}" '
                             f'style="fill:{G};transform-origin:{x + 26}px {ny + 27}px"/>')
                ny += alt
        # avisos do encerramento
        av = DJ["avisos"]["por_omds"].get(o, [])
        urg = sum(1 for a in av if a["cor"] in ("red", "orange"))
        inf = len(av) - urg
        ay = Y0 + 596
        ta = .44 + i * .03
        b.append(card(x + 12, ay, CW - 24, 56, "card2", 14) + anel(D, x + 12, ay, CW - 24, 56, O, [ta], 14))
        b.append(txt(x + 26, ay + 22, "Avisos do encerramento", "ct", size=13.5))
        cab = f'class="{degraus(D, [(0, .14), (ta, 1), (.95, .14)])}"'
        b.append(f'<g {cab}>' + dot(x + 32, ay + 40, R if any(a["cor"] == "red" for a in av) else O, 5)
                 + txt(x + 42, ay + 44.5, "%d urgentes" % urg, "ct", size=12.5)
                 + dot(x + 140, ay + 40, B, 5) + txt(x + 150, ay + 44.5, "%d informativos" % inf, "ct", size=12.5)
                 + txt(x + CW - 26, ay + 22, "abre com um toque", "s", size=11.5, anchor="end") + '</g>')
    b.append(txt(40, 824, "Cor do crédito em tela pelo estado da Portaria 399 (vermelho fora da Portaria, verde com a tela zerada). "
                          "Empenhado e liquidado: contas 6229201xx.", "s", size=12.5, maxw=1120, onde="omds rodapé"))
    b.append(txt(40, 844, "Restos a pagar: item 43 da régua. Urgentes são os avisos vermelhos e laranja; informativos, os azuis e cinza. "
                          "Valores do dados.json publicado.", "s", size=12.5, maxw=1120, onde="omds rodapé"))
    save("omds", doc(1200, 866, "As três OMDS da DF e as suas seis UG, com os números do cartão",
                     "DF, AGR e AGSP com os brasões. Em cada UG, as linhas do cartão se preenchem em sequência: crédito em "
                     "tela, empenhado com o número de NE e o percentual do crédito recebido, liquidado com a barra, a liquidar "
                     "com o que está parado há mais de 60 dias e restos a pagar. Embaixo, a caixa de avisos com o número de "
                     "urgentes e de informativos. Dados do TG até " + data + ".", "".join(b), glow=("R", "TE")))


# ================================================================== 4. dinheiro: o caminho do crédito, por OMDS
def dinheiro():
    D = 14.0
    rg = DJ["regua"]
    data = dbr(rg["data_dado"])
    V = {}
    for o in ORDEM:
        g = rg["por_omds"][o]
        V[o] = dict(rec=g["provisao"], emp=g["empenhado"], tela=g["em_tela"], liq=g["liquidado"], alq=g["a_liquidar"],
                    pago=g["liquidado"] - g["liquidado_a_pagar"], apag=g["liquidado_a_pagar"], rp=g["rpnp_a_liquidar"])
    tot = {k: sum(V[o][k] for o in ORDEM) for k in V[ORDEM[0]]}
    b = [head(40, 56, "O CAMINHO DO DINHEIRO · AGREGADOS PÚBLICOS DO TG ATÉ " + data, "Do crédito recebido ao pago, por OMDS")]
    top, Hs, nw = 204, 330, 14
    k = Hs / tot["rec"]
    X = [150, 390, 630, 870, 1110]
    MIN = 2.0

    def alt(v):
        return max(v * k, MIN)
    # posições: c0 (OMDS, com vãos de 10), c1 recebido, c2 empenhado + em tela, c3 liquidado + a liquidar, c4 pago + a pagar
    pos = {}
    y = top
    for o in ORDEM:
        pos[("c0", o)] = y
        y += alt(V[o]["rec"]) + 10
    yy = {"rec": top, "emp": top, "liq": top, "pago": top}
    yy["tela"] = top + tot["emp"] * k + 34
    yy["alq"] = top + alt(tot["liq"]) + 26
    yy["apag"] = top + alt(tot["pago"]) + 70
    t_col = [.03, .10, .22, .34, .46]

    def fita(x1, a1, b1, x2, a2, b2, cor, t, dim=1.0):
        xm = (x1 + x2) / 2
        d = (f"M{nf(x1)} {nf(a1)} C{nf(xm)} {nf(a1)},{nf(xm)} {nf(a2)},{nf(x2)} {nf(a2)} "
             f"L{nf(x2)} {nf(b2)} C{nf(xm)} {nf(b2)},{nf(xm)} {nf(b1)},{nf(x1)} {nf(b1)} Z")
        c = degraus(D, [(0, .0), (t, .5 * dim), (.95, 0)])
        s = f'<path d="{d}" class="{c}" style="fill:{cor};opacity:{nf(.5 * dim)}"/>'
        m1, m2 = (a1 + b1) / 2, (a2 + b2) / 2
        dm = f"M{nf(x1)} {nf(m1)} C{nf(xm)} {nf(m1)},{nf(xm)} {nf(m2)},{nf(x2)} {nf(m2)}"
        sw = max(1.6, min(4.0, (b1 - a1) * .45))
        fl = anim([(0, "stroke-dashoffset:0"), (1, "stroke-dashoffset:-28")], 1.4)
        jan = degraus(D, [(0, 0), (t + .02, .85), (.95, 0)])
        s += (f'<g class="ao"><g class="{jan}" style="opacity:0"><path d="{dm}" class="{fl}" style="fill:none;stroke:{FG};'
              f'stroke-width:{nf(sw)};stroke-linecap:round;stroke-dasharray:.1 13.9"/></g></g>')
        return s
    cursor = {"rec": top, "emp": top, "tela": yy["tela"], "liq": top, "alq": yy["alq"], "pago": top, "apag": yy["apag"]}
    fitas = []
    for o in ORDEM:
        v, cor = V[o], COR_OMDS[o]
        # c0 -> recebido
        a0 = pos[("c0", o)]
        h0 = alt(v["rec"])
        r1 = cursor["rec"]
        fitas.append(fita(X[0] + nw, a0, a0 + h0, X[1], r1, r1 + v["rec"] * k, cor, t_col[0] + .04))
        cursor["rec"] += v["rec"] * k
        # recebido -> empenhado e em tela
        e1 = cursor["emp"]
        fitas.append(fita(X[1] + nw, r1, r1 + v["emp"] * k, X[2], e1, e1 + v["emp"] * k, cor, t_col[1] + .04))
        cursor["emp"] += v["emp"] * k
        tl = cursor["tela"]
        ht = max(v["tela"] * k, 1.2)
        fitas.append(fita(X[1] + nw, r1 + v["emp"] * k, r1 + v["emp"] * k + ht, X[2], tl, tl + ht, cor, t_col[1] + .06, 1.4))
        cursor["tela"] += ht
        # empenhado -> liquidado e a liquidar
        l1 = cursor["liq"]
        fitas.append(fita(X[2] + nw, e1, e1 + v["liq"] * k, X[3], l1, l1 + v["liq"] * k, cor, t_col[2] + .04))
        cursor["liq"] += v["liq"] * k
        q1 = cursor["alq"]
        fitas.append(fita(X[2] + nw, e1 + v["liq"] * k, e1 + v["emp"] * k, X[3], q1, q1 + v["alq"] * k, cor, t_col[2] + .06))
        cursor["alq"] += v["alq"] * k
        # liquidado -> pago e a pagar
        p1 = cursor["pago"]
        fitas.append(fita(X[3] + nw, l1, l1 + v["pago"] * k, X[4], p1, p1 + v["pago"] * k, cor, t_col[3] + .04))
        cursor["pago"] += v["pago"] * k
        ap = cursor["apag"]
        ha = max(v["apag"] * k, 1.2)
        fitas.append(fita(X[3] + nw, l1 + v["pago"] * k, l1 + v["pago"] * k + ha, X[4], ap, ap + ha, cor, t_col[3] + .06, 1.4))
        cursor["apag"] += ha
    b.extend(fitas)

    def nodo(x, y, h, cor, t):
        gr = anim([(0, "transform:scaleY(0)"), (t, "transform:scaleY(0)"), (t + .05, "transform:scaleY(1)"),
                   (.95, "transform:scaleY(1)"), (.97, "transform:scaleY(0)")], D, "ease-out")
        return (f'<rect x="{nf(x)}" y="{nf(y)}" width="{nw}" height="{nf(max(h, MIN))}" rx="3" class="{gr}" '
                f'style="fill:{cor};transform-origin:{nf(x)}px {nf(y)}px"/>')
    for o in ORDEM:
        a0 = pos[("c0", o)]
        b.append(nodo(X[0], a0, alt(V[o]["rec"]), COR_OMDS[o], t_col[0]))
        b.append(txt(X[0] - 10, a0 + min(alt(V[o]["rec"]) / 2, 40) + 5, o, "h", size=16, anchor="end")
                 + txt(X[0] - 10, a0 + min(alt(V[o]["rec"]) / 2, 40) + 23, mi(V[o]["rec"]), "s", size=12, anchor="end"))
    b.append(nodo(X[1], top, tot["rec"] * k, GR, t_col[1]))
    b.append(nodo(X[2], top, tot["emp"] * k, B, t_col[2]))
    b.append(nodo(X[2], yy["tela"], cursor["tela"] - yy["tela"], O, t_col[2]))
    b.append(nodo(X[3], top, tot["liq"] * k, G, t_col[3]))
    b.append(nodo(X[3], yy["alq"], tot["alq"] * k, O, t_col[3]))
    b.append(nodo(X[4], top, tot["pago"] * k, G, t_col[4]))
    b.append(nodo(X[4], yy["apag"], cursor["apag"] - yy["apag"], O, t_col[4]))
    # cabeçalhos das colunas
    cab = [(X[1], "Crédito recebido", mi(tot["rec"])), (X[2], "Empenhado", "%s · %s do recebido" % (mi(tot["emp"]), pc(100 * tot["emp"] / tot["rec"]))),
           (X[3], "Liquidado", "%s · %s do empenhado" % (mi(tot["liq"]), pc(100 * tot["liq"] / tot["emp"]))), (X[4], "Pago", mi(tot["pago"]))]
    for i, (x, t, v) in enumerate(cab):
        anc, xx = ("end", 1160) if i == 3 else ("middle", x + nw / 2)
        b.append(txt(xx, 166, t, "h", size=15, anchor=anc) + txt(xx, 185, v, "s", size=12.5, anchor=anc, maxw=230, onde="dinheiro cab"))
    # rótulos das sobras
    b.append(txt(X[2] + nw + 10, yy["tela"] + 4, "não empenhado (crédito em tela) · " + mi(tot["tela"]), "ct", size=12.5, fill=O,
                 maxw=440, onde="dinheiro tela"))
    b.append(txt(X[3] + nw + 12, yy["alq"] + 120, "a liquidar · " + mi(tot["alq"]), "ct", size=14, fill=O))
    b.append(txt(X[3] + nw + 12, yy["alq"] + 140, "empenhado e ainda não liquidado:", "s", size=12, maxw=270, onde="dinheiro alq"))
    b.append(txt(X[3] + nw + 12, yy["alq"] + 156, "o que for indicado de 01 a 23/12", "s", size=12, maxw=270, onde="dinheiro alq"))
    b.append(txt(X[3] + nw + 12, yy["alq"] + 172, "vira restos a pagar em 31/12", "s", size=12, maxw=270, onde="dinheiro alq"))
    b.append(txt(1160, yy["apag"] + 24, "liquidado a pagar · " + mi(tot["apag"]), "ct", size=12, fill=O, anchor="end",
                 maxw=280, onde="dinheiro apag"))
    # tabela por OMDS
    ty = 606
    cols = [("Crédito recebido", "rec"), ("Empenhado", "emp"), ("Em tela", "tela"), ("Liquidado", "liq"), ("A liquidar", "alq"),
            ("Pago", "pago"), ("Liquidado a pagar", "apag")]
    cx0, cwid = 160, 142
    b.append(card(40, ty, 1120, 132, "card2", 14))
    for j, (t, _) in enumerate(cols):
        b.append(txt(cx0 + j * cwid + cwid - 10, ty + 24, t, "s", size=12, anchor="end", maxw=cwid - 8, onde="dinheiro tab"))
    for i, o in enumerate(ORDEM):
        ry = ty + 52 + i * 27
        b.append(f'<rect x="56" y="{ry - 12}" width="10" height="10" rx="2" style="fill:{COR_OMDS[o]}"/>' + txt(74, ry - 2, o, "ct", size=13.5))
        for j, (_, ch) in enumerate(cols):
            tj = t_col[min(j, 4) if j < 3 else (3 if j < 5 else 4)] + .06
            cor = O if ch in ("tela", "alq", "apag") else INK
            b.append(f'<g class="{degraus(D, [(0, .14), (tj, 1), (.95, .14)])}">'
                     + txt(cx0 + j * cwid + cwid - 10, ry - 2, mi(V[o][ch]), "ct", size=12.5, fill=cor, anchor="end",
                           maxw=cwid - 8, onde="dinheiro tab") + '</g>')
    # restos a pagar de anos anteriores
    rp = DJ["rp_por_ano"]
    ry0 = 776
    anos = sorted({x["ano"] for x in rp["por_omds"] if isinstance(x.get("ano"), int)})
    b.append(txt(40, ry0, "Restos a pagar de anos anteriores (inscritos de %d a %d), correndo em paralelo" % (anos[0], anos[-1]), "h", size=15))
    tots = {x["omds"]: x for x in rp["por_omds"] if x.get("ano") == "total" or x.get("rotulo") == "total" or x.get("ano") is None}
    if not tots:
        for o in ORDEM:
            L = [x for x in rp["por_omds"] if x["omds"] == o and isinstance(x.get("ano"), int)]
            tots[o] = {k2: sum(x[k2] for x in L) for k2 in ("inscrito", "liquidado", "cancelado", "a_liquidar")}
    bx, bw = 270, 540
    for i, o in enumerate(ORDEM):
        t = tots[o]
        by = ry0 + 22 + i * 32
        base = (t["liquidado"] + t["cancelado"] + t["a_liquidar"]) or 1
        b.append(f'<rect x="56" y="{by + 3}" width="10" height="10" rx="2" style="fill:{COR_OMDS[o]}"/>' + txt(74, by + 13, o, "ct", size=13.5)
                 + txt(bx - 10, by + 13, "inscrito " + mi(t["inscrito"]), "s", size=12, anchor="end", maxw=bx - 130, onde="rp insc"))
        xx = bx
        for j, (ch, cor) in enumerate((("liquidado", G), ("cancelado", GR), ("a_liquidar", O))):
            wseg = bw * t[ch] / base
            if wseg <= 0:
                continue
            tj = .55 + i * .03 + j * .03
            gr = anim([(0, "transform:scaleX(0)"), (tj, "transform:scaleX(0)"), (tj + .05, "transform:scaleX(1)"),
                       (.95, "transform:scaleX(1)"), (.97, "transform:scaleX(0)")], D, "ease-out")
            b.append(f'<rect x="{nf(xx)}" y="{by}" width="{nf(max(wseg, 1.5))}" height="16" class="{gr}" '
                     f'style="fill:{cor};opacity:.85;transform-origin:{nf(xx)}px {by}px"/>')
            xx += wseg
        b.append(txt(bx + bw + 12, by + 13, "a liquidar " + mi(t["a_liquidar"]) + " · liquidado " + mi(t["liquidado"]), "s", size=12,
                     maxw=1160 - bx - bw - 12, onde="dinheiro rp"))
    lx = bx
    for cor, t in ((G, "liquidado"), (GR, "cancelado"), (O, "a liquidar")):
        b.append(f'<rect x="{lx}" y="{ry0 + 120}" width="10" height="10" rx="2" style="fill:{cor}"/>' + txt(lx + 14, ry0 + 129, t, "s", size=12))
        lx += largura(t, "s", 12) + 36
    b.append(txt(lx + 10, ry0 + 129, "Cada barra é o total inscrito da OMDS (100%).", "s", size=12, maxw=1160 - lx, onde="dinheiro leg"))
    b.append(txt(40, ry0 + 156, "Fonte: dados.json publicado (régua do TG: itens 15 e 16, 19, 23, 24, 25 e 26; restos a pagar por ano de inscrição). "
                 "Pago = liquidado menos liquidado a pagar. Sem NE e sem favorecido.", "s", size=12, maxw=1120, onde="dinheiro fonte"))
    save("dinheiro", doc(1200, ry0 + 180, "O caminho do dinheiro nas três OMDS, do crédito recebido ao pago",
                         "Fluxo em faixas, uma cor por OMDS: o crédito recebido vira empenhado (o que não foi empenhado fica em "
                         "tela), o empenhado vira liquidado (o resto está a liquidar e, se indicado até 23/12, vira restos a pagar) "
                         "e o liquidado vira pago (o resto está liquidado a pagar). Embaixo, os restos a pagar de anos anteriores "
                         "de cada OMDS: liquidado, cancelado e a liquidar. Dados do TG até " + data + ".", "".join(b), glow=("G", "B")))


# ================================================================== 5. dia: um dia de carga, com zoom das 06h às 06h30
def dia():
    D = 16.0
    b = [head(40, 56, "UM DIA DE CARGA · HORÁRIO DE BRASÍLIA", "Do e-mail do Tesouro à página, antes do expediente")]
    # relógio com tempo não linear: corre até 06h, anda devagar no zoom (06h00 a 06h30) e corre de novo até 24h
    MAP = [(0.0, 0.0), (.16, 6.0), (.58, 6.5), (.90, 24.0), (1.0, 24.0)]

    def fr(h):
        for (f0, h0), (f1, h1) in zip(MAP, MAP[1:]):
            if h0 <= h <= h1 and h1 > h0:
                return f0 + (f1 - f0) * (h - h0) / (h1 - h0)
        return 1.0
    x0, x1, ya = 70, 1130, 270
    X = lambda h: x0 + (x1 - x0) * h / 24  # noqa: E731
    cards = [(G, "antes das 06h · TG", "assinaturas do TG", "chegam ao Gmail", 3.0),
             (TE, "06h a 07h · ponte", "o gatilho do Apps Script", "cai dentro da hora", 6.0),
             (O, "~06h13 · disparo", "a ponte grava arquivo novo", "e aciona a montagem", 6 + 13 / 60),
             (G, "~06h17 · página no ar", "montagem e portões", "em 3 a 4,5 min", 6 + 17 / 60)]
    for i, (cor, t, l1, l2, h) in enumerate(cards):
        x = 40 + i * 276
        b.append(cardsh(x, 122, 262, 88, 14) + anel(D, x, 122, 262, 88, cor, [fr(h)], 14)
                 + f'<rect x="{x}" y="134" width="4" height="64" rx="2" style="fill:{cor}"/>'
                 + txt(x + 18, 148, t, "h", size=15.5, maxw=236, onde="dia card") + txt(x + 18, 170, l1, "s", maxw=236, onde="dia card")
                 + txt(x + 18, 188, l2, "s", maxw=236, onde="dia card"))
        xa = X(h) + (i - 1.5) * 3
        b.append(f'<path d="M{nf(x + 131)} 210 C{nf(x + 131)} 236,{nf(xa)} 232,{nf(xa)} {ya - 10}" style="fill:none;stroke:{cor};stroke-opacity:.6;stroke-width:1.5"/>')
    b.append(f'<path d="M{x0} {ya} H{x1}" style="stroke:{LINE};stroke-width:2"/>')
    for h in range(0, 25, 3):
        b.append(f'<path d="M{nf(X(h))} {ya - 6} V{ya + 6}" class="grid"/>' + txt(X(h), ya + 22, "%02dh" % h if h < 24 else "24h", "s", size=11.5, anchor="middle"))
    b.append(f'<rect x="{nf(X(0))}" y="{ya - 3}" width="{nf(X(6) - X(0))}" height="6" rx="3" style="fill:{G};opacity:.35"/>')
    for a, z in ((6, 7), (11, 12)):
        b.append(f'<rect x="{nf(X(a))}" y="{ya - 5}" width="{nf(X(z) - X(a))}" height="10" rx="5" style="fill:{TE};opacity:.85"/>')
    b.append(dot(X(6 + 13 / 60), ya, O, 6) + dot(X(6 + 17 / 60), ya, G, 6))
    for h, cor, rot, dy in ((7 + 33 / 60, GR, "07h33 · agenda", 0), (8 + 41 / 60, P, "08h41 · vigia (seg e qui)", 18),
                            (12 + 33 / 60, GR, "12h33 · agenda", 0)):
        b.append(f'<circle cx="{nf(X(h))}" cy="{ya}" r="6" style="fill:{PANEL};stroke:{cor};stroke-width:2"/>'
                 + f'<circle cx="{nf(X(h))}" cy="{ya}" r="14" class="ao {lampejo(D, [fr(h)], .02, .5)}" style="fill:{cor};opacity:0"/>'
                 + f'<path d="M{nf(X(h))} {ya + 8} V{ya + 30 + dy}" style="stroke:{cor};stroke-opacity:.5"/>'
                 + txt(X(h) + 4, ya + 42 + dy, rot, "s", size=11.5, fill=cor if cor != GR else SUB))
    b.append(txt(X(11.5), ya - 14, "11h a 12h · 2ª rodada da ponte", "s", size=11.5, anchor="middle", fill=TE))
    # ligação ao zoom
    zy, zx0, zx1 = 380, 90, 1110
    b.append(f'<path d="M{nf(X(6))} {ya + 8} L{zx0} {zy}" class="grid" style="stroke-dasharray:3 4"/><path d="M{nf(X(6.5))} {ya + 8} L{zx1} {zy}" class="grid" style="stroke-dasharray:3 4"/>')
    b.append(card(40, zy, 1120, 166, "card2", 16))
    b.append(txt(58, zy + 26, "Zoom: das 06h00 às 06h30, montagens por evento de 27, 28 e 29/11/2026", "ct", size=13.5))
    ZX = lambda m: zx0 + (zx1 - zx0) * m / 30  # noqa: E731
    za = zy + 128
    b.append(f'<path d="M{zx0} {za} H{zx1}" style="stroke:{LINE};stroke-width:2"/>')
    for m in range(0, 31, 5):
        b.append(f'<path d="M{nf(ZX(m))} {za - 5} V{za + 5}" class="grid"/>' + txt(ZX(m), za + 20, "06h%02d" % m, "s", size=11.5, anchor="middle"))
    yb = zy + 56
    b.append(f'<rect x="{zx0}" y="{yb - 8}" width="{zx1 - zx0}" height="14" rx="7" style="fill:{TE};opacity:.22"/>'
             + txt(zx0 + 10, yb + 3, "a ponte roda dentro da hora das 06h; nestes dias, o disparo saiu por volta de 06h13", "s", size=11.5, fill=TE,
                   maxw=900, onde="zoom"))
    m13, m17 = 13 + 5 / 60, 17 + 44 / 60
    ym = zy + 84
    b.append(f'<rect x="{nf(ZX(m13))}" y="{ym - 8}" width="{nf(ZX(m17) - ZX(m13))}" height="16" rx="8" style="fill:{B};opacity:.85"/>'
             + txt(ZX(m13) - 10, ym + 4, "disparo csv-chegou", "ct", size=12, fill=O, anchor="end")
             + txt(ZX(m17) + 10, ym + 4, "montagem: portões 7, 2 e 1, coleta, 0, 3, 4, 5 e 6", "s", size=12, maxw=420, onde="zoom"))
    b.append(f'<path d="M{nf(ZX(13))} {ym - 14} V{za}" style="stroke:{O};stroke-width:2;stroke-dasharray:3 3"/>')
    for mm in (16 + 22 / 60, 17 + 29 / 60, 17 + 44 / 60):
        b.append(dot(ZX(mm), za, G, 5.5))
    b.append(txt(ZX(17.5), za - 10, "página: 06h16 a 06h17", "ct", size=12, fill=G, anchor="middle"))
    # cursores
    def frx(h):
        return X(h)
    cur = [(f, frx(h), 0) for f, h in MAP]
    mv = anim([(f, "transform:translateX(%spx)" % nf(x)) for f, x, _ in cur], D)
    rot = lambda w, t: (f'<rect x="{nf(-w / 2)}" y="{ya - 56}" width="{nf(w)}" height="20" rx="10" style="fill:{CURB}"/>'  # noqa: E731
                        f'<text x="0" y="{ya - 42}" text-anchor="middle" style="font-size:11.5px;font-weight:700;fill:{CURT}">{t}</text>')
    b.append(f'<g class="ao"><g class="{mv}"><path d="M0 {ya - 36} V{ya + 12}" style="stroke:{FG};stroke-width:2;opacity:.85"/>{rot(52, "agora")}</g></g>')
    b.append(f'<g class="so" transform="translate({nf(X(6 + 17 / 60))},0)"><path d="M0 {ya - 36} V{ya + 12}" style="stroke:{FG};stroke-width:2;opacity:.85"/>{rot(120, "06h17 · página")}</g>')
    zmv = anim([(0, "transform:translateX(%spx)" % nf(ZX(0))), (.16, "transform:translateX(%spx)" % nf(ZX(0))),
                (.58, "transform:translateX(%spx)" % nf(ZX(30))), (1, "transform:translateX(%spx)" % nf(ZX(30)))], D)
    zc = f'<path d="M0 {zy + 40} V{za + 6}" style="stroke:{FG};stroke-width:1.6;opacity:.7"/>'
    b.append(f'<g class="ao"><g class="{zmv}">{zc}</g></g><g class="so" transform="translate({nf(ZX(17.5))},0)">{zc}</g>')
    # a hora em que a página ficou pronta
    yr = 580
    b.append(txt(40, yr, "Hora em que a página ficou pronta, por origem da montagem (27 a 29/11/2026)", "h", size=15.5))
    lin = [("Evento da ponte", 6 + 16 / 60, 6 + 18 / 60, G, "06h16 a 06h17 · 3 a 4,5 min depois do disparo"),
           ("Agenda das 07h33", 15 + 25 / 60, 16 + 40 / 60, O, "15h25 a 16h40 · o GitHub atrasou a agenda em horas"),
           ("Agenda das 12h33", 19 + 17 / 60, 20 + 45 / 60, R, "19h17 a 20h45 · a agenda é só reserva")]
    bx0, bx1 = 420, 1150
    BX = lambda h: bx0 + (bx1 - bx0) * h / 24  # noqa: E731
    for i, (r, a, z, cor, nota) in enumerate(lin):
        yy = yr + 22 + i * 44
        b.append(txt(40, yy + 10, r, "t", w="700") + txt(40, yy + 28, nota, "s", size=12, maxw=370, onde="dia nota"))
        b.append(f'<rect x="{bx0}" y="{yy}" width="{bx1 - bx0}" height="18" rx="9" class="trk"/>')
        for h in (6, 12, 18):
            b.append(f'<path d="M{nf(BX(h))} {yy} V{yy + 18}" class="grid"/>')
        w = max(BX(z) - BX(a), 12)
        b.append(f'<rect x="{nf(BX(a) - (6 if w <= 12 else 0))}" y="{yy}" width="{nf(w)}" height="18" rx="9" '
                 f'class="{degraus(D, [(0, .35), (fr(a), 1), (.97, .35)])}" style="fill:{cor}"/>')
    for h in (0, 6, 12, 18, 24):
        b.append(txt(BX(h), yr + 22 + 3 * 44 + 2, "%02dh" % h, "s", size=11, anchor="middle"))
    b.append(txt(40, yr + 178, "Se a ponte não disparar, nada quebra: a agenda publica mais tarde. O vigia (segunda e quinta, 08h41) abre a issue VIGIA se a",
                 "s", size=12.5, maxw=1120, onde="dia rodapé"))
    b.append(txt(40, yr + 196, "montagem, o B1 ou a régua pararem mais de 2 dias úteis, ou se chegar dado novo sem montagem por evento em 5 dias úteis.",
                 "s", size=12.5, maxw=1120, onde="dia rodapé"))
    b.append(txt(40, yr + 214, "Sem carga nova do TG, a página mantém o último dado bom e mostra a data dele.", "s", size=12.5))
    save("dia", doc(1200, yr + 240, "Um dia de carga do painel da DF, com o relógio andando e um zoom das 06h às 06h30",
                    "Um cursor percorre o dia. Acendem a chegada das assinaturas do TG antes das 06h, a rodada da ponte "
                    "entre 06h e 07h, o disparo por volta de 06h13 e a página por volta de 06h17; o zoom mostra a montagem "
                    "entre o disparo e a página. A agenda das 07h33 e das 12h33 fica de reserva e, de 27 a 29/11, publicou "
                    "só à tarde e à noite. O vigia roda às segundas e quintas, às 08h41.", "".join(b)))


# ================================================================== 6. avisos: a cor de cada aviso até o fim do ano
def avisos():
    D = 16.0
    Dt = dt.date
    d0, d1 = Dt(2026, 11, 26), Dt(2026, 12, 31)
    x0, x1 = 470, 1150
    ndias = (d1 - d0).days + 1
    DW = (x1 - x0) / ndias
    X = lambda d: x0 + DW * (d - d0).days  # noqa: E731
    F = lambda d: .03 + .9 * (d - d0).days / ndias  # noqa: E731
    hoje = dt.date.fromisoformat(DJ["meta"]["hoje"])
    b = [head(40, 56, "AVISOS DO ENCERRAMENTO · A COR DE CADA UM, DIA A DIA", "A cor de cada aviso até o fim do ano")]
    top, rh = 172, 38
    L = [("1", "RPNP inscrito até 2023 a liquidar", [(d0, d1, R)], "liquidar até 29/12 (prazo final 30/12); cancela em 31/12"),
         ("1", "RPNP de 2024 bloqueado", [(d0, Dt(2026, 12, 23), O), (Dt(2026, 12, 24), d1, R)], "desbloquear até 23/12; depois, vermelho"),
         ("1", "RPNP de 2024 a liquidar", [(d0, d1, B)], "sem prazo no ano; cancela em 31/12/2027"),
         ("2", "Empenhos de 2026 a liquidar", [(d0, Dt(2026, 11, 30), B), (Dt(2026, 12, 1), Dt(2026, 12, 23), O), (Dt(2026, 12, 24), Dt(2026, 12, 30), GR)],
          "indicar no SIAFI, de 01 a 23/12, as NE que vão a RPNP"),
         ("3", "Liquidado e não pago", [(d0, Dt(2026, 12, 23), B), (Dt(2026, 12, 24), Dt(2026, 12, 30), O)], "liquidar até 29/12; OB até 14h de 30/12"),
         ("4", "Crédito em tela com prazo da NC", [(Dt(2026, 11, 27), Dt(2026, 12, 4), O)], "empenhar até 03/12 (04/12, se a UGR autorizou)"),
         ("5", "NE sem liquidação há mais de 60 dias", [(d0, d1, O)], "novo fornecedor, devolução ou anulação"),
         ("6", "NE com saldo residual (menos de R$ 100)", [(d0, d1, GR)], "cancelar o saldo"),
         ("7", "RPNP de 2025 a liquidar", [(d0, d1, B)], "reinscrito em 31/12; bloqueia em 30/06/2027"),
         ("8", "Diárias, suprimento e similares a liquidar", [(d0, Dt(2026, 12, 23), O), (Dt(2026, 12, 24), Dt(2026, 12, 30), R)],
          "não vão a RPNP: liquidar até 29/12 ou anular")]
    yb = top + len(L) * rh
    marcos = [(Dt(2026, 12, 1), "01/12", "middle", 150), (Dt(2026, 12, 3), "03/12", "start", 150), (Dt(2026, 12, 23), "23/12", "middle", 150),
              (Dt(2026, 12, 29), "29/12", "end", 136), (Dt(2026, 12, 30), "30/12", "middle", 150), (Dt(2026, 12, 31), "31/12", "start", 136)]
    for d, r, anc, y in marcos:
        xm = X(d)
        b.append(f'<path d="M{nf(xm)} {y + 6} V{yb}" class="grid" style="stroke-dasharray:3 5"/>')
        b.append(txt(xm + (DW / 2 if anc == "middle" else (0 if anc == "start" else DW)), y, r, "s", size=11.5, w="700", fill=INK, anchor=anc))
    b.append(txt(x0, 150, "26/11", "s", size=11.5, w="700", fill=INK))
    SEM = "§LINE§"
    for i, (n, t, segs, nota) in enumerate(L):
        y = top + i * rh
        b.append(f'<circle cx="56" cy="{y + 11}" r="12" style="fill:{FG};opacity:.1"/>' + txt(56, y + 15.5, n, "ct", size=12.5, anchor="middle"))
        b.append(txt(78, y + 10, t, "t", size=13.5, w="700", maxw=350, onde="avisos tít")
                 + txt(78, y + 27, nota, "s", size=11.5, maxw=352, onde="avisos nota"))
        b.append(f'<rect x="{x0}" y="{y + 3}" width="{x1 - x0}" height="16" rx="8" class="trk"/>')
        mud = [(0, SEM)]
        for a, z, cor in segs:
            xa, xz = X(a), X(z) + DW
            b.append(f'<rect x="{nf(xa + 1)}" y="{y + 3}" width="{nf(max(xz - xa - 2, 6))}" height="16" rx="8" style="fill:{cor};opacity:.9"/>')
            mud.append((F(a), cor))
            if z < d1:
                mud.append((F(z + dt.timedelta(days=1)), SEM))
        dd = {}
        for f, c in mud:
            dd[round(f, 5)] = c
        mud = sorted(dd.items())
        cor_hoje = SEM
        for a, z, cor in segs:
            if a <= hoje <= z:
                cor_hoje = cor
        b.append(f'<circle cx="{x0 - 18}" cy="{y + 11}" r="7" class="{degraus(D, mud, "fill")}" style="fill:{cor_hoje}"/>')
    # cursor «hoje»
    cx = lambda d: X(d) + DW / 2  # noqa: E731
    fr = [(0, d0)] + [(F(d0 + dt.timedelta(days=j)), d0 + dt.timedelta(days=j)) for j in range(ndias)] + [(1, d1)]
    mv = anim([(f, "transform:translateX(%spx)" % nf(cx(d))) for f, d in fr], D)
    cur = lambda w, t: (f'<path d="M0 {top - 8} V{yb + 2}" style="stroke:{FG};stroke-width:2;opacity:.9"/>'  # noqa: E731
                        f'<rect x="{nf(-w / 2)}" y="{yb + 4}" width="{nf(w)}" height="20" rx="10" style="fill:{CURB}"/>'
                        f'<text x="0" y="{yb + 18}" text-anchor="middle" style="font-size:11.5px;font-weight:700;fill:{CURT}">{t}</text>')
    b.append(f'<g class="ao"><g class="{mv}">{cur(48, "hoje")}</g></g>')
    b.append(f'<g class="so" transform="translate({nf(cx(hoje))},0)">{cur(largura("montagem de 30/11", "ct", 11.5) * 1.15 + 20, "montagem de " + hoje.strftime("%d/%m"))}</g>')
    yl = yb + 52
    x = 78
    for cor, r in ((R, "vermelho · urgente, no limite"), (O, "laranja · urgente, prazo correndo"), (B, "azul · informativo"),
                   (GR, "cinza · residual ou encerrado")):
        b.append(dot(x, yl, cor, 6) + txt(x + 12, yl + 4.5, r, "s", size=12.5))
        x += largura(r, "s", 12.5) + 44
    b.append(txt(78, yl + 30, "A luz à esquerda de cada barra mostra a cor do aviso no dia do cursor; apagada, o aviso não existe naquele dia. Parada, a figura",
                 "s", size=12, maxw=1080, onde="avisos rodapé"))
    b.append(txt(78, yl + 47, "mostra o dia da montagem. Cada aviso só aparece com saldo e some quando a situação se resolve. Datas da Portaria SEF/C Ex nº 399/2026;",
                 "s", size=12, maxw=1080, onde="avisos rodapé"))
    b.append(txt(78, yl + 64, "regras em motor/gof_avisos.py. A numeração é a do README; a página não mostra número.", "s", size=12, maxw=1080, onde="avisos rodapé"))
    save("avisos", doc(1200, yl + 88, "Os avisos do encerramento e a cor de cada um, dia a dia, até o fim do ano",
                       "Linhas do tempo de 26/11 a 31/12 para os avisos do encerramento. Um cursor percorre os dias e a luz de "
                       "cada aviso mostra a cor dele naquele dia: vermelho e laranja são urgentes, azul e cinza informativos. "
                       "Os restos a pagar de 2024 e de 2025 a liquidar não têm prazo no ano e seguem até 31/12.", "".join(b),
                       glow=("O", "R")))


# ================================================================== 7. regras: o que muda a cor de um número
def regras():
    D = 10.0
    b = [head(40, 56, "AS REGRAS QUE O PAINEL APLICA · A CADA MONTAGEM", "O que muda a cor de um número")]
    cw, ch = 266, 222
    pos = [(40 + (i % 4) * (cw + 12), 128 + (i // 4) * (ch + 14)) for i in range(8)]

    def base(i, t, s1, s2, cor):
        x, y = pos[i]
        return x, y, (cardsh(x, y, cw, ch, 18) + f'<rect x="{x}" y="{y}" width="{cw}" height="5" rx="2.5" style="fill:{cor}"/>'
                      + txt(x + 18, y + 34, t, "h", size=15.5 if len(t) < 28 else 13, maxw=cw - 26, onde="regras tít")
                      + txt(x + 18, y + ch - 34, s1, "s", size=12, maxw=cw - 30, onde="regras rod")
                      + txt(x + 18, y + ch - 16, s2, "s", size=12, maxw=cw - 30, onde="regras rod"))

    def pilula(x, y, w, cor, texto, bold=True):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="26" rx="13" style="fill:{cor};fill-opacity:.16;stroke:{cor};stroke-opacity:.7"/>'
                + dot(x + 15, y + 13, cor, 5) + txt(x + 27, y + 17.5, texto, "ct", size=12, maxw=w - 34, onde="regras pílula"))
    # 1 · B1 ao centavo: na 1ª metade fecha e publica; na 2ª não fecha e fica o extrato anterior
    x, y, s = base(0, "B1 confere ao centavo", "senão, fica o extrato anterior", "e a faixa mostra a data dele", G)
    for j, (r_, cor) in enumerate((("extrato (líquido)", B), ("TG · item 23", G))):
        yy = y + 64 + j * 30
        fim = "1" if j == 0 else ".88"
        k = anim([(0, "transform:scaleX(.05)"), (.06 + j * .05, "transform:scaleX(.05)"), (.3, "transform:scaleX(1)"),
                  (.48, "transform:scaleX(1)"), (.52, "transform:scaleX(.05)"), (.56 + j * .05, "transform:scaleX(.05)"),
                  (.8, "transform:scaleX(%s)" % fim), (.97, "transform:scaleX(%s)" % fim), (1, "transform:scaleX(.05)")], D, "ease-out")
        s += txt(x + 18, yy + 4, r_, "s", size=11.5) + f'<rect x="{x + 126}" y="{yy - 7}" width="120" height="13" rx="6.5" class="trk"/>'
        s += f'<rect x="{x + 126}" y="{yy - 7}" width="120" height="13" rx="6.5" class="{k}" style="fill:{cor};transform-origin:{x + 126}px {yy}px"/>'
    ok = (f'<g class="{degraus(D, [(0, 0), (.32, 1), (.5, 0)])}" style="opacity:1">' + dot(x + 30, y + 134, G, 9)
          + f'<path d="M{x + 25} {y + 134} l4 4 l7 -8" style="fill:none;stroke:#fff;stroke-width:2.4"/>'
          + txt(x + 46, y + 139, "fecha ao centavo: publica", "ct", size=12.5, fill=G) + '</g>')
    nok = (f'<g class="ao"><g class="{degraus(D, [(0, 0), (.82, 1), (.98, 0)])}" style="opacity:0">' + dot(x + 30, y + 134, R, 9)
           + f'<path d="M{x + 26} {y + 130} l8 8 M{x + 34} {y + 130} l-8 8" style="stroke:#fff;stroke-width:2.2"/>'
           + txt(x + 46, y + 139, "não fecha: extrato anterior", "ct", size=12.5, fill=R) + '</g></g>')
    b.append(s + ok + nok)
    # 2 · idade do dado
    x, y, s = base(1, "Idade do dado, à vista", "em cada pílula da faixa de status;", "dias úteis desde a data do dado", B)
    for j, (cor, r_) in enumerate(((G, "até 2 dias úteis"), (O, "de 3 a 5 dias úteis"), (R, "mais de 5 dias úteis"))):
        st = degraus(D, [(0, 1 if j == 0 else .3), (.33, 1 if j == 1 else .3), (.66, 1 if j == 2 else .3)])
        s += f'<g class="{st}">' + pilula(x + 18, y + 56 + j * 34, 228, cor, r_) + '</g>'
    b.append(s)
    # 3 · crédito em tela: os estados da Portaria
    x, y, s = base(2, "Crédito em tela", "o número da UG segue o estado", "mais grave (Portaria 399)", R)
    est = ((TXT, "No prazo até dd/mm"), (O, "Recolher até dd/mm"), (R, "Fora da Portaria"), (G, "Tela zerada"))
    for j, (cor, r_) in enumerate(est):
        st = degraus(D, [(0, 1 if j == 0 else .3), (.25, 1 if j == 1 else .3), (.5, 1 if j == 2 else .3), (.75, 1 if j == 3 else .3)])
        s += f'<g class="{st}">' + dot(x + 26, y + 64 + j * 26, cor, 6) + txt(x + 40, y + 68.5 + j * 26, r_, "ct", size=12.5, fill=cor if cor != TXT else INK) + '</g>'
    b.append(s)
    # 4 · mais de 60 dias
    x, y, s = base(3, "Saldo parado há +60 dias", "desde a emissão da NE: aviso 5,", "novo fornecedor, devolver ou anular", O)
    xa, xb, yy = x + 22, x + 244, y + 84
    x60 = xa + (xb - xa) * 60 / 90
    s += f'<rect x="{xa}" y="{yy - 6}" width="{xb - xa}" height="12" rx="6" class="trk"/>'
    s += f'<rect x="{nf(x60)}" y="{yy - 6}" width="{nf(xb - x60)}" height="12" rx="6" style="fill:{O};opacity:.4"/>'
    s += txt(xa - 2, yy + 26, "emissão", "s", size=11) + txt(x60, yy + 26, "60 dias", "s", size=11, fill=O, anchor="middle") + txt(xb, yy + 26, "90", "s", size=11, anchor="end")
    s += pacote(D, [(.05, xa, yy), (.9, xb, yy)], cor=B, r=6, fixo=(xa + (xb - xa) * 75 / 90, yy))
    s += (f'<g class="{degraus(D, [(0, 0), (.05 + .85 * 60 / 90, 1), (.92, 0)])}" style="opacity:1">' + card(x + 18, y + 130, 150, 26, "chip", 13)
          + dot(x + 34, y + 143, O, 5) + txt(x + 46, y + 147.5, "aviso 5 acende", "ct", size=12, fill=O) + '</g>')
    b.append(s)
    # 5 · residual
    x, y, s = base(4, "Saldo residual", "menos de R$ 100 numa NE:", "aviso 6, cancelar o saldo", GR)
    k = anim([(0, "transform:scaleX(1)"), (.12, "transform:scaleX(1)"), (.5, "transform:scaleX(.06)"), (.95, "transform:scaleX(.06)"), (1, "transform:scaleX(1)")], D, "ease-in-out")
    s += txt(x + 18, y + 64, "saldo a liquidar da NE", "s", size=12)
    s += f'<rect x="{x + 18}" y="{y + 76}" width="228" height="18" rx="9" class="trk"/>'
    s += f'<rect x="{x + 18}" y="{y + 76}" width="228" height="18" rx="9" class="{k}" style="fill:{B};transform:scaleX(.06);transform-origin:{x + 18}px {y + 85}px"/>'
    s += (f'<g class="{degraus(D, [(0, 0), (.52, 1), (.95, 0)])}" style="opacity:1">' + card(x + 18, y + 110, 236, 26, "chip", 13)
          + dot(x + 34, y + 123, GR, 5) + txt(x + 46, y + 127.5, "&lt; R$ 100 · cancelar o saldo", "ct", size=12, raw=True) + '</g>')
    b.append(s)
    # 6 · avisos vivos
    x, y, s = base(5, "Avisos vivos", "entram quando a situação aparece", "e somem sozinhos quando se resolve", O)
    s += f'<g class="{degraus(D, [(0, .3), (.1, 1), (.55, .3)])}">' + pilula(x + 18, y + 56, 230, O, "entra: empenhos a liquidar") + '</g>'
    s += f'<g class="{degraus(D, [(0, .3), (.55, 1), (.95, .3)])}">' + pilula(x + 18, y + 90, 230, G, "resolvido: o aviso sai") + '</g>'
    s += txt(x + 18, y + 140, "urgentes: vermelho e laranja", "s", size=12) + txt(x + 18, y + 157, "informativos: azul e cinza", "s", size=12)
    b.append(s)
    # 7 · fonte fora do ar
    x, y, s = base(6, "Fonte fora do ar", "só aquele bloco mantém o arquivo", "anterior; o resto sai atualizado", TE)
    for j, (r_, okk) in enumerate((("TG e régua", True), ("RPNP e aviso 8", True), ("Contratos", False), ("Portal", True))):
        yy = y + 62 + j * 26
        if okk:
            s += dot(x + 28, yy, G, 5) + txt(x + 42, yy + 4.5, r_ + " · hoje", "s", size=12.5)
        else:
            s += (f'<circle cx="{x + 28}" cy="{yy}" r="5" class="{lampejo(D, [.2, .5, .8], .05, 1, .35)}" style="fill:{R}"/>'
                  + txt(x + 42, yy + 4.5, r_ + " · mantém o anterior", "s", size=12.5, fill=O, maxw=cw - 54, onde="regras 7"))
    b.append(s)
    # 8 · contratos: contagem regressiva até o fim do termo
    x, y, s = base(7, "Contrato: limite, gestor e fiscal", "Limite: vermelho a 90 dias ou menos", "do fim do termo ou além do teto", R)
    seq = [(365, "", O), (240, "", O), (180, O, O), (120, O, O), (90, R, R), (45, R, R)]
    for j, (dias, cv, cl) in enumerate(seq):
        a, z = j / len(seq), (j + 1) / len(seq)
        st = degraus(D, [(0, 1), (z, 0)]) if j == 0 else degraus(D, [(0, 0), (a, 1), (min(z, .9999), 0)])
        estilo = "opacity:1" if j == 4 else "opacity:0"
        s += (f'<g class="{st}" style="{estilo}">'
              + txt(x + 18, y + 62, "vence em dd/mm · faltam %d dias" % dias, "s", size=12, fill=cv or TXT, w="700" if cv else None,
                    maxw=cw - 30, onde="regras 8")
              + txt(x + 18, y + 84, "Limite · 60 meses ao fim do termo", "s", size=12, fill=cl, w="700", maxw=cw - 30, onde="regras 8")
              + '</g>')
    s += txt(x + 18, y + 112, "Gestor · Nome · BI", "s", size=12.5)
    s += txt(x + 18, y + 132, "Fiscal técnico · sem titular", "s", size=12.5, fill=R, w="700")
    s += txt(x + 18, y + 152, "vencimento: laranja de 91 a 180 dias", "s", size=11.5, fill=MUT, maxw=cw - 30, onde="regras 8")
    b.append(s)
    b.append(txt(40, 128 + 2 * (ch + 14) + 6, "Contadores do cartão: «Sem gestor ou fiscal titular» e «No limite legal de vigência», que somem quando zerados. "
                 "Nome e BI, nunca o CPF.", "s", size=12.5, maxw=1120, onde="regras rodapé"))
    save("regras", doc(1200, 128 + 2 * (ch + 14) + 30, "As regras que o painel aplica a cada montagem",
                       "Oito regras animadas: o B1 só entra se fechar ao centavo com o item 23 do TG; a idade do dado em verde, "
                       "laranja ou vermelho; o crédito em tela pelo estado da Portaria; o saldo parado há mais de 60 dias; o "
                       "saldo residual abaixo de R$ 100; os avisos que entram e saem; a fonte fora do ar que mantém só aquele "
                       "bloco; e o contrato em que o Limite fica laranja e vira vermelho a 90 dias do fim do termo.", "".join(b),
                       glow=("G", "O")))


# ================================================================== 8. portões: tudo ou nada, em duas rodadas
def portoes():
    D = 14.0
    b = [head(40, 56, "ANTES DE PUBLICAR · TUDO OU NADA", "Config, sete portões e quatro travas")]
    passos = [("g", "7", "zizmor", "workflows"), ("g", "2", "ruff", "lint"), ("g", "1", "pytest", "suíte"), ("p", "", "coleta", "das fontes"),
              ("g", "0", "config", "om.json"), ("p", "", "monta", "a página"), ("g", "3", "recálculo", "ao centavo"),
              ("g", "4", "JSON e hash", "embutido"), ("g", "5", "dado pessoal", "CPF, favorecido"), ("g", "6", "navegador", "390 e 1280 px")]
    y, gw, pw, gap = 160, 118, 56, 6
    xs, x = [], 40
    for k_, *_ in passos:
        xs.append(x)
        x += (gw if k_ == "g" else pw) + gap
    t1 = [.03 + i * .04 for i in range(10)]
    t2 = [.53 + i * .04 for i in range(10)]
    falha = 8
    for i, ((k_, n, t, s), x) in enumerate(zip(passos, xs)):
        w = gw if k_ == "g" else pw
        if k_ == "p":
            b.append(card(x, y + 18, w, 72, "card2", 14) + txt(x + w / 2, y + 50, t, "s", size=11.5, anchor="middle", w="700", fill=TE)
                     + txt(x + w / 2, y + 66, s, "s", size=11, anchor="middle", fill=TE))
            b.append(f'<path d="M{x - gap} {y + 54} H{x}" style="stroke:{LINE};stroke-width:2"/>')
            continue
        b.append(cardsh(x, y, w, 108, 16))
        mud = [(0, 0), (t1[i], 1), (.5, 0)] + ([(t2[i], 1)] if i < falha else [])
        b.append(f'<rect x="{x}" y="{y}" width="{w}" height="108" rx="16" class="{degraus(D, mud)}" style="fill:{G};fill-opacity:.16;stroke:{G};stroke-opacity:.8;opacity:1"/>')
        if i == falha:
            b.append(f'<g class="ao"><rect x="{x}" y="{y}" width="{w}" height="108" rx="16" class="{degraus(D, [(0, 0), (t2[i], 1), (.99, 0)])}" '
                     f'style="fill:{R};fill-opacity:.2;stroke:{R};stroke-width:2;opacity:0"/></g>')
        cor = B if i < 3 else P
        b.append(dot(x + 24, y + 26, cor, 14) + txt(x + 24, y + 31, n, "n", size=13, anchor="middle"))
        b.append(txt(x + 12, y + 70, t, "h", size=13.5, maxw=w - 16, onde="portões") + txt(x + 12, y + 90, s, "s", size=11.5, maxw=w - 18, onde="portões"))
        if i:
            b.append(f'<path d="M{x - gap} {y + 54} H{x}" style="stroke:{LINE};stroke-width:2"/>')
    b.append(pacote(D, tempos([(xs[0] + 24, y - 6), (xs[9] + gw - 20, y - 6)], t1[0], t1[9] + .01), cor=G, r=5))
    b.append(pacote(D, tempos([(xs[0] + 24, y - 6), (xs[falha] + 60, y - 6)], t2[0], t2[falha] + .005), cor=B, r=5))
    yy = 316
    b.append(card(40, yy, 538, 78, "card", 16, f' style="fill:{G};fill-opacity:.10;stroke:{G};stroke-opacity:.45"') + dot(68, yy + 39, G, 8)
             + txt(88, yy + 34, "todos passam: publica", "h", size=16) + txt(88, yy + 56, "página nova, dados.json e histórico com SHA256SUMS", "s", size=12.5, maxw=480, onde="portões"))
    b.append(f'<g class="ao"><rect x="37" y="{yy - 3}" width="544" height="84" rx="19" class="{degraus(D, [(0, 0), (t1[9] + .03, 1), (.5, 0)])}" style="fill:none;stroke:{G};stroke-width:3;opacity:0"/></g>')
    b.append(card(622, yy, 538, 78, "card", 16, f' style="fill:{R};fill-opacity:.10;stroke:{R};stroke-opacity:.45"') + dot(650, yy + 39, R, 8)
             + txt(670, yy + 34, "um reprova: nada é publicado", "h", size=16) + txt(670, yy + 56, "a página anterior continua no ar, com a data dela", "s", size=12.5, maxw=480, onde="portões"))
    b.append(f'<g class="ao"><rect x="619" y="{yy - 3}" width="544" height="84" rx="19" class="{degraus(D, [(0, 0), (t2[falha] + .03, 1), (.99, 0)])}" style="fill:none;stroke:{R};stroke-width:3;opacity:0"/></g>')
    b.append(txt(40, 300, "Na animação: 1ª rodada, tudo verde e a página sai; 2ª rodada, o portão 5 acha dado pessoal fora do lugar e a página anterior fica.",
                 "s", size=12.5, maxw=1120, onde="portões"))
    b.append(txt(40, 436, "Travas de conteúdo: o número só entra se fechar com o Tesouro Gerencial", "h", size=16))
    tr = [("B1 · empenho", "líquido = item 23", "ao centavo; senão, extrato anterior"),
          ("RPNP por ano", "Σ por UG = item 43", "e Σ531 = Σ631 por NE"),
          ("Aviso 8", "Σ(101 + 102) = item 24", "senão, mantém o arquivo anterior"),
          ("Contratos", "falha numa OMDS: ressalva", "falha em todas: arquivo anterior")]
    for i, (t, a, z) in enumerate(tr):
        x = 40 + i * 282
        b.append(cardsh(x, 454, 270, 96, 16) + txt(x + 18, 484, t, "h", size=15) + txt(x + 18, 508, a, "t", size=13.5, maxw=240, onde="travas")
                 + txt(x + 18, 528, z, "s", size=12, maxw=240, onde="travas"))
        b.append(f'<circle cx="{x + 248}" cy="478" r="6" class="pulse" style="fill:{G};animation-delay:{i * .6}s"/>')
    # par de números que fecha e par que diverge por um centavo (ilustrativo)
    yq = 590
    b.append(txt(40, yq, "Ilustrativo:", "s", size=12.5, w="700"))
    b.append(f'<g class="{degraus(D, [(0, 1), (.5, 0)])}">' + txt(130, yq, "extrato 1.234.567,89 = TG 1.234.567,89", "t", size=13.5)
             + txt(430, yq, "fecha: entra", "ct", size=13, fill=G) + '</g>')
    b.append(f'<g class="ao"><g class="{degraus(D, [(0, 0), (.5, 1)])}" style="opacity:0">' + txt(130, yq, "extrato 1.234.567,89 ≠ TG 1.234.567,90", "t", size=13.5)
             + txt(430, yq, "diferença de R$ 0,01: barrado", "ct", size=13, fill=R) + '</g></g>')
    save("portoes", doc(1200, 614, "Portões antes de publicar: duas rodadas, uma que publica e uma que segura a página anterior",
                        "Os passos na ordem real da montagem: portões 7, 2 e 1, coleta das fontes, portão 0, montagem e portões "
                        "3, 4, 5 e 6. Na primeira rodada todos acendem em verde e a página sai; na segunda o portão 5 reprova e "
                        "a página anterior continua no ar. Embaixo, as quatro travas que conferem os números com o Tesouro "
                        "Gerencial.", "".join(b)))


# ================================================================== 9. contratos: a lista compacta, os cartões e a régua
def _ct(omds):
    return next(o for o in CT["por_omds"] if o["omds"] == omds)


def _rl(x, y, rot, val, cor=None, peso=None, size=12.5, maxw=None, onde="contratos"):
    """Linha «Rótulo · valor» do cartão do contrato: rótulo em cinza, valor na cor do texto (ou do alerta)."""
    st = []
    if cor:
        st.append("fill:%s" % cor)
    if peso:
        st.append("font-weight:%s" % peso)
    v = '<tspan style="%s">%s</tspan>' % (";".join(st), E(val)) if st else E(val)
    return txt(x, y, f'<tspan style="fill:{SUB}">{E(rot)}</tspan> · {v}', "t", size=size, raw=True,
               maxw=maxw, onde=onde)


def contratos():
    D = 16.0
    ag = _ct("AGSP")
    ks = ag["contratos"]
    i1 = next(i for i, k in enumerate(ks) if k["numero"] == "00002/2022" and k["tipo"] == "Contrato")
    k1, k2 = ks[i1], ks[i1 + 1]
    V = k1["vigencia"]
    hoje = dt.date.fromisoformat(CT["data_coleta"][:10])
    assert V["acao"] and V["cor"] == "red" and k1["dias_para_vencer"] <= 90
    limR = sum(1 for k in ks if (k.get("vigencia") or {}).get("acao") and k["vigencia"].get("cor") == "red")
    semF = sum(1 for k in ks if k.get("alertas_resp"))
    b = [head(40, 56, "CONTRATOS · CONTRATOS.GOV.BR · COLETA DE " + hoje.strftime("%d/%m/%Y"),
              "Um toque abre o prazo e quem fiscaliza")]
    # ---------------------------------------------------------------- cartão da OMDS (esquerda)
    X0, W0 = 40, 600
    xl, xr = X0 + 24, X0 + W0 - 24
    y0 = 128
    b.append(cardsh(X0, y0, W0, 806, 20))
    b.append(dot(xl + 6, y0 + 30, COR_OMDS["AGSP"], 6) + txt(xl + 20, y0 + 36, "AGSP", "h", size=17)
             + txt(xl + 20 + largura("AGSP", "h", 17) + 8, y0 + 36, "· UG %s" % ag["ug"], "s", size=13.5))
    b.append(txt(xr, y0 + 36, "o cartão da OMDS na página", "s", size=12, anchor="end", fill=MUT))

    def kv(y, rot, num, cor=None, peq=None, dir_=None, h=40, em=()):
        s = f'<path d="M{xl} {y} H{xr}" style="stroke:{LINE};stroke-width:1"/>'
        s += txt(xl, y + 26, rot, "t", size=14)
        s += txt(xr, y + 28, num, "ct", size=21, fill=cor, anchor="end")
        if dir_:
            s += txt(xr - largura(num, "ct", 21) - 10, y + 27, dir_, "s", size=12, anchor="end")
        if peq:
            s += txt(xl, y + 44, "", "s", size=12)[:-7] + "".join(
                f'<tspan style="fill:{c}">{E(t)}</tspan>' for t, c in peq) + "</text>"
        if em:
            s += anel(D, xl - 10, y + 4, xr - xl + 20, h - 6, cor or B, em, 10)
        return s
    yk = y0 + 52
    b.append(kv(yk, "Vigentes", str(ag["quantidade"]), dir_="teto " + mi(ag["teto_total"])))
    b.append(kv(yk + 40, "Sem gestor ou fiscal titular", str(semF), R, em=[.255, .755]))
    b.append(kv(yk + 80, "No limite legal de vigência", str(ag["no_limite"]), R,
                peq=[("%d em até 90 dias" % limR, R), (" · ", SUB), ("%d depois" % (ag["no_limite"] - limR), O)], h=52,
                em=[.215, .715]))
    yv = yk + 146
    b.append(f'<path d="M{xl} {yv - 12} H{xr}" style="stroke:{LINE};stroke-width:1"/>'
             + txt(xl, yv + 6, "VENCEM EM ATÉ", "k", size=11, ls=1.2))
    bw = (xr - xl - 20) / 3
    for j, (v, rot, cor) in enumerate(((ag["vencem_90"], "90 dias", R), (ag["vencem_180"], "180 dias", O),
                                       (ag["vencem_365"], "365 dias", None))):
        x = xl + j * (bw + 10)
        b.append(card(x, yv + 16, bw, 54, "card2", 12) + txt(x + bw / 2, yv + 44, str(v), "ct", size=21, fill=cor, anchor="middle")
                 + txt(x + bw / 2, yv + 62, rot, "s", size=11.5, anchor="middle"))
    ys = yv + 86
    b.append(card(xl - 8, ys, xr - xl + 16, 34, "chip", 10)
             + f'<path d="M{xl + 6} {ys + 13} l6 6 l6 -6" style="fill:none;stroke:{B};stroke-width:2;stroke-linecap:round"/>'
             + txt(xl + 28, ys + 22, "Ver os %d contratos" % len(ks), "ct", size=13.5, fill=B)
             + txt(xr - 8, ys + 22, "em ordem de vencimento", "s", size=12, anchor="end"))
    b.append(txt(xl, ys + 56, "… %d contratos antes deste" % i1, "s", size=12, fill=MUT))
    # linha do contrato (fechada) e corpo (aberto)
    yc = ys + 68
    fim1 = dt.date.fromisoformat(k1["vigencia_fim"]).strftime("%d/%m/%Y")
    b.append(card(xl - 8, yc, xr - xl + 16, 96, "card2", 12))
    b.append(txt(xl + 4, yc + 24, "%s %s" % (k1["tipo"], k1["numero"]), "ct", size=14.5)
             + txt(xr - 4, yc + 24, rs(k1["valor_global_teto"]), "ct", size=14.5, anchor="end")
             + txt(xl + 4, yc + 44, k1["fornecedor"], "s", size=12, maxw=xr - xl - 8, onde="contratos forn")
             + txt(xl + 4, yc + 62, "vence em %s · faltam %d dias" % (fim1, k1["dias_para_vencer"]), "s", size=12, fill=R)
             + txt(xl + 4, yc + 80, "limite legal de vigência", "s", size=11.5, fill=R, w="700"))
    # toque
    tx, ty = xr - 150, yc + 30
    b.append(f'<g class="ao"><circle cx="{tx}" cy="{ty}" r="16" class="{lampejo(D, [.07, .9], .02, .55)}" style="fill:{FG};opacity:0"/>'
             f'<circle cx="{tx}" cy="{ty}" r="26" class="{lampejo(D, [.08, .91], .02, .35)}" style="fill:none;stroke:{FG};stroke-width:2;opacity:0"/></g>')
    yb = yc + 104
    linhas = []
    yy = yb + 12
    linhas.append(txt(xl + 4, yy, k1["documento"], "s", size=12))
    yy += 18
    linhas.append(txt(xl + 4, yy, k1["objeto"], "s", size=12, maxw=xr - xl - 8, onde="contratos obj"))
    yy += 26
    linhas.append(_rl(xl + 4, yy, "Lei", V["lei"].replace("Lei ", "") + " · " + V["natureza"])
                  + txt(xl + 4 + largura("Lei · " + V["lei"].replace("Lei ", "") + " · " + V["natureza"], "t", 12.5) + 10, yy,
                        V["lei_como"], "s", size=11.5, fill=MUT))
    yy += 20
    linhas.append(_rl(xl + 4, yy, "Termo vigente", V["termo"]))
    yy += 20
    linhas.append(_rl(xl + 4, yy, "Vigência", "desde %s · %d de %d meses" % (V["inicio"], V["meses_corridos"], V["meses_total"])))
    yy += 20
    linhas.append(_rl(xl + 4, yy, "Limite", V["limite"], cor=R, peso="600", maxw=xr - xl - 8, onde="contratos lim"))
    sit = V["situacao"][0].upper() + V["situacao"][1:]
    corte = sit.index(" (até 12 meses)")
    yy += 17
    linhas.append(txt(xl + 4, yy, sit[:corte], "s", size=11.5, fill=R, w="600", maxw=xr - xl - 8, onde="contratos sit"))
    yy += 15
    linhas.append(txt(xl + 4, yy, sit[corte + 1:], "s", size=11.5, fill=R, w="600"))
    yy += 15
    linhas.append(txt(xl + 4, yy, V["base"], "s", size=11.5, fill=MUT, maxw=xr - xl - 8, onde="contratos base"))
    yy += 15
    linhas.append(txt(xl + 4, yy, "Conferir: água e esgoto: o item 1.1 do Anexo IX da IN 5/2017 admite prazo…", "s", size=11.5,
                      fill=MUT, maxw=xr - xl - 8, onde="contratos conf"))
    yy += 26
    rs_ = {r["papel"]: r for r in k1["responsaveis"]}
    assert rs_["Gestor"].get("nome") and not rs_["Fiscal técnico"].get("nome") and not rs_["Fiscal administrativo"].get("nome")
    linhas.append(txt(xl + 4, yy, "Gestor ·", "t", size=12.5, fill=SUB)
                  + f'<rect x="{xl + 62}" y="{yy - 10}" width="150" height="11" rx="5.5" style="fill:{FG};opacity:.16"/>'
                  + f'<rect x="{xl + 218}" y="{yy - 10}" width="96" height="11" rx="5.5" style="fill:{FG};opacity:.10"/>'
                  + txt(xl + 324, yy, "nome e BI, encobertos na figura", "s", size=11, fill=MUT))
    yy += 20
    linhas.append(_rl(xl + 4, yy, "Fiscal técnico", rs_["Fiscal técnico"]["motivo"], cor=R, peso="600"))
    yy += 20
    linhas.append(_rl(xl + 4, yy, "Fiscal administrativo", rs_["Fiscal administrativo"]["motivo"]))
    Hb = yy + 14 - yb
    corpo = card(xl - 8, yb - 4, xr - xl + 16, Hb + 4, "card2", 12) + "".join(linhas)
    abre = anim([(0, "opacity:0;transform:scaleY(.2)"), (.085, "opacity:0;transform:scaleY(.2)"), (.12, "opacity:1;transform:scaleY(1)"),
                 (.885, "opacity:1;transform:scaleY(1)"), (.915, "opacity:0;transform:scaleY(.2)"), (1, "opacity:0;transform:scaleY(.2)")],
                D, "ease-out")
    b.append(f'<g class="{abre}" style="transform-origin:{xl}px {yb - 4}px">{corpo}</g>')
    # as linhas do corpo acendem uma a uma na 1ª abertura
    # contrato seguinte: sobe quando a linha está fechada
    y2 = yb + Hb + 10
    fim2 = dt.date.fromisoformat(k2["vigencia_fim"]).strftime("%d/%m/%Y")
    cor2 = R if k2["dias_para_vencer"] <= 90 else (O if k2["dias_para_vencer"] <= 180 else SUB)
    sobe = anim([(0, "transform:translateY(-%spx)" % nf(Hb + 8)), (.085, "transform:translateY(-%spx)" % nf(Hb + 8)),
                 (.12, "transform:translateY(0px)"), (.885, "transform:translateY(0px)"),
                 (.915, "transform:translateY(-%spx)" % nf(Hb + 8)), (1, "transform:translateY(-%spx)" % nf(Hb + 8))], D, "ease-out")
    b.append(f'<g class="{sobe}">' + card(xl - 8, y2, xr - xl + 16, 76, "card2", 12)
             + txt(xl + 4, y2 + 24, "%s %s" % (k2["tipo"], k2["numero"]), "ct", size=14.5)
             + txt(xr - 4, y2 + 24, rs(k2["valor_global_teto"]), "ct", size=14.5, anchor="end")
             + txt(xl + 4, y2 + 44, k2["fornecedor"], "s", size=12, maxw=xr - xl - 8, onde="contratos forn")
             + txt(xl + 4, y2 + 62, "vence em %s · faltam %d dias" % (fim2, k2["dias_para_vencer"]), "s", size=12, fill=cor2) + "</g>")
    # ligações do corpo aos contadores (com movimento): Limite -> «No limite», Fiscal técnico -> «Sem gestor ou fiscal»
    ylim = yb + 12 + 18 + 26 + 20 + 20 + 20
    yfis = yy - 20
    for (ya, yt, a, cor) in ((ylim - 4, yk + 80 + 26, .17, R), (yfis - 4, yk + 40 + 26, .21, R)):
        pts = [(xr - 6, ya), (xr + 10, ya), (xr + 10, yt), (xr - 40, yt)]
        b.append(pacote(D, tempos(pts, a, a + .045), cor=cor, r=4.5))
        b.append(pacote(D, tempos(pts, a + .5, a + .545), cor=cor, r=4.5))
    # ---------------------------------------------------------------- contadores das três OMDS (direita, em cima)
    X1, W1 = 668, 492
    b.append(cardsh(X1, y0, W1, 382, 20))
    b.append(txt(X1 + 20, y0 + 32, "Os três cartões, lado a lado", "h", size=15.5))
    cols = {"DF": X1 + 292, "AGR": X1 + 372, "AGSP": X1 + 452}
    for om, cx in cols.items():
        b.append(txt(cx, y0 + 60, om, "ct", size=12.5, anchor="middle", fill=COR_OMDS[om]))
    # destaque da coluna AGSP (a do cartão aberto)
    b.append(f'<rect x="{cols["AGSP"] - 36}" y="{y0 + 44}" width="72" height="288" rx="12" style="fill:{COR_OMDS["AGSP"]};opacity:.08"/>')
    om_ = {o["omds"]: o for o in CT["por_omds"]}

    def red(o):
        return sum(1 for k in o["contratos"] if (k.get("vigencia") or {}).get("acao") and k["vigencia"].get("cor") == "red")

    def sem(o):
        return sum(1 for k in o["contratos"] if k.get("alertas_resp"))

    def nat(o, n):
        return sum(1 for k in o["contratos"] if (k.get("vigencia") or {}).get("natureza", "").replace(" (presumida)", "") == n)

    def lei(o, n):
        return sum(1 for k in o["contratos"] if (k.get("vigencia") or {}).get("lei") == n)
    rows = [("Vigentes", lambda o: (str(o["quantidade"]), None)),
            ("Sem gestor ou fiscal titular", lambda o: (str(sem(o)), R if sem(o) else MUT)),
            ("No limite legal de vigência", lambda o: (str(o["no_limite"]), (R if red(o) else O) if o["no_limite"] else MUT)),
            ("Vencem em até 90 dias", lambda o: (str(o["vencem_90"]), R if o["vencem_90"] else MUT)),
            ("até 180 dias", lambda o: (str(o["vencem_180"]), O if o["vencem_180"] else MUT)),
            ("até 365 dias", lambda o: (str(o["vencem_365"]), None)),
            ("Lei 14.133 · Lei 8.666", lambda o: ("%d · %d" % (lei(o, "Lei 14.133/21"), lei(o, "Lei 8.666/93")), None)),
            ("Nota «Conferir» no cartão", lambda o: (str(sum(1 for k in o["contratos"] if (k.get("vigencia") or {}).get("conferir"))), None))]
    yr = y0 + 66
    for j, (rot, f) in enumerate(rows):
        y = yr + j * 28
        b.append(f'<path d="M{X1 + 20} {y} H{X1 + W1 - 20}" style="stroke:{LINE};stroke-width:1;opacity:.7"/>'
                 + txt(X1 + 20, y + 19, rot, "t", size=13, maxw=230, onde="contratos linhas"))
        for jj, (om, cx) in enumerate(cols.items()):
            v, cor = f(om_[om])
            k_ = anim([(0, "opacity:0;transform:translateY(8px)"), (.02 + j * .012 + jj * .006, "opacity:0;transform:translateY(8px)"),
                       (.05 + j * .012 + jj * .006, "opacity:1;transform:translateY(0px)"), (.95, "opacity:1;transform:translateY(0px)"),
                       (.985, "opacity:0;transform:translateY(0px)")], D, "ease-out")
            b.append(f'<g class="{k_}">' + txt(cx, y + 20, v, "ct", size=14, fill=cor, anchor="middle") + "</g>")
    y = yr + len(rows) * 28
    b.append(f'<path d="M{X1 + 20} {y} H{X1 + W1 - 20}" style="stroke:{LINE};stroke-width:1;opacity:.7"/>')
    # natureza: barra empilhada por OMDS
    yn = y + 14
    NAT = [("serviço contínuo", B, "contínuo"), ("escopo", TE, "escopo"), ("serviço público em monopólio", GR, "monopólio"),
           ("escopo (art. 108)", P, "art. 108")]
    b.append(txt(X1 + 20, yn + 12, "Natureza", "t", size=13))
    for om, cx in cols.items():
        o = om_[om]
        tot = len(o["contratos"])
        x = cx - 34
        for n, cor, _ in NAT:
            q = nat(o, n)
            if q:
                w = 68 * q / tot
                b.append(f'<rect x="{nf(x)}" y="{yn}" width="{nf(max(w - 1.5, 1.5))}" height="16" rx="3" style="fill:{cor};opacity:.9"/>')
                x += w
    xx = X1 + 20
    yl = yn + 38
    legs = []
    for n, cor, rot in NAT:
        qs = "/".join(str(nat(om_[om], n)) for om in cols)
        legs.append((cor, "%s %s" % (rot, qs)))
    for j, (cor, t) in enumerate(legs):
        xx = X1 + 20 + (j % 2) * 200
        yy3 = yl + (j // 2) * 18
        b.append(dot(xx + 5, yy3 - 4, cor, 4.5) + txt(xx + 14, yy3, t, "s", size=11.5, maxw=180, onde="contratos nat"))
    b.append(txt(X1 + W1 - 20, yl, "DF/AGR/AGSP", "s", size=11, fill=MUT, anchor="end")
             + txt(X1 + W1 - 20, yl + 18, "zerado, o contador some", "s", size=11, fill=MUT, anchor="end"))
    # ---------------------------------------------------------------- régua do limite (direita, embaixo)
    Y2 = y0 + 396
    H2 = 806 - 396
    b.append(cardsh(X1, Y2, W1, H2, 20))
    b.append(txt(X1 + 20, Y2 + 32, "A régua do limite, num exemplo", "h", size=15.5)
             + txt(X1 + 20, Y2 + 52, "serviço contínuo da Lei 8.666, assinado por 12 meses", "s", size=12.5))
    ax0, ax1, M = X1 + 24, X1 + W1 - 24, 84
    XM = lambda m: ax0 + (ax1 - ax0) * m / M  # noqa: E731
    yz = Y2 + 90
    b.append(f'<rect x="{nf(XM(0))}" y="{yz}" width="{nf(XM(60) - XM(0))}" height="12" rx="6" class="trk"/>'
             f'<rect x="{nf(XM(60))}" y="{yz}" width="{nf(XM(72) - XM(60))}" height="12" style="fill:{O};opacity:.28"/>'
             f'<rect x="{nf(XM(72))}" y="{yz}" width="{nf(XM(84) - XM(72))}" height="12" rx="0" style="fill:{R};opacity:.22"/>')
    b.append(txt(XM(30), yz - 8, "prorrogação ordinária", "s", size=11.5, anchor="middle")
             + txt(XM(66), yz - 8, "excepcional", "s", size=11, anchor="middle", fill=O, w="700")
             + txt(XM(78), yz - 8, "além", "s", size=11, anchor="middle", fill=R, w="700"))
    for m in range(0, M + 1, 12):
        cor = O if m == 60 else (R if m == 72 else MUT)
        b.append(f'<path d="M{nf(XM(m))} {yz + 14} V{yz + 76}" style="stroke:{cor};stroke-width:1;stroke-dasharray:2 3;opacity:.8"/>'
                 + txt(XM(m), yz + 92, str(m), "s", size=11.5, anchor="middle", fill=cor, w="700" if m in (60, 72) else None))
    b.append(txt(XM(M), yz + 110, "meses desde o início", "s", size=11, anchor="end", fill=MUT))
    # segmentos do termo: original, 4 aditivos e a excepcional
    yseg = yz + 30
    SEG = [(0, 12, "original", B, .04), (12, 24, "TA 1", B, .14), (24, 36, "TA 2", B, .24), (36, 48, "TA 3", B, .34),
           (48, 60, "TA 4", O, .44), (60, 72, "excepc.", O, .68)]
    for (a, z, rot, cor, t) in SEG:
        w = XM(z) - XM(a) - 3
        dentro = (f'<rect x="{nf(XM(a) + 1.5)}" y="{yseg}" width="{nf(w)}" height="30" rx="7" '
                  + (f'style="fill:{cor};opacity:.92"/>' if z <= 60 else f'style="fill:{cor};fill-opacity:.25;stroke:{cor};stroke-width:1.6;stroke-dasharray:4 3"/>')
                  + txt(XM(a) + 1.5 + w / 2, yseg + 19.5, rot, "ct", size=11, anchor="middle", fill="#ffffff" if z <= 60 else cor,
                        maxw=w - 6, onde="régua seg"))
        if z <= 60:  # parado: até o TA 4
            b.append(f'<g class="{degraus(D, [(0, 0), (t, 1), (.95, 0)])}" style="opacity:1">{dentro}</g>')
        else:
            b.append(f'<g class="ao"><g class="{degraus(D, [(0, 0), (t, 1), (.95, 0)])}" style="opacity:0">{dentro}</g></g>')
        b.append(f'<g class="ao"><rect x="{nf(XM(a))}" y="{yseg - 3}" width="{nf(w + 3)}" height="36" rx="9" class="{lampejo(D, [t + .01], .02)}" '
                 f'style="fill:none;stroke:{FG};stroke-width:2;opacity:0"/></g>')
    # «fim do termo»: marcador que anda com os aditivos
    fims = [(.04, 12), (.14, 24), (.24, 36), (.34, 48), (.44, 60), (.68, 72)]
    mv = anim([(0, "transform:translateX(%spx)" % nf(XM(12)))] + sum(
        [[(t - .0006, "transform:translateX(%spx)" % nf(XM(fims[i - 1][1] if i else 12))), (t + .02, "transform:translateX(%spx)" % nf(XM(m)))]
         for i, (t, m) in enumerate(fims)], []) + [(.95, "transform:translateX(%spx)" % nf(XM(72))), (.97, "transform:translateX(%spx)" % nf(XM(12)))],
        D, "ease-out")
    marc = (f'<path d="M0 {yseg - 6} V{yseg + 38}" style="stroke:{FG};stroke-width:2"/>'
            f'<path d="M-5 {yseg - 12} h10 l-5 6z" style="fill:{FG}"/>')
    b.append(f'<g class="{mv}" style="transform:translateX({nf(XM(60))}px)">{marc}</g>')
    # o que o cartão diz em cada fase
    yt = yz + 126
    fases = [(0, .44, B, "Limite · cabe prorrogação ordinária", "", "a linha «Limite» fica na cor do texto; o contrato não entra no contador", None),
             (.44, .68, O, "Limite · 60 meses ao fim deste termo:", "depois, só a excepcional (até 12 meses) ou contratação nova",
              "marca «limite legal de vigência» e +1 em «No limite legal de vigência»", True),
             (.68, .95, O, "Limite · em prorrogação excepcional:", "ao fim, só contratação nova",
              "segue no contador; além de 72 meses, a situação pede «conferir»", None)]
    for a, z, cor, l1, l2, l3, parado in fases:
        cf = cor if cor != B else TXT
        g = (txt(X1 + 24, yt, l1, "t", size=13.5, fill=cf, w="700" if cor != B else None, maxw=W1 - 48, onde="régua fase")
             + (txt(X1 + 24, yt + 19, l2, "t", size=12.5, fill=cf, w="600", maxw=W1 - 48, onde="régua fase") if l2 else "")
             + txt(X1 + 24, yt + (40 if l2 else 21), l3, "s", size=11.5, maxw=W1 - 48, onde="régua fase"))
        k_ = degraus(D, [(0, 0), (a, 1), (z, 0)] if a > 0 else [(0, 1), (z, 0), (.97, 1)])
        if parado:
            b.append(f'<g class="{k_}" style="opacity:1">{g}</g>')
        else:
            b.append(f'<g class="ao"><g class="{k_}" style="opacity:0">{g}</g></g>')
    # regras de cor
    yc2 = yt + 68
    b.append(f'<path d="M{X1 + 20} {yc2 - 18} H{X1 + W1 - 20}" style="stroke:{LINE};stroke-width:1"/>'
             + txt(X1 + 20, yc2, "CORES NA LISTA", "k", size=11, ls=1.2))
    regras_ = [(R, "vence em até 90 dias · Limite a 90 dias ou menos do fim"),
               (R, "do termo, ou além do teto · amparo a conferir · sem titular"),
               (O, "vence de 91 a 180 dias · Limite nos demais casos"),
               (O, "natureza presumida")]
    for j, (cor, t) in enumerate(regras_):
        yy2 = yc2 + 22 + j * 19
        if j in (0, 2):
            b.append(dot(X1 + 26, yy2 - 4, cor, 5))
        b.append(txt(X1 + 40, yy2, t, "s", size=12, maxw=W1 - 60, onde="contratos cores"))
    b.append(txt(X1 + 40, yc2 + 22 + 4 * 19 + 2, "Cor e negrito só nos alertas; o resto na cor do texto.", "s", size=11.5, fill=MUT))
    # rodapé
    b.append(txt(40, 960, "Lista e contadores: coleta de %s (dados/contratos/contratos.json). Limite e cores: motor/gof_vigencia.py e "
                 "motor/gof_painel_v24.js." % hoje.strftime("%d/%m/%Y"), "s", size=12, maxw=1120, onde="contratos rodapé"))
    save("contratos", doc(1200, 984, "Contratos: a lista compacta, os cartões das três OMDS e a régua do limite legal",
                          "Um toque abre a linha do Contrato %s do AGSP, que vence em %s, e mostra documento, objeto, Lei, "
                          "Termo vigente, Vigência, Limite em vermelho e os responsáveis, com o fiscal técnico não cadastrado. "
                          "À direita, os contadores dos cartões da DF, do AGR e do AGSP e, embaixo, a régua de um serviço contínuo "
                          "da Lei 8.666 em que cada aditivo empurra o fim até os 60 meses e a excepcional."
                          % (k1["numero"], fim1), "".join(b), glow=("TE", "R")))


# ================================================================== 10. ciclo-contrato: da coleta ao alerta, e de volta à tabela
def ciclo_contrato():
    D = 16.0
    b = [head(40, 56, "CONTRATOS · O CICLO DE UM CONTRATO NO PAINEL", "Da coleta ao alerta, e de volta à tabela")]

    def caixa(x, y, w, h, cor, titulo, sub=None, em=()):
        s = cardsh(x, y, w, h, 18) + f'<rect x="{nf(x)}" y="{nf(y + 14)}" width="4" height="{nf(h - 28)}" rx="2" style="fill:{cor}"/>'
        if em:
            s += anel(D, x, y, w, h, cor, em, 18)
        s += txt(x + 20, y + 30, titulo, "h", size=16, maxw=w - 30, onde="ciclo tít")
        if sub:
            s += txt(x + 20, y + 50, sub, "s", size=12, maxw=w - 30, onde="ciclo sub")
        return s
    # 1 · coleta
    b.append(caixa(40, 128, 200, 190, TE, "Coleta", "a cada montagem", em=[.01, .51]))
    for j, t in enumerate(["Contratos.gov.br", "API pública, sem chave", "contrato e histórico", "de termos", "responsáveis ativos"]):
        b.append(txt(60, 200 + j * 21, t, "t" if j == 0 else "s", size=13 if j == 0 else 12, w="700" if j == 0 else None,
                     maxw=170, onde="ciclo coleta"))
    # 2 · natureza
    xn, yn, wn = 280, 128, 320
    b.append(caixa(xn, yn, wn, 268, P, "Natureza do objeto", "contínuo, escopo, art. 108 ou monopólio"))
    ramos = [(G, "na tabela", "config/contratos_natureza.json", "conferida por auditor independente", [.6, 1.1]),
             (O, "fora da tabela", "presumida pelo objeto e pelo amparo", "marca laranja e nota «Conferir»", [.075, .575]),
             (R, "sem lei identificada", "o Limite diz «natureza a classificar»", "e sai a linha vermelha do amparo", [])]
    for j, (cor, t, l1, l2, em) in enumerate(ramos):
        y = yn + 66 + j * 64
        b.append(card(xn + 16, y, wn - 32, 58, "card2", 12) + dot(xn + 32, y + 15, cor, 5)
                 + txt(xn + 44, y + 19, t, "ct", size=13, fill=cor)
                 + txt(xn + 44, y + 36, l1, "s", size=11.5, maxw=wn - 70, onde="ciclo ramo")
                 + txt(xn + 44, y + 51, l2, "s", size=11.5, maxw=wn - 70, onde="ciclo ramo"))
        if em:
            b.append(anel(D, xn + 16, y, wn - 32, 58, cor, [e for e in em if e < 1], 12))
    # a marca presumida some quando a tabela recebe o contrato; «conferida» acende
    yb_ = yn + 66 + 64 + 15
    b.append(f'<g class="ao"><g class="{degraus(D, [(0, 0), (.075, 1), (.6, 0)])}" style="opacity:0">'
             + card(xn + wn - 130, yb_ - 12, 118, 22, "chip", 11) + txt(xn + wn - 71, yb_ + 3, "natureza presumida", "s", size=10.5, fill=O, w="700",
                                                                       anchor="middle") + "</g></g>")
    ya_ = yn + 66 + 15
    b.append(f'<g class="ao"><g class="{degraus(D, [(0, 0), (.6, 1), (.95, 0)])}" style="opacity:0">'
             + card(xn + wn - 100, ya_ - 12, 88, 22, "chip", 11) + txt(xn + wn - 56, ya_ + 3, "conferida", "s", size=10.5, fill=G, w="700",
                                                                      anchor="middle") + "</g></g>")
    # 3 · régua com o cursor «hoje»
    xr0, yr0, wr = 640, 128, 520
    b.append(caixa(xr0, yr0, wr, 268, B, "Régua de vigência", "exemplo: contínuo da Lei 8.666 no termo que chega aos 60 meses"))
    xa, xb = xr0 + 30, xr0 + wr - 50
    DM = 300
    XD = lambda d: xb - (xb - xa) * d / DM  # noqa: E731
    yax = yr0 + 124
    b.append(f'<rect x="{nf(xa)}" y="{yax - 6}" width="{nf(XD(180) - xa)}" height="12" rx="6" class="trk"/>'
             f'<rect x="{nf(XD(180))}" y="{yax - 6}" width="{nf(XD(90) - XD(180))}" height="12" style="fill:{O};opacity:.35"/>'
             f'<rect x="{nf(XD(90))}" y="{yax - 6}" width="{nf(xb - XD(90))}" height="12" style="fill:{R};opacity:.35"/>')
    for d in (300, 240, 180, 120, 90, 60, 30, 0):
        cor = O if d == 180 else (R if d == 90 else MUT)
        b.append(f'<path d="M{nf(XD(d))} {yax + 8} V{yax + 14}" style="stroke:{cor};stroke-width:1.4"/>'
                 + txt(XD(d), yax + 28, str(d), "s", size=11, anchor="middle", fill=cor, w="700" if d in (90, 180) else None))
    b.append(txt(xa, yax + 46, "dias até o fim do termo", "s", size=11, fill=MUT)
             + f'<path d="M{nf(xb)} {yax - 22} V{yax + 8}" style="stroke:{FG};stroke-width:2.4"/>'
             + txt(xb + 6, yax - 26, "fim", "ct", size=11.5, anchor="middle"))
    # cursor
    f = lambda d: .14 + (.62 - .14) * (240 - d) / 210  # noqa: E731
    mv = anim([(0, "transform:translateX(%spx)" % nf(XD(240))), (.14, "transform:translateX(%spx)" % nf(XD(240))),
               (.62, "transform:translateX(%spx)" % nf(XD(30))), (.95, "transform:translateX(%spx)" % nf(XD(30))),
               (.98, "transform:translateX(%spx)" % nf(XD(240)))], D, "linear")
    cur = (f'<path d="M0 {yax - 30} V{yax + 8}" style="stroke:{CURB};stroke-width:2"/>'
           f'<rect x="-24" y="{yax - 50}" width="48" height="20" rx="10" style="fill:{CURB}"/>'
           f'<text x="0" y="{yax - 36}" text-anchor="middle" style="font-size:11.5px;font-weight:700;fill:{CURT}">hoje</text>')
    b.append(f'<g class="{mv}" style="transform:translateX({nf(XD(30))}px)">{cur}</g>')
    # as duas linhas do cartão, com a cor que muda
    yl1, yl2 = yr0 + 196, yr0 + 222
    passos = [240, 210, 180, 150, 120, 90, 60, 30]

    def faixa_vence(d):
        return R if d <= 90 else (O if d <= 180 else TXT)
    for j, d in enumerate(passos):
        a = f(d) if j else 0
        z = f(passos[j + 1]) if j + 1 < len(passos) else .95
        corv, corl = faixa_vence(d), (R if d <= 90 else O)
        g = (txt(xr0 + 20, yl1, f'<tspan style="fill:{SUB}">vence em dd/mm/aaaa · </tspan><tspan style="fill:{corv};font-weight:{700 if corv != TXT else 400}">faltam {d} dias</tspan>',
                 "t", size=13, raw=True)
             + txt(xr0 + 20, yl2, f'<tspan style="fill:{SUB}">Limite · </tspan><tspan style="fill:{corl};font-weight:700">60 meses ao fim deste termo</tspan>',
                   "t", size=13, raw=True))
        if d == 30:
            b.append(f'<g class="{degraus(D, [(0, 0), (a, 1), (.95, 0)])}" style="opacity:1">{g}</g>')
        else:
            mud = [(0, 1), (z, 0), (.95, 1)] if j == 0 else [(0, 0), (a, 1), (z, 0)]
            b.append(f'<g class="ao"><g class="{degraus(D, mud)}" style="opacity:0">{g}</g></g>')
    b.append(txt(xr0 + 20, yr0 + 250, "cores: vence laranja até 180 e vermelho até 90; Limite vermelho até 90", "s", size=11,
                 fill=MUT, maxw=wr - 40, onde="ciclo régua"))
    # 4 · cartão da OMDS
    xc, yc, wc = 640, 432, 520
    b.append(caixa(xc, yc, wc, 176, O, "Cartão da OMDS", "o contrato entra nos contadores (ilustrativo: um contrato)"))
    b.append(txt(xc + 20, yc + 100, "No limite legal", "t", size=13.5) + txt(xc + 20, yc + 118, "de vigência", "t", size=13.5))
    nk = degraus(D, [(0, 0), (.14, 1), (.95, 0)])
    b.append(f'<g class="{nk}" style="opacity:1">'
             f'<text x="{xc + 200}" y="{yc + 116}" text-anchor="end" class="ct {degraus(D, [(0, O), (f(90), R), (.95, O)], "fill")}" style="font-size:30px;fill:{R}">1</text></g>')
    bw = 80
    b.append(f'<path d="M{xc + 226} {yc + 80} V{yc + 152}" style="stroke:{LINE};stroke-width:1"/>'
             + txt(xc + 250, yc + 86, "VENCEM EM ATÉ", "k", size=10.5, ls=1.2))
    for j, (dd, rot, cor) in enumerate(((90, "90 dias", R), (180, "180 dias", O), (365, "365 dias", TXT))):
        x = xc + 250 + j * (bw + 10)
        t = f(min(dd, 240)) if dd < 240 else .14
        b.append(card(x, yc + 96, bw, 56, "card2", 12) + anel(D, x, yc + 96, bw, 56, cor if cor != TXT else B, [t + .005], 12)
                 + f'<g class="{degraus(D, [(0, 0), (t, 1), (.95, 0)])}" style="opacity:1">'
                 + txt(x + bw / 2, yc + 124, "1", "ct", size=20, fill=cor, anchor="middle") + "</g>"
                 + txt(x + bw / 2, yc + 143, rot, "s", size=11.5, anchor="middle"))
    # 5 · rotina semanal
    xs_, ys_, ws_ = 280, 432, 320
    b.append(caixa(xs_, ys_, ws_, 176, G, "Rotina semanal", "segunda-feira, para os presumidos"))
    etapas = [("contratos_a_classificar.py lista", .34), ("pull request em rascunho", .42), ("o responsável aprova", .52)]
    for j, (t, tt) in enumerate(etapas):
        y = ys_ + 74 + j * 32
        b.append(f'<circle cx="{xs_ + 32}" cy="{y + 8}" r="9" style="fill:{PANEL};stroke:{G};stroke-width:1.6"/>'
                 + txt(xs_ + 32, y + 12, str(j + 1), "ct", size=11, anchor="middle", fill=G)
                 + f'<circle cx="{xs_ + 32}" cy="{y + 8}" r="9" class="{degraus(D, [(0, 0), (tt, 1), (.95, 0)])}" style="fill:{G};opacity:1"/>'
                 + f'<text x="{xs_ + 32}" y="{y + 12}" text-anchor="middle" class="n {degraus(D, [(0, 0), (tt, 1), (.95, 0)])}" style="font-size:11px;opacity:1">{j + 1}</text>'
                 + txt(xs_ + 50, y + 13, t, "t", size=13, maxw=ws_ - 70, onde="ciclo rotina"))
    # ligações
    lig = [[(240, 200), (280, 200)],                                  # coleta -> natureza
           [(600, 240), (640, 240)],                                  # natureza -> régua
           [(900, 396), (900, 432)],                                  # régua -> cartão
           [(xn + wn - 40, yn + 268), (xn + wn - 40, 432)],           # presumida -> rotina
           [(xn + 40, 432), (xn + 40, yn + 268)]]                     # rotina -> tabela
    for pts in lig:
        b.append(linha(pts))
    b.append(txt(xn + wn - 34, 420, "segunda", "s", size=11, fill=MUT) + txt(xn + 46, 420, "aprovado", "s", size=11, fill=MUT))
    # pacotes
    b.append(pacote(D, tempos([(140, 200), (280, 200), (xn + 40, yb_ + 25)], .0, .075), cor=TE, r=5.5))
    b.append(pacote(D, tempos([(xn + wn - 16, yb_ + 25), (620, yb_ + 25), (620, 240), (660, 240)], .08, .14), cor=O, r=5.5))
    b.append(pacote(D, tempos([(xn + wn - 40, yn + 268), (xn + wn - 40, ys_ + 10)], .30, .34), cor=O, r=5))
    b.append(pacote(D, tempos([(xn + 40, ys_ + 10), (xn + 40, yn + 264), (xn + 8, yn + 256), (xn + 8, ya_ + 4), (xn + 18, ya_ + 4)], .54, .6), cor=G, r=5))
    b.append(pacote(D, tempos([(900, 396), (900, yc + 20)], .15, .2), cor=O, r=5))
    b.append(pacote(D, tempos([(900, 396), (900, yc + 20)], f(90), f(90) + .05), cor=R, r=5))
    # rodapé
    b.append(txt(40, 644, "Em 30/11/2026, os 128 contratos vigentes estavam na tabela: nenhum presumido. A rotina não grava nada sozinha: "
                 "lista e propõe; quem aprova é o responsável.", "s", size=12.5, maxw=1120, onde="ciclo rodapé"))
    b.append(txt(40, 664, "Regras: motor/gof_vigencia.py (presumir, limite) e motor/gof_painel_v24.js (cores da lista e do cartão).", "s",
                 size=12, fill=MUT, maxw=1120, onde="ciclo rodapé"))
    save("ciclo-contrato", doc(1200, 690, "O ciclo de um contrato no painel: coleta, natureza, régua, cartão e rotina semanal",
                               "O contrato coletado no Contratos.gov.br recebe a natureza da tabela ou, fora dela, uma natureza "
                               "presumida pelo objeto e pelo amparo. Na régua, o cursor hoje se aproxima do fim do termo: o vencimento "
                               "fica laranja a 180 dias e vermelho a 90, e o Limite passa de laranja a vermelho a 90 dias. O cartão da "
                               "OMDS conta o contrato. Na segunda, a rotina semanal lista os presumidos e propõe a inclusão na tabela "
                               "num pull request que o responsável aprova.", "".join(b), glow=("P", "O")))


# ================================================================== SECURITY: desenhos de apoio (sem emoji)
def escudo(x, y, cor, s=1.0, cheio=True):
    d = (f"M{nf(x)} {nf(y - 13 * s)} L{nf(x + 11 * s)} {nf(y - 9 * s)} V{nf(y)} "
         f"C{nf(x + 11 * s)} {nf(y + 7 * s)} {nf(x + 5 * s)} {nf(y + 11 * s)} {nf(x)} {nf(y + 14 * s)} "
         f"C{nf(x - 5 * s)} {nf(y + 11 * s)} {nf(x - 11 * s)} {nf(y + 7 * s)} {nf(x - 11 * s)} {nf(y)} V{nf(y - 9 * s)} Z")
    st = f"fill:{cor};fill-opacity:{'.9' if cheio else '.15'};stroke:{cor};stroke-width:1.6"
    chk = (f'<path d="M{nf(x - 5 * s)} {nf(y)} l{nf(3.6 * s)} {nf(3.8 * s)} l{nf(6.6 * s)} {nf(-7.6 * s)}" '
           f'style="fill:none;stroke:{PANEL if cheio else cor};stroke-width:{nf(2.2 * s)};stroke-linecap:round;stroke-linejoin:round"/>')
    return f'<path d="{d}" style="{st}"/>' + chk


def xis(x, y, cor, r=6, w=2.6):
    return (f'<path d="M{nf(x - r)} {nf(y - r)} L{nf(x + r)} {nf(y + r)} M{nf(x + r)} {nf(y - r)} L{nf(x - r)} {nf(y + r)}" '
            f'style="fill:none;stroke:{cor};stroke-width:{w};stroke-linecap:round"/>')


def selo(x, y, n, cor=None):
    cor = cor or G
    return (f'<circle cx="{nf(x)}" cy="{nf(y)}" r="11" style="fill:{PANEL};stroke:{cor};stroke-width:1.8"/>'
            + txt(x, y + 4.5, n, "ct", size=12, fill=cor, anchor="middle"))


# ================================================================== 11. fronteiras: zonas, travessias e ataques barrados
def fronteiras():
    D = 14.0
    b = [head(40, 56, "MODELO DE AMEAÇAS · FRONTEIRAS DE CONFIANÇA", "Onde o dado cruza, o que o protege")]
    zonas = [(40, 128, 262, 452, "A · FONTES EXTERNAS", GR), (332, 128, 268, 214, "B · CONTA GOOGLE · PRIVADO", TE),
             (630, 128, 290, 452, "C · GITHUB ACTIONS · EFÊMERO", B), (950, 128, 210, 452, "D · PÚBLICO", P)]
    for x, y, w, h, rot, cor in zonas:
        b.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" class="zone" style="fill:{cor};stroke:{cor};stroke-opacity:.55"/>'
                 + txt(x + 16, y + 26, rot, "k", size=11, ls=1.2, fill=cor, maxw=w - 24, onde="zona"))
    tA, tB, tD, tM, tP, tG = .03, .12, .2, .3, .4, .5

    def no(x, y, w, t, s, cor, em=()):
        r = cardsh(x, y, w, 62, 12)
        if em:
            r += anel(D, x, y, w, 62, cor, em, 12)
        return (r + dot(x + 16, y + 22, cor, 5) + txt(x + 28, y + 27, t, "h", size=14, maxw=w - 38, onde="fronteiras nó")
                + txt(x + 16, y + 47, s, "s", size=11.5, maxw=w - 26, onde="fronteiras nó"))
    b.append(no(56, 166, 230, "Tesouro Gerencial", "CSV por e-mail, com CPF inteiro", R, [tA]))
    b.append(no(56, 378, 230, "Contratos.gov.br", "API pública, sem chave", O, [tA + .06]))
    b.append(no(56, 466, 230, "Portal da Transparência", "API com chave de consulta", GR, [tA + .06]))
    b.append(no(348, 166, 236, "Ponte TG DF", "Apps Script · token de disparo", TE, [tB]))
    b.append(no(348, 256, 236, "Drive privado", "texto livre fica aqui", GR, [tD]))
    b.append(no(646, 166, 258, "Montagem (runner)", "disparo ou agenda", B, [tB + .03]))
    b.append(no(646, 256, 258, "Motor", "2 segredos, só de leitura", B, [tM]))
    b.append(no(646, 378, 258, "Config e sete portões", "verificador e navegador", P, [tP]))
    b.append(no(646, 466, 258, "main protegida", "ruleset: sem force push", GR))
    b.append(no(966, 378, 178, "Página", "sem pedido externo", P, [tG]))
    b.append(no(966, 466, 178, "Repositório", "código, JSON, histórico", GR))
    lig = [[(286, 197), (348, 197)], [(584, 197), (646, 197)], [(466, 228), (466, 256)], [(584, 287), (646, 287)],
           [(775, 228), (775, 256)], [(286, 409), (618, 409), (618, 306), (646, 306)],
           [(775, 318), (775, 378)], [(775, 440), (775, 466)], [(904, 409), (966, 409)], [(904, 497), (966, 497)]]
    for pts in lig:
        b.append(linha(pts, w=2))
    b.append(linha([(286, 497), (618, 497), (618, 412)], w=2, seta=False))
    for x, y, n in ((317, 197, "1"), (615, 186, "2"), (615, 276, "3"), (450, 409, "4"), (935, 409, "5")):
        b.append(selo(x, y, n))
    # pacotes: CSV vermelho vira verde na ponte; contratos laranja vira verde na travessia 4
    b.append(pacote(D, tempos([(170, 197), (466, 197)], 0, tB), cor=R, r=5))
    b.append(pacote(D, tempos([(466, 197), (466, 287), (775, 287)], tB, tM), cor=G, r=5))
    b.append(pacote(D, tempos([(170, 409), (450, 409)], tA + .06, tM - .03), cor=O, r=4.5))
    b.append(pacote(D, tempos([(450, 409), (618, 409), (618, 306), (646, 306)], tM - .03, tM + .03), cor=G, r=4.5))
    b.append(pacote(D, tempos([(775, 287), (775, 409), (1055, 409)], tM + .03, tG), cor=G, r=5))
    # ataques simulados
    ya = 618
    b.append(txt(40, ya - 14, "Três ataques simulados, e o que os barra", "h", size=16))
    ameacas = [("CPF inteiro na saída", "verificar_saida.py reprova (portão 5)", .62),
               ("action trocada num workflow", "SHA de 40 caracteres e zizmor (portão 7)", .74),
               ("force push ou exclusão da main", "ruleset 28172897 recusa", .86)]
    xs, xe = 56, 440
    for i, (t, defesa, a) in enumerate(ameacas):
        y = ya + 22 + i * 40
        wp = largura(t, "ct", 12) + 40
        b.append(f'<path d="M{xs} {y} H{xe}" style="stroke:{FG};stroke-opacity:.06;stroke-width:24;stroke-linecap:round"/>')
        pil = (f'<rect x="0" y="-12" width="{nf(wp)}" height="24" rx="12" style="fill:{PANEL};stroke:{R};stroke-width:1.6"/>'
               + xis(15, 0, R, 4.5, 2.2) + txt(28, 4.5, t, "ct", size=12, fill=R))
        parado = xe - wp - 6
        mv = anim([(0, "transform:translate(%spx,%spx)" % (xs, y)), (a - .1, "transform:translate(%spx,%spx)" % (xs, y)),
                   (a, "transform:translate(%spx,%spx)" % (nf(parado), y)), (a + .03, "transform:translate(%spx,%spx)" % (nf(parado - 26), y)),
                   (.97, "transform:translate(%spx,%spx)" % (nf(parado - 26), y)), (1, "transform:translate(%spx,%spx)" % (xs, y))], D, "ease-in")
        op = anim([(0, "opacity:0"), (a - .1, "opacity:0"), (a - .09, "opacity:1"), (.95, "opacity:1"), (.97, "opacity:0")], D)
        b.append(f'<g class="{mv}" style="transform:translate({nf(parado - 26)}px,{y}px)"><g class="{op}" style="opacity:1">{pil}</g></g>')
        # trava e escudo
        b.append(f'<rect x="{xe}" y="{y - 15}" width="10" height="30" rx="5" style="fill:{G};opacity:.45"/>'
                 f'<rect x="{xe}" y="{y - 15}" width="10" height="30" rx="5" class="ao {lampejo(D, [a], .02)}" style="fill:{G};opacity:0"/>'
                 + f'<circle cx="{xe + 5}" cy="{y}" r="22" class="ao {lampejo(D, [a], .02, .35)}" style="fill:{G};opacity:0"/>'
                 + escudo(xe + 34, y, G, .85)
                 + txt(xe + 54, y + 4.5, defesa, "t", size=13, fill=G, w="600", maxw=380, onde="fronteiras defesa"))
    # as cinco travessias
    xt = 880
    b.append(txt(xt - 12, ya - 14, "As cinco travessias", "h", size=16))
    tv = ["a ponte mascara o CPF antes do Drive", "o disparo só aciona este repositório", "a conta de serviço só lê a pasta",
          "gestor e fiscais: só nome e BI", "só publica com tudo verde"]
    for i, t in enumerate(tv):
        y = ya + 16 + i * 24
        b.append(selo(xt, y - 4, str(i + 1)) + txt(xt + 18, y + 1, t, "s", size=12.5, maxw=262, onde="travessias"))
    b.append(txt(40, 770, "O CSV do TG chega com CPF inteiro (vermelho) e sai da ponte mascarado (verde). Do Contratos.gov.br, gravam-se só o nome e o BI "
                 "do gestor e dos fiscais.", "s", size=12, maxw=1120, onde="fronteiras rodapé"))
    save("fronteiras", doc(1200, 796, "Modelo de ameaças: quatro zonas de confiança, cinco travessias com controle e três ataques barrados",
                           "Fontes externas, conta Google do responsável, GitHub Actions e público. O CSV do Tesouro Gerencial chega com CPF "
                           "inteiro e sai da ponte mascarado; o Contratos.gov.br e o Portal vão direto à montagem, sem passar pela conta Google. "
                           "Embaixo, três ataques simulados batem nas travas: verificar_saida.py, actions por SHA com zizmor e o ruleset "
                           "28172897.", "".join(b), glow=("TE", "P")))


# ================================================================== 12. seguranca: a jornada de um dado pessoal
def seguranca():
    D = 16.0
    b = [head(40, 56, "PÚBLICO POR DESENHO · PROTEGIDO EM CAMADAS", "A jornada de um dado pessoal")]
    cam = [("1", "Origem", "Ponte TG DF", ["mascara o CPF", "B1 sem favorecido", "grava no Drive privado"], TE),
           ("2", "Passagem", "Drive privado", ["a montagem lê pela", "conta de serviço (Leitor)", "15 dias e lixeira"], GR),
           ("3", "Runner", "GitHub Actions", ["mascara de novo; texto", "livre não vai à saída;", "favorecido só onde pode"], B),
           ("4", "Antes de publicar", "verificar_saida.py", ["página e dados.json:", "CPF inteiro, CPF em", "dígitos, favorecido"], P),
           ("5", "Depois", "Guardas", ["main sem force push", "nem exclusão;", "vigia da cadeia"], O)]
    yC = 372
    xs = [40 + i * 226 for i in range(5)]
    cx = [x + 103 for x in xs]
    tt = [.08, .17, .26, .35, .44]
    for i, ((n, k, t, ls, cor), x) in enumerate(zip(cam, xs)):
        b.append(cardsh(x, yC, 206, 160, 18) + anel(D, x, yC, 206, 160, cor, [tt[i]], 18))
        b.append(f'<rect x="{x}" y="{yC}" width="206" height="6" rx="3" style="fill:{cor}"/>')
        b.append(txt(x + 18, yC + 32, n + " · " + k.upper(), "k", size=11, ls=1.2, maxw=176, onde="camada")
                 + txt(x + 18, yC + 58, t, "h", size=15.5, maxw=176, onde="camada"))
        for j, l in enumerate(ls):
            b.append(txt(x + 18, yC + 86 + j * 21, l, "s", size=12.5, maxw=176, onde="camada"))
        b.append(f'<path d="M{cx[i]} 330 V{yC}" style="stroke:{cor};stroke-opacity:.5;stroke-dasharray:3 4"/>')
    W, H = 196, 132
    yF = 250

    def lin(y, rot, val, cor=None, w="700"):
        return (txt(-W / 2 + 14, y, rot, "s", size=10.5, w="600", ls=.8, fill=MUT)
                + txt(-W / 2 + 14, y + 15, val, "t", size=12.5, w=w, fill=cor or INK))

    def ficha(borda, cpf, cor_cpf, texto, nome="NOME DA EMPRESA LTDA"):
        s = f'<rect x="{-W / 2}" y="{-H / 2}" width="{W}" height="{H}" rx="14" style="fill:{PANEL};stroke:{borda};stroke-width:1.6"/>'
        s += lin(-H / 2 + 20, "FAVORECIDO", nome)
        s += lin(-H / 2 + 56, "CPF (PESSOA FÍSICA)", cpf, cor_cpf)
        s += texto
        return s
    riscado = (lin(-H / 2 + 92, "TEXTO LIVRE DA NE", "observação…", O, "400")
               + f'<path d="M{-W / 2 + 14} {-H / 2 + 103} H{-W / 2 + 104}" style="stroke:{O};stroke-width:1.6"/>'
               + txt(W / 2 - 14, -H / 2 + 124, "não vai à saída", "s", size=10.5, fill=O, anchor="end"))
    # ficha boa: com movimento, percorre as camadas e se transforma; parada, fica sobre a camada 5, já mascarada
    fr = [(0, "transform:translate(%spx,%spx)" % (cx[0], yF))]
    for i, t in enumerate(tt):
        fr += [(t - .04, "transform:translate(%spx,%spx)" % (cx[i], yF)), (t + .03, "transform:translate(%spx,%spx)" % (cx[i], yF))]
    fr.append((.5, "transform:translate(%spx,%spx)" % (cx[4], yF)))
    fr.append((1, "transform:translate(%spx,%spx)" % (cx[4], yF)))
    mv = anim(fr, D, "ease-in-out")
    op = anim([(0, "opacity:0"), (.02, "opacity:1"), (.52, "opacity:1"), (.55, "opacity:0"), (1, "opacity:0")], D)
    antes = ficha("§FG§", "ddd.ddd.ddd-dd", R, lin(-H / 2 + 92, "TEXTO LIVRE DA NE", "observação…", O, "400"))
    depois = ficha(G, "***.ddd.ddd-**", G, riscado)
    feixe = f'<rect x="{-W / 2}" y="{-H / 2}" width="{W}" height="6" class="{lampejo(D, [tt[3]], .03, .9)}" style="fill:{P};opacity:0"/>'
    b.append(f'<g class="ao"><g class="{mv}"><g class="{op}">'
             f'<g class="{degraus(D, [(0, 1), (tt[0], 0)])}">{antes}</g>'
             f'<g class="{degraus(D, [(0, 0), (tt[0], 1)])}" style="opacity:0">{depois}</g>{feixe}</g></g></g>')
    b.append(f'<g class="so" transform="translate({cx[4]},{yF})">{depois}</g>'
             + f'<g class="so">{escudo(cx[4] + W / 2 - 6, yF - H / 2 + 4, G, .8)}</g>')
    # ficha ruim: CPF em dígitos num campo de texto, barrada na camada 4
    ruim = (f'<rect x="{-W / 2}" y="{-H / 2}" width="{W}" height="{H}" rx="14" style="fill:{PANEL};stroke:{R};stroke-width:2"/>'
            + lin(-H / 2 + 20, "CAMPO DE TEXTO NOVO", "fulano de tal", R, "400")
            + lin(-H / 2 + 56, "CPF SÓ EM DÍGITOS", "ddddddddddd", R)
            + txt(-W / 2 + 14, -H / 2 + 104, "escapou da máscara", "s", size=11, fill=R, w="700")
            + txt(-W / 2 + 14, -H / 2 + 121, "por um caminho novo", "s", size=11, fill=R))
    ponto = cx[3] - W / 2 - 12
    mv2 = anim([(0, "transform:translate(%spx,%spx)" % (cx[2], yF)), (.58, "transform:translate(%spx,%spx)" % (cx[2], yF)),
                (.68, "transform:translate(%spx,%spx)" % (ponto, yF)), (.71, "transform:translate(%spx,%spx)" % (ponto - 30, yF)),
                (1, "transform:translate(%spx,%spx)" % (ponto - 30, yF))], D, "ease-in")
    op2 = anim([(0, "opacity:0"), (.57, "opacity:0"), (.59, "opacity:1"), (.95, "opacity:1"), (.98, "opacity:0")], D)
    barra = (f'<g transform="translate({cx[3] + 2},{yF})"><path d="M-6 {-H / 2 - 8} V{H / 2 + 8}" style="stroke:{P};stroke-width:5;stroke-linecap:round"/></g>')
    b.append(f'<g class="ao"><g class="{mv2}"><g class="{op2}">{ruim}</g></g>'
             f'<g class="{janela(D, .68, .95)}" style="opacity:0">{barra}'
             f'<g transform="translate({cx[3] + 30},{yF - 90})">{card(-4, -16, 210, 26, "chip", 13)}{xis(10, -3, R, 5)}'
             + txt(24, 2, "reprovado: nada é publicado", "ct", size=12, fill=R) + '</g></g></g>')
    # parada: a ficha ruim fica barrada diante da camada 4, com o selo da reprovação
    b.append(f'<g class="so" transform="translate({cx[2] + 10},{yF})">{ruim}</g>'
             f'<g class="so">{barra}<g transform="translate({cx[3] - 2},{yF + 82})">{xis(0, 0, R, 6)}</g>'
             + txt(cx[3] + 14, yF + 87, "verificar_saida.py reprova", "ct", size=12, fill=R) + '</g>')
    b.append(f'<path d="M{cx[0]} {yF} H{cx[4]}" class="dashs" style="stroke:url(#flow);stroke-width:2;opacity:.4"/>')
    b.append(txt(40, 570, "Na página da DF: favorecido (nome e CNPJ) nos detalhes por NE e nos contratos; CPF sempre ***.ddd.ddd-**; gestor e fiscais só",
                 "s", size=12.5, maxw=1120, onde="seg rodapé"))
    b.append(txt(40, 590, "com nome e BI. Nunca: o texto livre de NE e de NC, que fica no Drive privado. Valores das fichas: ilustrativos.", "s",
                 size=12.5, maxw=1120, onde="seg rodapé"))
    save("seguranca", doc(1200, 616, "A jornada de um dado pessoal pelas cinco camadas de proteção",
                          "Uma ficha com favorecido, CPF e texto livre passa pelas cinco camadas: na primeira o CPF é mascarado e o texto livre "
                          "fica no Drive privado; na quarta, verificar_saida.py confere a página e o dados.json. Uma segunda ficha, com CPF só "
                          "em dígitos num campo de texto, é barrada na camada 4 e nada é publicado.", "".join(b), glow=("G", "B")))


# ================================================================== 13. credenciais: cada chave alcança uma coisa só
def credenciais():
    D = 12.0
    b = [head(40, 56, "CREDENCIAIS · CONFERIDAS EM 30/11/2026", "Cada chave alcança uma coisa só")]
    cs = [("GOOGLE_SA_JSON", "segredo do repositório", ["conta de serviço painel-df-leitura", "Leitor da pasta, sem papel no projeto",
                                                       "escopo drive.readonly"], G, "só leitura", "pasta da ponte no Drive", "papel Leitor",
           "gravar na pasta", .1, .55),
          ("PORTAL_TRANSPARENCIA_API_KEY", "segredo do repositório", ["chave da API do Portal", "consulta pública", "montagem, 1 passo"], G,
           "só leitura", "API do Portal", "reserva do B1", None, .3, None),
          ("GITHUB_DISPATCH_TOKEN", "no Apps Script, fora do GitHub", ["token fine-grained próprio da DF", "Contents: leitura e escrita",
                                                                       "pode alterar o código"], O, "risco aceito",
           "este repositório", "repository_dispatch", "outro repositório", .45, .75)]
    for i, (t, onde, ls, cor, tag, alvo, alvo2, tenta, ta, tb) in enumerate(cs):
        x = 40 + i * 376
        b.append(cardsh(x, 128, 356, 178, 18))
        c, wc = chip(x + 356 - 16 - (largura(tag, "ct", 12) + 40), 142, tag, cor, h=26, size=12)
        b.append(c + txt(x + 22, 166, onde, "s", size=12, maxw=200, onde="cred")
                 + txt(x + 22, 198, t, "h", size=15 if len(t) > 20 else 17, maxw=316, onde="cred"))
        for j, l in enumerate(ls):
            b.append(txt(x + 22, 228 + j * 22, l, "s", size=12.5, fill=O if (cor == O and j > 0) else None, w="600" if (cor == O and j > 0) else None,
                         maxw=316, onde="cred"))
        xc = x + 120
        b.append(f'<path d="M{xc} 306 V362" class="dash" style="stroke:{cor};stroke-width:2.4"/>')
        b.append(pacote(D, tempos([(xc, 308), (xc, 362)], ta, ta + .08), cor=cor, r=4.5))
        b.append(pacote(D, tempos([(xc, 308), (xc, 362)], ta + .5, ta + .58), cor=cor, r=4.5))
        b.append(card(x + 10, 364, 220, 58, "card", 14) + anel(D, x + 10, 364, 220, 58, cor, [ta + .08, ta + .58], 14)
                 + txt(x + 28, 388, alvo, "h", size=13.5, maxw=190, onde="cred alvo") + txt(x + 28, 408, alvo2, "s", size=12))
        if tenta:  # tentativa fora do alcance: barrada
            xt = x + 300
            b.append(f'<path d="M{x + 200} 306 C{x + 200} 330,{xt} 330,{xt} 352" style="fill:none;stroke:{R};stroke-width:1.6;stroke-dasharray:3 4;opacity:.7"/>')
            b.append(f'<rect x="{xt - 50}" y="364" width="100" height="58" rx="14" style="fill:none;stroke:{R};stroke-opacity:.55;stroke-dasharray:4 4"/>'
                     + txt(xt, 388, tenta.split(" ")[0], "s", size=12, anchor="middle", fill=R, w="700")
                     + txt(xt, 404, " ".join(tenta.split(" ")[1:]), "s", size=12, anchor="middle", fill=R, w="700"))
            b.append(f'<g transform="translate({xt},352)">{xis(0, 0, R, 6)}</g>')
            b.append(pacote(D, tempos([(x + 200, 306), (x + 230, 326), (xt, 340)], tb, tb + .06), cor=R, r=4.5))
            b.append(f'<circle cx="{xt}" cy="352" r="16" class="ao {lampejo(D, [tb + .065], .02, .5)}" style="fill:{R};opacity:0"/>')
            b.append(txt(xt, 438, "recusado", "s", size=11, anchor="middle", fill=R))
    b.append(txt(40, 486, "Guardas do repositório", "h", size=16))
    gs = [("main protegida", "ruleset 28172897: sem force push e sem exclusão"),
          ("Actions", "12 usos de 6 actions, todos fixados por SHA de 40 caracteres"),
          ("Dependabot", "mensal, um pedido agrupado, só versões publicadas há 7 dias ou mais"),
          ("Alertas e relato", "alertas do Dependabot e relato privado de vulnerabilidade, ligados em 30/11/2026"),
          ("Permissões", "contents: read no topo dos 4 workflows; escrita só nos jobs que gravam"),
          ("Segredos", "varredura do GitHub ligada, com bloqueio no push"),
          ("Isolamento", "conta de serviço, pasta, assuntos e token próprios da DF; a cadeia da BaApLog não é tocada")]
    for i, (t, s) in enumerate(gs):
        y = 506 + i * 28
        b.append(escudo(52, y + 6, B, .55) + f'<g class="ao"><g class="{lampejo(D, [.05 + i * .12], .03)}" style="opacity:0">{escudo(52, y + 6, G, .55)}</g></g>'
                 + txt(72, y + 11, t, "t", size=13.5, w="600") + txt(228, y + 11, s, "s", size=13, maxw=930, onde="guardas"))
    save("credenciais", doc(1200, 716, "Credenciais do painel da DF, o alcance de cada uma e as guardas do repositório",
                            "Três credenciais: a chave da conta de serviço só lê a pasta da ponte e é recusada ao tentar gravar; a chave do "
                            "Portal só consulta a API; o token de disparo, fora do GitHub, alcança só este repositório e é recusado em outro, "
                            "mas pode alterar o código. Abaixo, as guardas: ruleset, actions por SHA, Dependabot mensal, alertas e relato "
                            "privado, permissões, varredura de segredos e isolamento.", "".join(b), glow=("O", "B")))


# ================================================================== 14. incidente: cinco passos, com o caso real de 30/11
def incidente():
    D = 16.0
    b = [head(40, 56, "SE ALGO DER ERRADO · RESPOSTA A INCIDENTE", "Detectar, conter, corrigir, decidir, registrar")]
    ps = [("1", "Detectar", ["portão reprova na CI ou", "na montagem; vigia abre", "issue; relato privado"], B,
           "08h14", "zizmor reprova", "o diag-contratos.yml"),
          ("2", "Conter", ["a página anterior fica;", "credencial vazada: revogar", "o token e as duas chaves"], O,
           "08h23", "montagem barrada;", "fica a página das 08h10"),
          ("3", "Corrigir", ["tirar o problema da saída", "e montar de novo com", "todos os portões verdes"], G,
           "08h28", "persist-credentials:", "false (commit 57c0067)"),
          ("4", "Decidir", ["dado pessoal publicado:", "avaliar a reescrita do", "histórico com o responsável"], R,
           "", "nenhum dado pessoal", "na página: sem reescrita"),
          ("5", "Registrar", ["LOG do projeto: causa,", "efeito e a trava nova,", "que vira teste ou portão"], P,
           "08h33", "página nova; o caso", "fica no SECURITY.md")]
    xs = [40 + i * 226 for i in range(5)]
    tt = [.08 + i * .16 for i in range(5)]
    for i, ((n, t, ls, cor, h0, c1, c2), x) in enumerate(zip(ps, xs)):
        b.append(cardsh(x, 128, 206, 232, 18) + anel(D, x, 128, 206, 232, cor, [tt[i]], 18))
        b.append(f'<circle cx="{x + 34}" cy="164" r="18" style="fill:{cor}"/>' + txt(x + 34, 170, n, "n", size=15, anchor="middle")
                 + txt(x + 62, 170, t, "h", size=17))
        for j, l in enumerate(ls):
            b.append(txt(x + 18, 214 + j * 21, l, "s", size=12.5, maxw=176, onde="incidente"))
        # o caso real de 30/11
        caso = (card(x + 12, 284, 182, 62, "card2", 12) + txt(x + 24, 302, "30/11" + (" · " + h0 if h0 else ""), "k", size=10, ls=1, fill=cor)
                + txt(x + 24, 319, c1, "ct", size=12, maxw=164, onde="incidente caso")
                + txt(x + 24, 336, c2, "s", size=11.5, maxw=164, onde="incidente caso"))
        b.append(f'<g class="{degraus(D, [(0, 0), (tt[i], 1), (.96, 0)])}" style="opacity:1">{caso}</g>')
        if i < 4:
            b.append(f'<path d="M{x + 207} 240 H{x + 219}" style="stroke:url(#flow);stroke-width:2.4" marker-end="url(#ar)"/>')
    b.append(pacote(D, tempos([(xs[0] + 103, 118), (xs[4] + 103, 118)], tt[0], tt[4]), cor=G, r=5))
    # a volta: a trava nova leva um cadeado até o passo 1
    volta = f"M{xs[4] + 103} 360 C{xs[4] + 103} 410,{xs[0] + 103} 410,{xs[0] + 103} 364"
    b.append(f'<path d="{volta}" class="dash" style="fill:none;stroke:{MUT};stroke-width:1.6" marker-end="url(#ar)"/>')
    cad = (f'<rect x="-8" y="-4" width="16" height="12" rx="3" style="fill:{P}"/>'
           f'<path d="M-5 -4 V-8 A5 5 0 0 1 5 -8 V-4" style="fill:none;stroke:{P};stroke-width:2"/>')
    b.append(pacote(D, tempos([(xs[4] + 103, 364), (xs[4] + 60, 397), (600, 398), (xs[0] + 146, 397), (xs[0] + 103, 368)], .82, .95), corpo=cad))
    b.append(txt(600, 424, "a trava nova vira teste ou portão e volta ao começo", "s", size=12, anchor="middle"))
    # linha do tempo do caso
    y0 = 470
    b.append(txt(40, y0 - 8, "O caso real de 30/11/2026, horário de Brasília", "h", size=15))
    T0, T1 = 8 * 60 + 5, 8 * 60 + 36
    X = lambda m: 70 + (1130 - 70) * (m - T0) / (T1 - T0)  # noqa: E731
    yl = y0 + 50
    b.append(f'<path d="M{nf(X(T0))} {yl} H{nf(X(T1))}" style="stroke:{LINE};stroke-width:2"/>')
    ev = [(8 * 60 + 10, G, "08h10", "página no ar", tt[0] - .05),
          (8 * 60 + 14, B, "08h14", "CI: zizmor reprova", tt[0]),
          (8 * 60 + 23, R, "08h23", "montagem barrada", tt[1]),
          (8 * 60 + 28, O, "08h28", "correção 57c0067", tt[2]),
          (8 * 60 + 33, G, "08h33", "página nova", tt[4])]
    for j, (m, cor, h, rot, t) in enumerate(ev):
        x = X(m)
        b.append(f'<circle cx="{nf(x)}" cy="{yl}" r="7" style="fill:{PANEL};stroke:{cor};stroke-width:2.2"/>'
                 f'<circle cx="{nf(x)}" cy="{yl}" r="16" class="ao {lampejo(D, [t], .02, .45)}" style="fill:{cor};opacity:0"/>'
                 + txt(x, yl - 16, h, "ct", size=12, anchor="middle", fill=cor)
                 + txt(x, yl + 26, rot, "s", size=12, anchor="middle"))
    # a página anterior fica no ar entre as duas montagens verdes
    b.append(f'<rect x="{nf(X(8 * 60 + 10))}" y="{yl + 40}" width="{nf(X(8 * 60 + 33) - X(8 * 60 + 10))}" height="8" rx="4" style="fill:{G};opacity:.45"/>'
             + txt((X(8 * 60 + 10) + X(8 * 60 + 33)) / 2, yl + 66, "a página das 08h10 segue no ar o tempo todo; nada sai com o portão vermelho", "s",
                   size=12, anchor="middle", fill=G))
    b.append(txt(40, 632, "Execuções conferidas no GitHub Actions: CI das 08h14 e montagem das 08h23 reprovadas no passo do zizmor (portão 7); "
                 "montagem das 08h28 publicada às 08h33.", "s", size=12, fill=MUT, maxw=1120, onde="incidente rodapé"))
    save("incidente", doc(1200, 656, "Resposta a incidente em cinco passos, com o caso real de 30/11/2026",
                          "Detectar, conter, corrigir, decidir e registrar. Em 30/11/2026, o zizmor (portão 7) reprovou o diag-contratos.yml "
                          "novo na CI às 08h14 e barrou a montagem às 08h23; a página das 08h10 ficou no ar; a correção "
                          "persist-credentials: false entrou às 08h28 e a página nova saiu às 08h33. A trava nova volta ao começo.",
                          "".join(b), glow=("R", "P")))


if __name__ == "__main__":
    FIGS = [hero, cadeia, omds, dinheiro, dia, avisos, regras, portoes, contratos, ciclo_contrato, fronteiras, seguranca, credenciais, incidente]
    for f in FIGS:
        f()
    for a in AVISOS:
        print("AVISO", a)
