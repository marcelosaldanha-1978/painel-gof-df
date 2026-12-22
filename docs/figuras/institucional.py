"""Figuras institucionais do painel. Sem rede e sem dependências de terceiros."""

import argparse
import json
import re
import textwrap
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sc = json.loads((HERE / "cenas.json").read_text(encoding="utf-8"))
titles = [r[0] for r in sc]
ids = [
    "fontes",
    "coleta",
    "conferencia",
    "protecao",
    "contratos",
    "salvaguardas",
    "consulta",
]


def illustration(kind, cx, cy, m, col, card, ink, j):
    """Cada ícone mostra uma operação. Todos usam a mesma grade de 124 por 80."""
    scale = 0.49 if m else 1
    s = f'<g transform="translate({cx} {cy}) scale({scale})" fill="none" stroke-linejoin="round" stroke-linecap="round">'

    def path(d, c=col, width=2.4, fill="none", extra=""):
        return f'<path d="{d}" stroke="{c}" stroke-width="{width}" fill="{fill}" {extra}/>'

    def box(x, y, w, h, r, c=col, fill=card, extra=""):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" stroke="{c}" stroke-width="2.2" fill="{fill}" {extra}/>'

    def dot(x, y, r, c=col, op=1):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{op}"/>'

    def group(content, cls):
        return f'<g class="{cls}">' + content + "</g>"

    def check(x, y):
        return dot(x, y, 12) + path(f"M{x - 5} {y}l4 4 7-8", card, 3, extra='pathLength="100" class="draw"')

    s += dot(0, 0, 39, col, 0.08) + dot(0, 0, 33, col, 0.06)
    if kind in ("screen", "pulse"):
        s += box(-41, -26, 82, 51, 8) + path("M-15 33H15M0 25V33")
        if kind == "screen":
            for k, h in enumerate([9, 22, 14, 28, 19, 34]):
                s += box(
                    -31 + k * 11,
                    17 - h,
                    6,
                    h,
                    2,
                    col,
                    col,
                    f'class="meter" style="animation-delay:-{k * 0.45}s"',
                )
        else:
            wave = "M-34 2H-23L-17 -7L-10 9L-2 -18L6 15L13 -4L19 2H34"
            s += path(wave, col, 3, extra='pathLength="100" class="draw"')
    elif kind == "files":
        s += box(-32, -24, 45, 52, 6, extra='opacity=".46"') + box(-22, -30, 46, 58, 6)
        for k, L in enumerate([23, 31, 21, 29]):
            s += path(f"M-14 {-17 + k * 9}h{L}", col, 2.7)
        s += group(path("M-28 -21H29", col, 3) + dot(29, -21, 3), "scan") + check(24, 19)
    elif kind == "search":
        s += box(-42, -27, 46, 52, 6) + box(-3, -22, 44, 51, 6)
        for k in range(3):
            s += path(f"M-35 {-16 + 10 * k}h26 M6 {-11 + 10 * k}h26")
        s += group(
            dot(0, 0, 19, card)
            + path("M15 14L31 30", col, 7)
            + f'<circle r="19" stroke="{col}" stroke-width="4"/>'
            + path("M-9 0l7 7 11-14", col, 3),
            "lens",
        )
    elif kind == "db":
        for y in [16, 0, -16]:
            s += path(f"M-34 {y - 8}v13c0 15 68 15 68 0v-13", col, 2.5, card)
            s += f'<ellipse rx="34" ry="10" cy="{y - 8}" fill="{card}" stroke="{col}" stroke-width="2.5"/>'
            s += dot(22, y + 9, 2.4)
        s += group(path("M-10 -25L0 -17L10 -25M0 -18V-38", ink, 3), "drop")
    elif kind == "stack":
        for idx, y in enumerate([13, 0, -13]):
            item = path(f"M0 {y - 16}L38 {y}L0 {y + 16}L-38 {y}Z", col, 2.4, card)
            item += path(f"M0 {y - 11}L26 {y}L0 {y + 11}L-26 {y}Z", col, 0, col, 'opacity=".22"')
            s += group(item, ["drop", "middle", "float"][idx])
        s += check(32, 13)
    elif kind == "mail":
        s += group(box(-26, -31, 52, 36, 4) + path("M-16 -20H15M-16 -12H6"), "drop")
        s += path("M-38 -10V24Q-38 29 -32 29H32Q38 29 38 24V-10L0 13Z", col, 2.4, card)
        s += path("M-34 24L-11 7M34 24L11 7") + check(34, 20)
    elif kind == "shield":
        outline = "M0 -34Q16 -23 31 -23V-5Q31 20 0 35Q-31 20 -31 -5V-23Q-16 -23 0 -34Z"
        s += path(outline, col, 3, card) + path("M-14 0L-3 11L16 -12", col, 5, extra='class="draw" pathLength="100"')
        s += f'<circle r="39" class="orbit" stroke="{col}" stroke-width="2" stroke-dasharray="20 102"/>'
    elif kind == "lock":
        s += group(path("M-17 0V-15A17 17 0 0 1 17 -15V0", col, 5), "drop")
        s += box(-28, -5, 56, 37, 8) + dot(0, 10, 5) + path("M0 13V21", col, 4)
    elif kind == "eye":
        s += path("M-44 0Q0 -49 44 0Q0 49 -44 0Z", col, 3, card)
        s += group(
            dot(0, 0, 17, col) + dot(0, 0, 10, card) + dot(0, 0, 6, col) + dot(4, -4, 3, card),
            "lens",
        )
    elif kind == "gear":
        teeth = "".join(
            f'<path transform="rotate({n * 30})" d="M0 -29v-6" stroke="{col}" stroke-width="6"/>' for n in range(12)
        )
        s += (
            group(teeth, "orbit")
            + f'<circle r="25" stroke="{col}" stroke-width="4" fill="{card}"/>'
            + path("M-12 0L-3 9L13 -9", col, 4, extra='pathLength="100" class="draw"')
        )
    else:
        raise ValueError(kind)
    return s + "</g>"


ANIMATIONS = """
.meter{transform-box:fill-box;transform-origin:center bottom;animation:level 8s ease-in-out infinite}
@keyframes level{0%,100%{transform:scaleY(.36)}34%{transform:scaleY(1)}68%{transform:scaleY(.68)}}
.scan{animation:scan 8s ease-in-out infinite}@keyframes scan{0%,100%{transform:translateY(0)}48%{transform:translateY(39px)}}
.draw{stroke-dasharray:100;animation:traceIn 8s ease-in-out infinite}@keyframes traceIn{0%{stroke-dashoffset:100}32%,88%{stroke-dashoffset:0}100%{stroke-dashoffset:-100}}
.lens{animation:review 8s ease-in-out infinite}@keyframes review{0%,100%{transform:translateX(-12px)}50%{transform:translateX(12px)}}
.drop{animation:down 8s ease-in-out infinite}@keyframes down{0%,100%{transform:translateY(-4px)}50%{transform:translateY(6px)}}
.float{animation:up 8s ease-in-out infinite}@keyframes up{0%,100%{transform:translateY(4px)}50%{transform:translateY(-6px)}}
.orbit{animation:rotateRing 12s linear infinite}@keyframes rotateRing{to{transform:rotate(360deg)}}
.fillbar{transform-box:fill-box;transform-origin:left;animation:meterLine 4s linear infinite}
@keyframes meterLine{from{transform:scaleX(0)}to{transform:scaleX(1)}}
"""


def make(i, m, d):
    """Desenha três operações e anima as legendas em uma linha do tempo de 12 s."""
    w = 360 if m else 920
    h = 530 if m else 462
    ink, dim, bg, card, border, blue, teal, gold, red, violet = (
        (
            "#f6f7fc",
            "#b9c1d5",
            "#0b0d15",
            "#191d2b",
            "#333b51",
            "#6dbaff",
            "#56e5c3",
            "#ffc262",
            "#ff8185",
            "#bd9fff",
        )
        if d
        else (
            "#141925",
            "#4b566b",
            "#f0f3fa",
            "#ffffff",
            "#d8dfeb",
            "#005fba",
            "#006852",
            "#924800",
            "#b92d36",
            "#6544b6",
        )
    )
    accent = [blue, violet, teal][(7 if ids[i] == "consulta" else i) % 3]

    def tx(x, y, t, z=14, c=ink, b=500, a="start", ls=0):
        return f'<text x="{x}" y="{y}" fill="{c}" font-size="{z}" font-weight="{b}" text-anchor="{a}" letter-spacing="{ls}">{escape(str(t))}</text>'

    def rect(x, y, W, H, fill=card, r=16, op=1, line="none", extra=""):
        return f'<rect x="{x}" y="{y}" width="{W}" height="{H}" rx="{r}" fill="{fill}" opacity="{op}" stroke="{line}" {extra}/>'

    def band(x, y, W, H, c, t):
        return rect(x, y, W, H, c, H / 2, 0.12) + tx(x + W / 2, y + H / 2 + 4, t, 11 if m else 13, c, 660, "middle")

    def line(path, c, delay=0):
        return f'<path d="{path}" stroke="{c}" stroke-width="2" fill="none" opacity=".28"/><path d="{path}" pathLength="100" class="stream" stroke="{c}" stroke-width="3.4" stroke-linecap="round" stroke-dasharray="10 23.333" fill="none" style="animation-delay:-{delay}s"/>'

    def tick(x, y, c):
        return f'<circle cx="{x}" cy="{y}" r="10" fill="{c}" opacity=".15"/><path d="M{x - 4} {y}l3 3 6-7" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'

    def phase(j, s):
        return f'<g class="state s{j}">' + s + "</g>"

    def pulse(x, y, c):
        return f'<circle class="pulse" cx="{x}" cy="{y}" r="12" fill="{c}" opacity=".12"/><circle cx="{x}" cy="{y}" r="4" fill="{c}"/>'

    s = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="ttl desc"><title id="ttl">GOF DF · {titles[i]}</title><desc id="desc">{titles[i]} do painel da Diretoria de Fabricação</desc>
 <defs><radialGradient id="wash" cx="90%" cy="3%" r="76%"><stop stop-color="{accent}" stop-opacity=".18"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient><linearGradient id="ray"><stop stop-color="{blue}"/><stop offset="1" stop-color="{teal}"/></linearGradient></defs>
 <style>text{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;font-variant-numeric:tabular-nums}}.state{{opacity:0}}.s2{{opacity:1}}
 @media(prefers-reduced-motion:no-preference){{
 .stream{{animation:flow 9s linear infinite}}@keyframes flow{{to{{stroke-dashoffset:-100}}}}
 .pulse{{animation:pulse 8s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}@keyframes pulse{{50%{{opacity:.38;transform:scale(1.4)}}}}
 .state{{opacity:0;animation:phase 12s linear infinite}}.s1{{animation-delay:4s}}.s2{{animation-delay:8s}}
 @keyframes phase{{0%,32.9%{{opacity:1}}33.33%,100%{{opacity:0}}}}
 {ANIMATIONS}
 }}</style>'''
    for n, hue in enumerate([blue, violet, teal]):
        s += f'<defs><radialGradient id="tint{n}" cx="{".12" if m else ".5"}" cy=".2" r=".8"><stop stop-color="{hue}" stop-opacity=".19"/><stop offset="1" stop-color="{hue}" stop-opacity="0"/></radialGradient></defs>'
    x = 18 if m else 34
    s += rect(0, 0, w, h, bg, 24) + rect(0, 0, w, h, "url(#wash)", 24)
    s += tx(
        x,
        32 if m else 41,
        "GOF DF    /    " + titles[i].upper(),
        10 if m else 13,
        accent,
        700,
        "start",
        0.95,
    )
    s += band(
        w - (148 if m else 219),
        14 if m else 20,
        132 if m else 185,
        26 if m else 32,
        accent,
        "ROTINA INTERNA" if i in [4, 5] else "PAINEL PÚBLICO",
    )
    s += tx(x, 74 if m else 93, sc[i][1], 23 if m else 39, ink, 700, "start", -0.8)
    s += tx(x, 100 if m else 124, sc[i][2], 14 if m else 18, dim)
    rows = sc[i][4:]
    for j, (title, sub, detail, path) in enumerate(rows):
        X, Y, W, H = (16, 124 + 95 * j, 328, 77) if m else (30 + 305 * j, 163, 250, 164)
        col = [blue, violet, teal][j]
        if i in [0, 2] and j == 0:
            if m:
                s += line("M16 162H6V352H16", blue) + line("M54 296V314", violet, 0.6)
            else:
                s += line("M155 163V144H765V163", blue) + line("M585 245H640", violet, 0.6)
        if i not in [0, 2] and j < 2:
            if m:
                s += line(f"M{X + 38} {Y + H}v18", accent, j * 0.7)
            else:
                s += line(f"M{X + W} {Y + 82}h55", accent, j * 0.7)
        s += rect(X, Y, W, H, card, 18, 1, border)
        s += rect(X + 1, Y + 1, W - 2, H - 2, f"url(#tint{j})", 17)
        cx = X + (38 if m else 125)
        cy = Y + (38 if m else 49)
        s += illustration(path, cx, cy, m, col, card, ink, j)
        s += tx(
            X + (76 if m else 125),
            Y + (33 if m else 111),
            title,
            16 if m else 19,
            ink,
            650,
            "start" if m else "middle",
            -0.35,
        )
        s += tx(
            X + (76 if m else 125),
            Y + (55 if m else 137),
            sub,
            14 if m else 16,
            dim,
            450,
            "start" if m else "middle",
        )

        el = rect(X + 1, Y + 1, W - 2, H - 2, "none", 18, 1, col, 'stroke-width="2.5"') + pulse(X + W - 18, Y + 18, col)
        el += tx(
            x,
            427 if m else 372,
            "0" + str(j + 1) + "   /   " + title,
            15 if m else 18,
            col,
            650,
        )
        for k, t in enumerate(textwrap.wrap(detail, 41 if m else 90)):
            el += tx(x, (453 if m else 405) + k * 20, t, 14 if m else 19, ink, 500)
        L = (w - 2 * x - 12) / 3
        s += rect(x + j * (L + 6), h - 20, L, 4, border, 2)
        s += phase(j, el + rect(x + j * (L + 6), h - 20, L, 4, col, 2, extra='class="fillbar"'))
    return s + "</svg>"


def cover(m, d):
    w, h = (360, 224) if m else (920, 250)
    ink, dim, bg, glow, hi = (
        ("#f8fafc", "#c2d0e0", "#0b1420", "#62eff2", "#65adff")
        if d
        else ("#10283b", "#284660", "#edf6ff", "#00685c", "#0060b2")
    )
    X, Y = (284, 81) if m else (745, 123)
    size = 0.59 if m else 1
    s = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img"><title>Segurança do painel GOF-DF</title>
 <defs><radialGradient id="fog" cx=".8" cy=".4" r=".7"><stop stop-color="{glow}" stop-opacity=".21"/><stop offset="1" stop-color="{hi}" stop-opacity=".01"/></radialGradient>
 <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{hi}"/><stop offset="1" stop-color="{glow}"/></linearGradient></defs>
 <style>text{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}}@media(prefers-reduced-motion:no-preference){{
 .orb{{animation:orbit 12s linear infinite}}@keyframes orbit{{to{{stroke-dashoffset:-700}}}}
 .guard{{animation:trace 12s ease-in-out infinite}}@keyframes trace{{0%{{stroke-dashoffset:100}}35%,95%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:-100}}}}
 .check{{animation:valid 12s ease-in-out infinite}}@keyframes valid{{0%,31%{{stroke-dashoffset:100}}47%,95%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:-100}}}}
 .pt{{animation:blink 12s ease-in-out infinite}}@keyframes blink{{0%,32%,100%{{opacity:.22}}10%,24%{{opacity:1}}}}
 }}</style>
 <rect width="100%" height="100%" rx="22" fill="{bg}"/><rect width="100%" height="100%" rx="22" fill="url(#fog)"/>
 <g transform="translate({X} {Y}) scale({size})" stroke="url(#edge)" fill="none">"""
    for rad in [82, 98, 112]:
        s += f'<circle r="{rad}" stroke="{hi}" opacity=".19"/><circle r="{rad}" stroke="{glow}" stroke-width="2.7" stroke-linecap="round" stroke-dasharray="{rad // 3} {rad * 2}" class="orb" style="animation-delay:-{rad % 9}s"/>'
    path = "M0 -64 Q26 -45 53 -43 V-7 Q53 41 0 69 Q-53 41 -53 -7 V-43 Q-26 -45 0 -64Z"
    s += f'<path d="{path}" fill="{bg}" stroke-width="2" stroke="{hi}" opacity=".7"/><path d="{path}" pathLength="100" class="guard" stroke-dasharray="100" stroke-width="5"/><path d="M-22 0L-6 17L25 -19" pathLength="100" class="check" stroke-dasharray="100" stroke-linecap="round" stroke-linejoin="round" stroke-width="9"/></g>'
    for y, z, v, col in (
        [
            (34, 12, "GOF-DF   /   SEGURANÇA", hi),
            (82, 27, "Proteção de", ink),
            (114, 27, "dados", ink),
            (151, 14, "Da coleta à publicação", dim),
        ]
        if m
        else [
            (52, 16, "GOF-DF    /    SEGURANÇA", hi),
            (120, 51, "Proteção de dados", ink),
            (160, 22, "Da coleta à publicação", dim),
        ]
    ):
        s += f'<text x="{20 if m else 42}" y="{y}" fill="{col}" font-size="{z}" font-weight="650">{v}</text>'
    for j, label in enumerate(["Privacidade", "Integridade", "Continuidade"]):
        x = 23 + 110 * j if m else 47 + 170 * j
        y = 190 if m else 208
        s += f'<circle class="pt" cx="{x}" cy="{y - 5}" r="4" fill="{glow}" style="animation-delay:{j * 4}s"/><text x="{x + 10}" y="{y}" font-size="{12 if m else 16}" fill="{ink}" font-weight="550">{label}</text>'
    return s + "</svg>"


MODELS = (
    "hero",
    "dinheiro",
    "avisos",
    "ciclo-contrato",
    "fronteiras",
    "portoes",
    "seguranca",
)
THEME = re.compile(r"«(#[0-9a-fA-F]{3,8}|[.\d]+)\|(#[0-9a-fA-F]{3,8}|[.\d]+)»")
MOTION = re.compile(r"@media\s*\(prefers-reduced-motion:\s*no-preference\)\s*\{")


def signal_map(m, dark, monitor):
    """Três leituras do painel ou mapa dos sinais por destino."""
    w = 420 if m else 1080
    h = (740 if monitor else 644) if m else (566 if monitor else 494)
    bg, fg, muted, panel = (
        ("#070e20", "#f8faff", "#bcc9df", "#111d34") if dark else ("#eaf2ff", "#0a1832", "#394e69", "#ffffff")
    )
    blue, mint, purple = ("#57c9ff", "#54f3c3", "#c1a0ff") if dark else ("#0067c5", "#00795e", "#7240c5")
    title = "Quem verifica o quê?" if monitor else "Três leituras do painel"
    desc = (
        "A ponte informa a hora no rodapé. Os monitores do bloco público e da prévia privada enviam sinais separados ao Healthchecks."
        if monitor
        else "O horário de execução, a integridade do bloco de contratos e a data da fonte respondem a perguntas diferentes."
    )
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif"><title>{title}</title><desc>{desc}</desc>',
        f'<defs><radialGradient id="halo"><stop stop-color="{blue}" stop-opacity=".22"/><stop offset="1" stop-color="{blue}" stop-opacity="0"/></radialGradient></defs>',
        """<style>@media (prefers-reduced-motion: no-preference){
    @keyframes travel{from{stroke-dashoffset:18}to{stroke-dashoffset:-100}}
    @keyframes spin{to{transform:rotate(360deg)}}
    @keyframes beat{0%,100%{opacity:.24}50%{opacity:1}}
    @keyframes scan{0%,100%{transform:translateY(-19px)}50%{transform:translateY(18px)}}
    .travel{animation:travel 3s linear infinite}.green{animation-delay:-1.4s}.violet{animation-delay:-.6s}.spin{animation:spin 12s linear infinite}
    .beat{animation:beat 3s ease-in-out infinite}.scan{animation:scan 3s ease-in-out infinite}
    }</style>""",
        f'<rect width="{w}" height="{h}" rx="28" fill="{bg}"/><ellipse cx="{w * 0.79}" cy="{h * 0.20}" rx="{w * 0.58}" ry="{h * 0.56}" fill="url(#halo)"/>',
    ]

    def text(x, y, t, size, color=fg, weight=600, align="start"):
        s.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{align}" fill="{color}">{escape(t)}</text>'
        )

    def card(x, y, width, height, color):
        s.append(
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="21" fill="{panel}" fill-opacity=".89" stroke="{color}" stroke-opacity=".33"/>'
        )

    def path(d, c, th=3, attr=""):
        s.append(
            f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{th}" stroke-linecap="round" stroke-linejoin="round" {attr}/>'
        )

    def flow(d, c):
        path(d, c, 3, 'opacity=".48"')
        delay = " green" if c == mint else " violet" if c == purple else ""
        for th, alpha in [(17, 0.08), (10, 0.18), (5, 1)]:
            path(
                d,
                c,
                th,
                f'opacity="{alpha}" pathLength="100" stroke-dasharray="15 103" stroke-dashoffset="-45" class="travel{delay}"',
            )

    def icon(x, y, k, c, scale):
        s.append(
            f'<g transform="translate({x} {y}) scale({scale})"><circle r="64" fill="{c}" opacity=".11"/><circle r="55" stroke="{c}" stroke-opacity=".4" fill="none"/><circle r="59" stroke="{c}" stroke-width="10" opacity=".14" stroke-dasharray="58 32 6 275" fill="none" class="spin"/><circle r="59" stroke="{c}" stroke-width="3" stroke-dasharray="58 32 6 275" fill="none" class="spin"/><circle r="46" stroke="{c}" stroke-dasharray="1 7" stroke-width="3" fill="none" opacity=".6"/>'
        )
        if k == 0:
            d = "M-35 0H-20L-12 -14L-3 25L8 -29L17 0H35"
            path(d, c, 4)
            flow(d, fg)
        elif k == 1:
            path(
                "M0 -32Q14 -22 27 -22V-2Q27 18 0 33Q-27 18 -27 -2V-22Q-14 -22 0 -32Z",
                c,
                3,
            )
            path("M-12 0L-3 9L14 -9", fg, 5)
            path("M-30 0H30", c, 2, 'class="scan"')
        elif k == 2:
            path(
                "M-25 -22H25Q30 -22 30 -17V21Q30 26 25 26H-25Q-30 26 -30 21V-17Q-30 -22 -25 -22ZM-30 -8H30M-16 -29V-16M16 -29V-16",
                c,
            )
            for t in [-15, 0, 15]:
                path(f"M{t} 3v1M{t} 14v1", fg, 6)
            s.append(f'<circle cx="15" cy="14" r="8" fill="{c}" class="beat"/>')
        else:
            path("M-31 -20H31V20H-31ZM-31 -20L0 4L31 -20", c, 4)
            s.append(f'<circle cx="29" cy="-20" r="10" fill="{mint}" class="beat"/>')
        s.append("</g>")

    x = 24 if m else 40
    text(
        x,
        35 if m else 43,
        "GOF  DF     /     " + ("MONITORAMENTO" if monitor else "CONTRATOS"),
        14 if m else 16,
        blue,
        700,
    )
    text(x, 77 if m else 96, title, 30 if m else 46, fg, 700)
    if not monitor:
        rows = [
            ("Execução", "Quando a rotina rodou?", "Horário da montagem"),
            ("Integridade", "O bloco foi preservado?", "Comparação com a referência"),
            ("Atualidade", "De quando são os dados?", "Data da fonte por unidade"),
        ]
        for j, (a, b, t) in enumerate(rows):
            c = [blue, mint, purple][j]
            x, y = (16, 102 + 166 * j) if m else (32 + 344 * j, 132)
            card(x, y, 388 if m else 328, 152 if m else 316, c)
            icon(
                x + 59 if m else x + 164,
                y + 76 if m else y + 94,
                j,
                c,
                0.71 if m else 1.1,
            )
            for dy, label, size, color in [
                (0, a, 24, c),
                (36, b, 18, fg),
                (64, t, 16, muted),
            ]:
                text(
                    x + 116 if m else x + 164,
                    y + (54 if m else 208) + dy,
                    label,
                    size,
                    color,
                    650 if dy != 64 else 450,
                    "start" if m else "middle",
                )
        text(
            w / 2,
            h - 19,
            "A data de cada fonte indica a idade dos dados.",
            15 if m else 18,
            muted,
            500,
            "middle",
        )
    else:
        rows = [
            ("Vigia da ponte", "Gmail, Drive e página"),
            ("Contratos públicos · HC02", "Integridade do bloco publicado"),
            ("Prévia privada", "Entradas e saída da prévia"),
        ]
        for j, (a, b) in enumerate(rows):
            c = [blue, mint, purple][j]
            y = 101 + 172 * j if m else 128 + 134 * j
            card(16 if m else 36, y, 388 if m else 474, 108 if m else 116, c)
            icon(
                67 if m else 102,
                y + 55 if m else y + 58,
                0 if j == 0 else 1,
                c,
                0.62 if m else 0.73,
            )
            text(119 if m else 170, y + 46, a, 19 if m else 24, c)
            text(119 if m else 170, y + 76, b, 16 if m else 19, muted, 450)
        if m:
            flow("M65 209V235H103", blue)
            text(118, 242, "Rodapé · hora da conferência", 17)
            flow("M37 381V414H9V658H30", mint)
            flow("M210 553V600", purple)
        else:
            flow("M510 186H720", blue)
            flow("M510 320H620Q640 320 640 340V352Q640 370 660 370H720", mint)
            flow("M510 454H620Q640 454 640 434V422Q640 404 660 404H720", purple)
            card(720, 128, 324, 116, blue)
            text(748, 177, "Rodapé", 25, blue)
            text(748, 207, "Hora da conferência", 19, muted, 450)
        x, y = (30, 600) if m else (720, 262)
        card(x, y, 374 if m else 324, 120 if m else 250, mint)
        icon(
            x + 56 if m else x + 162,
            y + 60 if m else y + 70,
            3,
            mint,
            0.62 if m else 0.81,
        )
        for off, t, size, c in [
            (0, "Healthchecks", 24, fg),
            (30, "Dois sinais independentes", 17, muted),
            (55, "Alertas por e-mail", 17, mint),
        ]:
            text(
                x + 110 if m else x + 162,
                y + (40 if m else 157) + off,
                t,
                size,
                c,
                600 if off != 30 else 450,
                "start" if m else "middle",
            )
    return "".join(s) + "</svg>"


def still(svg):
    """Retira blocos CSS de animação respeitando chaves aninhadas."""
    while match := MOTION.search(svg):
        depth = 1
        for end in range(match.end(), len(svg)):
            depth += (svg[end] == "{") - (svg[end] == "}")
            if depth == 0:
                svg = svg[: match.start()] + svg[end + 1 :]
                break
        else:
            raise ValueError("Bloco CSS aberto")
    return svg


def render(name, mobile, dark):
    if name in ("monitoramento", "atualidade"):
        return signal_map(mobile, dark, name == "monitoramento")
    if name in ids:
        return make(ids.index(name), mobile, dark)
    if name == "escudo":
        return cover(mobile, dark)
    model = HERE / "modelos" / (name + ("-cel" if mobile else "") + ".svg.in")
    return THEME.sub(lambda m: m[1 if dark else 2], model.read_text(encoding="utf-8"))


def validate(svg, fixed):
    root = ET.fromstring(svg)
    if root.tag != "{http://www.w3.org/2000/svg}svg" or not root.get("viewBox"):
        raise ValueError("SVG ou viewBox inválido")
    if not root.findtext("{http://www.w3.org/2000/svg}title"):
        raise ValueError("Título ausente")
    if ("@keyframes" in svg) == fixed or ("animation:" in svg) == fixed:
        raise ValueError("Modo de movimento incorreto")
    if re.search(
        r"<(?:script|foreignObject|animate|set\b)|@import|url\(\s*[^#]|«[^»]+\|[^»]+»",
        svg,
        re.I,
    ):
        raise ValueError("Conteúdo externo ou marcador não resolvido")
    for el in root.iter():
        for key, value in el.attrib.items():
            attr = key.split("}")[-1]
            if attr.startswith("on") or (
                attr in ("href", "src") and not value.startswith(("#", "data:image/png;base64,"))
            ):
                raise ValueError("Referência fora do modelo permitido")
    if re.search(r"url\(#([^)]+)\)", svg):
        known = {el.get("id") for el in root.iter()}
        missing = set(re.findall(r"url\(#([^)]+)\)", svg)) - known
        if missing:
            raise ValueError(f"Referências ausentes: {missing}")


def build():
    out = {}
    for name in [*ids, *MODELS, "escudo", "monitoramento", "atualidade"]:
        for mobile in (False, True):
            for dark in (False, True):
                raw = render(name, mobile, dark)
                for fixed in (False, True):
                    result = still(raw) if fixed else raw
                    validate(result, fixed)
                    filename = (
                        "gof-"
                        + name
                        + ("-fixo" if fixed else "")
                        + ("-cel" if mobile else "")
                        + ("" if dark else "-claro")
                        + ".svg"
                    )
                    out[filename] = ("\n".join(line.rstrip() for line in result.rstrip().splitlines()) + "\n").encode(
                        "utf-8"
                    )
    if len(out) != 136:
        raise ValueError("Esperadas 17 figuras com 8 variantes cada")
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("saida", type=Path, help="Pasta das figuras, por exemplo docs/img")
    parser.add_argument(
        "--conferir",
        action="store_true",
        help="Somente leitura. Falha em caso de divergência.",
    )
    parser.add_argument(
        "--documentos",
        type=Path,
        help="Raiz com README.md e SECURITY.md para validar as referências.",
    )
    args = parser.parse_args(argv)
    out = build()
    if args.documentos:
        names = []
        for doc in ["README.md", "SECURITY.md"]:
            md = (args.documentos / doc).read_text(encoding="utf-8")
            names.extend(re.findall(r'(?:src|srcset)="docs/img/(gof-[^"]+\.svg)"', md))
        if sorted(names) != sorted(out):
            parser.error("Os dois documentos devem referenciar cada variante exatamente uma vez.")
    if not args.conferir:
        args.saida.mkdir(exist_ok=True, parents=True)
    changed = []
    for name, content in out.items():
        path = args.saida / name
        if path.is_symlink():
            parser.error(f"Destino é link simbólico: {path}")
        if path.is_file() and path.read_bytes() == content:
            continue
        changed.append(name)
        if not args.conferir:
            path.write_bytes(content)
    if args.conferir:
        changed.extend(sorted(x.name for x in args.saida.glob("gof-*.svg") if x.name not in out))
        if changed:
            parser.error("Ausentes, extras ou divergentes: " + ", ".join(changed))
    print(f"{len(out)} variantes verificadas. {len(changed)} arquivos gravados.")


if __name__ == "__main__":
    main()
