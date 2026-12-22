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
        return (
            f'<path d="{d}" stroke="{c}" stroke-width="{width}" fill="{fill}" {extra}/>'
        )

    def box(x, y, w, h, r, c=col, fill=card, extra=""):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" stroke="{c}" stroke-width="2.2" fill="{fill}" {extra}/>'

    def dot(x, y, r, c=col, op=1):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{op}"/>'

    def group(content, cls):
        return f'<g class="{cls}">' + content + "</g>"

    def check(x, y):
        return dot(x, y, 12) + path(
            f"M{x - 5} {y}l4 4 7-8", card, 3, extra='pathLength="100" class="draw"'
        )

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
        s += group(path("M-28 -21H29", col, 3) + dot(29, -21, 3), "scan") + check(
            24, 19
        )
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
            item += path(
                f"M0 {y - 11}L26 {y}L0 {y + 11}L-26 {y}Z", col, 0, col, 'opacity=".22"'
            )
            s += group(item, ["drop", "middle", "float"][idx])
        s += check(32, 13)
    elif kind == "mail":
        s += group(box(-26, -31, 52, 36, 4) + path("M-16 -20H15M-16 -12H6"), "drop")
        s += path("M-38 -10V24Q-38 29 -32 29H32Q38 29 38 24V-10L0 13Z", col, 2.4, card)
        s += path("M-34 24L-11 7M34 24L11 7") + check(34, 20)
    elif kind == "shield":
        outline = "M0 -34Q16 -23 31 -23V-5Q31 20 0 35Q-31 20 -31 -5V-23Q-16 -23 0 -34Z"
        s += path(outline, col, 3, card) + path(
            "M-14 0L-3 11L16 -12", col, 5, extra='class="draw" pathLength="100"'
        )
        s += f'<circle r="39" class="orbit" stroke="{col}" stroke-width="2" stroke-dasharray="20 102"/>'
    elif kind == "lock":
        s += group(path("M-17 0V-15A17 17 0 0 1 17 -15V0", col, 5), "drop")
        s += box(-28, -5, 56, 37, 8) + dot(0, 10, 5) + path("M0 13V21", col, 4)
    elif kind == "eye":
        s += path("M-44 0Q0 -49 44 0Q0 49 -44 0Z", col, 3, card)
        s += group(
            dot(0, 0, 17, col)
            + dot(0, 0, 10, card)
            + dot(0, 0, 6, col)
            + dot(4, -4, 3, card),
            "lens",
        )
    elif kind == "gear":
        teeth = "".join(
            f'<path transform="rotate({n * 30})" d="M0 -29v-6" stroke="{col}" stroke-width="6"/>'
            for n in range(12)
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


MODELS = (
    "hero",
    "dinheiro",
    "avisos",
    "ciclo-contrato",
    "fronteiras",
    "portoes",
    "seguranca",
)
MOTION = re.compile(r"@media\s*\(prefers-reduced-motion:\s*no-preference\)\s*\{")


def signal_map(m, dark, monitor, tablet):
    """Três leituras do painel ou mapa dos sinais por destino."""
    w = 420 if m else 1080
    h = (740 if monitor else 644) if m else (566 if monitor else 494)
    bg, fg, muted, panel = (
        ("#070e20", "#f8faff", "#bcc9df", "#111d34")
        if dark
        else ("#eaf2ff", "#0a1832", "#394e69", "#ffffff")
    )
    blue, mint, purple = (
        ("#57c9ff", "#54f3c3", "#c1a0ff") if dark else ("#0067c5", "#00795e", "#7240c5")
    )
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
        if m and size < 18:
            size += 1 if tablet else 2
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


stories = json.loads((HERE / "historicos.json").read_text(encoding="utf-8"))


def visual(name, mode, dark):
    """Desenho vetorial em três pranchetas, sem chamadas externas."""
    mobile = mode == "cel"
    wide = mode == "amplo"

    def dim(a, b, c=None):
        return a if mobile else c if wide else b

    w = dim(340, 460, 860)
    pad = dim(16, 22, 34)
    bg, ink, sub, glass, blue, mint, violet, amber, pink = (
        (
            "#070d1a",
            "#f5f8ff",
            "#c3d1e6",
            "#131f34",
            "#60caff",
            "#5cf0c1",
            "#beabff",
            "#ffcb73",
            "#ff99b3",
        )
        if dark
        else (
            "#f1f6ff",
            "#091834",
            "#354762",
            "#ffffff",
            "#005bb6",
            "#006a57",
            "#6140ad",
            "#914000",
            "#aa2855",
        )
    )
    hues = [blue, violet, mint, amber, pink]
    art = []
    add = art.append

    def label(x, y, t, z=16, c=ink, b=600, a="start", ls=0):
        add(
            f'<text x="{x}" y="{y}" fill="{c}" font-size="{z}" font-weight="{b}" letter-spacing="{ls}" text-anchor="{a}">{escape(t)}</text>'
        )

    def tile(x, y, width, height, r=18, fill=glass, stroke="none", opacity=1, cl=""):
        add(
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-opacity=".28" opacity="{opacity}" class="{cl}"/>'
        )

    def line(d, color, z=2, op=1, cl="", dash=""):
        add(
            f'<path d="{d}" stroke="{color}" stroke-width="{z}" opacity="{op}" fill="none" stroke-linecap="round" stroke-linejoin="round" class="{cl}" {dash}/>'
        )

    def stream(d, c, lag=0):
        line(d, c, 2, 0.32)
        for z, opacity in [(10, 0.12), (4, 0.94)]:
            line(
                d,
                c,
                z,
                opacity,
                f"beam d{lag}",
                'pathLength="100" stroke-dasharray="12 88" stroke-dashoffset="-45"',
            )

    def circle(x, y, r, c, op=1, cl=""):
        add(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{op}" class="{cl}"/>'
        )

    def glyph(k, x, y, scale, color):
        add(f'<g transform="translate({x} {y}) scale({scale})">')
        add(illustration(k, 0, 0, False, color, glass, ink, 0))
        add("</g>")

    def header(k, t, c=blue):
        label(pad, dim(29, 36, 45), k, dim(13, 16, 18), c, 700, ls=0.6)
        label(pad, dim(66, 84, 99), t, dim(24, 32, 43), ink, 720, ls=-0.65)

    def rail(x, y, span, n):
        stream(f"M{x} {y}h{span}", "url(#spectrum)")
        for i in range(n):
            X = x + span * i / (n - 1)
            circle(X, y, 10, hues[i], 0.20, f"breathe d{i}")
            circle(X, y, 5, hues[i])

    def waves(y, amp):
        for k in range(29):
            q = (k - 14) / 14
            pts = f"M-25 {y + amp * q * 0.25:.2f} C{w * 0.35} {y - amp * (0.3 + q):.2f} {w * 0.56} {y + amp * (1.21 - q * 0.4):.2f} {w + 26} {y - amp * (0.98 - q * 0.82):.2f}"
            line(
                pts,
                "url(#spectrum)",
                1.15,
                0.20 if dark else 0.15,
                "swell" if k % 2 else "float",
            )
            if k in [1, 8, 17, 26]:
                stream(pts, "url(#spectrum)", k % 5)

    if name in ["hero", "escudo"]:
        hero = name == "hero"
        title = "Painel GOF-DF" if hero else "Proteção de dados"
        desc = (
            "A ponte liga o Tesouro Gerencial ao Drive. O GitHub Actions valida a montagem antes da publicação."
            if hero
            else "Privacidade, integridade e continuidade da coleta à publicação."
        )
        h = dim(406, 452, 412) if hero else dim(348, 392, 348)
        mid = h - dim(146, 162, 146)
        waves(
            mid if hero else dim(127, 148, 245),
            dim(35, 42, 50) if hero else dim(27, 35, 59),
        )
        if hero:
            # Reutiliza apenas os brasões oficiais do modelo histórico.
            logos = re.findall(
                r"data:image/png;base64,[A-Za-z0-9+/=]+",
                (HERE / "modelos/hero.svg.in").read_text(encoding="utf8"),
            )
            if len(logos) != 3:
                raise ValueError("Esperados três brasões")
            z = dim(34, 40, 60)
            for i, logo in enumerate(logos):
                x = (w - 3 * (z + 14) - 24 if wide else pad) + (z + dim(10, 12, 14)) * i
                add(
                    f'<image href="{logo}" x="{x}" y="{dim(19, 24, 40)}" width="{z}" height="{z * 1.35}"/>'
                )
            y = dim(96, 114, 54)
            label(pad, y, "DIRETORIA DE FABRICAÇÃO", dim(14, 17, 19), blue, 700, ls=0.9)
            label(pad, y + dim(52, 66, 86), title, dim(43, 54, 69), ink, 750, ls=-1.8)
            label(
                pad,
                y + dim(82, 109, 136),
                "Gestão orçamentária e financeira",
                dim(17, 22, 27),
                ink,
                550,
                ls=-0.25,
            )
            label(
                pad,
                y + dim(111, 139, 173),
                "DF · AGR · AGSP   /   6 unidades gestoras",
                dim(14, 18, 21),
                sub,
                500,
            )
            if not wide:
                label(w - pad, dim(40, 48), "EXÉRCITO", dim(13, 16), sub, 650, "end", 1)
            if not wide:
                label(
                    w - pad, dim(58, 72), "BRASILEIRO", dim(13, 16), sub, 650, "end", 1
                )
            if wide:
                label(w - 35, 158, "EXÉRCITO BRASILEIRO", 16, sub, 650, "end", 1)
            tile(10, h - 100, w - 20, 90, 20, glass, blue, 0.94)
            gap = (w - 88) / 4
            rail(100 if wide else 44, h - 72, w - 200 if wide else w - 88, 5)
            for i, t in enumerate(
                ["Tesouro", "Ponte", "Drive", "Testes", "Página"]
                if not wide
                else [
                    "Tesouro Gerencial",
                    "Ponte TG",
                    "Drive privado",
                    "GitHub Actions",
                    "GitHub Pages",
                ]
            ):
                xpos = 44 + i * gap
                if wide:
                    xpos = 100 + i * (w - 200) / 4
                label(xpos, h - 47, t, dim(13, 16, 17), ink, 650, "middle")
            label(
                w / 2,
                h - 22,
                "Ponte a cada hora · 05h–13h · Brasília",
                dim(14, 17, 17),
                sub,
                500,
                "middle",
            )
        else:
            x, y = dim(170, 230, 693), dim(89, 106, 135)
            z = dim(0.81, 0.98, 1.22)
            add(f'<g transform="translate({x} {y}) scale({z})">')
            for i, r in enumerate([64, 77, 89]):
                add(
                    f'<circle r="{r}" fill="none" stroke="{hues[i]}" stroke-opacity=".24"/>'
                )
                add(
                    f'<circle r="{r}" fill="none" stroke="{hues[i]}" stroke-width="3" stroke-linecap="round" stroke-dasharray="{r * 0.9} {r * 0.27} 5 {r * 5.035}" class="orbit d{i}"/>'
                )
            circle(0, 0, 57, blue, 0.1, "breathe")
            glyph("shield", 0, 0, 1.23, mint)
            add("</g>")
            center = pad if wide else w / 2
            anchor = "start" if wide else "middle"
            Y = dim(205, 236, 68)
            label(
                center,
                Y,
                "GOF-DF    /    SEGURANÇA",
                dim(14, 17, 20),
                blue,
                700,
                anchor,
                1,
            )
            label(
                center,
                Y + dim(43, 52, 73),
                title,
                dim(32, 42, 55),
                ink,
                720,
                anchor,
                -1,
            )
            label(
                center,
                Y + dim(74, 91, 115),
                "Da coleta à publicação",
                dim(18, 21, 26),
                sub,
                500,
                anchor,
            )
            tile(10, h - 50, w - 20, 40, 18, glass, blue, 0.96)
            label(
                w / 2,
                h - 24,
                "Privacidade  ·  Integridade  ·  Continuidade",
                dim(14, 18, 21),
                ink,
                600,
                "middle",
                -0.25,
            )
    elif name in ids:
        i = ids.index(name)
        category, title, desc, _, *rows = sc[i]
        private = name in ("contratos", "salvaguardas")
        header(
            "PRÉVIA INTERNA" if private else "PAINEL PÚBLICO",
            title,
            violet if private else blue,
        )
        Y = dim(88, 108, 134)
        step = dim(139, 159, 0)
        h = Y + (3 * step if not wide else 286) + 12
        cw = (w - 4 * pad) / 3 if wide else w - 2 * pad
        ch = 274 if wide else step - 12
        for j, (a, b, note, k) in enumerate(rows):
            c = hues[j]
            x = pad + j * (cw + pad) if wide else pad
            y = Y + j * step
            if j < 2:
                if wide:
                    stream(f"M{x + cw} {y + ch / 2}h{pad}", c, j)
                else:
                    stream(f"M{x + 33} {y + ch}v12", c, j)
            tile(x, y, cw, ch, 18, glass, c)
            tile(x, y, cw, ch, 18, c, "none", 0.04, f"focus f{j}")
            if wide:
                glyph(k, x + cw / 2, y + 55, 0.92, c)
                label(x + cw / 2, y + 119, a, 20, ink, 680, "middle", -0.4)
                label(x + cw / 2, y + 147, b, 17, c, 600, "middle")
                for row, u in enumerate(textwrap.wrap(note, 24)):
                    label(x + cw / 2, y + 184 + row * 25, u, 17, sub, 450, "middle")
            else:
                glyph(k, x + dim(33, 43, 0), y + 37, dim(0.48, 0.63, 0), c)
                tx = x + dim(64, 87, 0)
                label(tx, y + 30, a, dim(18, 21, 0), ink, 680, ls=-0.3)
                label(tx, y + dim(53, 58, 0), b, dim(15, 18, 0), c, 550)
                for row, u in enumerate(textwrap.wrap(note, 36 if mobile else 41)):
                    label(
                        x + 14,
                        y + dim(78, 85, 0) + row * dim(19, 22, 0),
                        u,
                        dim(15, 17, 0),
                        sub,
                        450,
                    )
    else:
        title, category, desc, rows = stories[name]
        header(category, title, amber if name == "avisos" else blue)
        n = len(rows)
        Y = dim(88, 110, 134)
        step = dim(82, 91, 82) if name != "dinheiro" else dim(93, 102, 93)
        h = Y + step * n + dim(36, 44, 52)
        x = dim(32, 47, 68)
        stream(f"M{x} {Y + step * 0.43}v{step * (n - 1)}", "url(#vertical)")
        for j, (a, b, k, tag) in enumerate(rows):
            c = hues[j]
            y = Y + step * j
            mid = y + (step - 10) / 2
            left = dim(58, 78, 112)
            tile(left, y, w - pad - left, step - 10, 16, glass, c)
            tile(left, y, w - pad - left, step - 10, 16, c, "none", 0.05, f"focus f{j}")
            circle(x, mid, dim(17, 22, 28), glass)
            circle(x, mid, dim(17, 22, 28), c, 0.15, f"breathe d{j}")
            tx = left + dim(12, 16, 80)
            if wide:
                glyph("screen" if name == "dinheiro" else k, left + 41, mid, 0.55, c)
            if name == "avisos":
                tile(x - 17, mid - 18, 34, 36, 8, glass, c)
                tile(x - 16, mid - 17, 32, 7, 3, c)
            label(
                x,
                mid + (4 if name == "avisos" else 0) + dim(5, 6, 8),
                tag,
                dim(14, 16, 17) if name == "avisos" else dim(14, 16, 20),
                c,
                700,
                "middle",
            )
            if wide and name != "dinheiro":
                pos = w - pad - 105
                if name == "seguranca":
                    label(
                        pos,
                        mid + 6,
                        [
                            "***.•••.•••-**",
                            "Somente leitura",
                            "Máscara de CPF",
                            "HTML e JSON",
                            "Página pública",
                        ][j],
                        16,
                        c,
                        650,
                        "middle",
                    )
                    if j == 0:
                        stream(f"M{pos - 55} {mid + 15}h110", c)
                if name == "avisos":
                    label(pos, mid + 7, tag + " DEZ", 20, c, 700, "middle")
                    stream(f"M{pos - 58} {mid + 16}h116", c, j)
                if name == "fronteiras":
                    label(
                        pos,
                        mid + 5,
                        ["Origem", "Privado", "Temporário", "Público"][j],
                        17,
                        c,
                        650,
                        "middle",
                    )
                    for delta in [-73, 73]:
                        circle(pos + delta, mid, 5, c, 0.9, f"breathe d{j}")
                if name == "portoes":
                    for t in range(1 if j == 3 else 2):
                        px = pos - 20 + 40 * t if j != 3 else pos
                        circle(px, mid, 15, c, 0.15)
                        line(
                            f"M{px - 7} {mid}l5 5 10 -11",
                            c,
                            3,
                            1,
                            "draw",
                            'pathLength="100"',
                        )
                if name == "ciclo-contrato":
                    label(
                        pos,
                        mid + 5,
                        [
                            "Termos",
                            "Classificação",
                            "Limite legal",
                            "90 · 180 · 365 dias",
                        ][j],
                        17,
                        c,
                        650,
                        "middle",
                    )
                    if j == 3:
                        stream(f"M{pos - 72} {mid + 15}h144", c)
            if name == "dinheiro":
                label(tx, y + 29, a, dim(16, 19, 23), ink, 650)
                label(w - pad - 12, y + 29, b, dim(16, 20, 23), c, 700, "end")
                length = w - pad - 14 - tx
                tile(tx, y + 43, length, 9, 4, c, "none", 0.14)
                amount = length * float(b.split()[1].replace(",", ".")) / 126.67
                tile(tx, y + 43, round(amount, 2), 9, 4, c)
                circle(tx + round(amount, 2), y + 47.5, 6, c, 0.5, f"breathe d{j}")
                label(tx, y + 73, k, dim(14, 17, 18), sub, 500)
            else:
                label(tx, y + dim(27, 31, 31), a, dim(17, 20, 23), ink, 650, ls=-0.26)
                label(tx, y + dim(52, 60, 58), b, dim(14, 17, 19), sub, 480, ls=-0.16)
        label(w / 2, h - 17, desc, dim(13, 16, 19), sub, 550, "middle")
    css = """
    .beam{animation:pass 4s linear infinite}
    @keyframes pass{from{stroke-dashoffset:12}to{stroke-dashoffset:-88}}
    .swell{animation:drift 8s ease-in-out infinite}
    @keyframes drift{50%{transform:translateY(-9px)}}
    .orbit{animation:orbit 8s linear infinite}
    @keyframes orbit{to{transform:rotate(360deg)}}
    .breathe{animation:light 4s ease-in-out infinite}
    @keyframes light{50%{opacity:.48}}
    .focus{animation:focus 12s ease-in-out infinite}
    @keyframes focus{0%,100%{opacity:.035}9%{opacity:.18}20%,90%{opacity:.035}}
    .d1{animation-delay:-1s}.d2{animation-delay:-2s}.d3{animation-delay:-3s}.d4{animation-delay:-3.6s}
    """
    count = 3 if name in ids or name in ["hero", "escudo"] else n
    css += "".join(
        f".f{i}{{animation-delay:{round(12 * i / count, 2)}s}}" for i in range(count)
    )
    gradient = f'<stop stop-color="{blue}"/><stop offset=".52" stop-color="{violet}"/><stop offset="1" stop-color="{mint}"/>'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">
    <title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>
    <defs><linearGradient id="spectrum" gradientUnits="userSpaceOnUse" x1="0" x2="{w}">{gradient}</linearGradient>
    <linearGradient id="vertical" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="{h}">{gradient}</linearGradient>
    <radialGradient id="glow" cx=".85" cy=".12" r=".85"><stop stop-color="{violet}" stop-opacity=".17"/><stop offset="1" stop-color="{violet}" stop-opacity="0"/></radialGradient>
    <radialGradient id="aqua" cx=".05" cy=".9" r=".78"><stop stop-color="{blue}" stop-opacity=".14"/><stop offset="1" stop-color="{blue}" stop-opacity="0"/></radialGradient>
    <clipPath id="edge"><rect width="{w}" height="{h}" rx="24"/></clipPath></defs>
    <style>text{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}}@media(prefers-reduced-motion:no-preference){{{ANIMATIONS}{css}}}</style>
    <g clip-path="url(#edge)"><rect width="{w}" height="{h}" fill="{bg}"/><rect width="{w}" height="{h}" fill="url(#glow)"/><rect width="{w}" height="{h}" fill="url(#aqua)"/>{"".join(art)}</g></svg>"""


def render(name, mode, dark):
    if name in ("monitoramento", "atualidade"):
        return signal_map(
            mode != "amplo", dark, name == "monitoramento", mode == "tablet"
        )
    return visual(name, mode, dark)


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
                attr in ("href", "src")
                and not value.startswith(("#", "data:image/png;base64,"))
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
        for mode in ("amplo", "tablet", "cel"):
            for dark in (False, True):
                raw = render(name, mode, dark)
                for fixed in (False, True):
                    result = still(raw) if fixed else raw
                    validate(result, fixed)
                    filename = (
                        "gof-"
                        + name
                        + ("-fixo" if fixed else "")
                        + ("-" + mode if mode != "amplo" else "")
                        + ("" if dark else "-claro")
                        + ".svg"
                    )
                    out[filename] = (
                        "\n".join(
                            line.rstrip() for line in result.rstrip().splitlines()
                        )
                        + "\n"
                    ).encode("utf-8")
    if len(out) != 204:
        raise ValueError("Esperadas 17 figuras com 12 variantes cada")
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "saida", type=Path, help="Pasta das figuras, por exemplo docs/img"
    )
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
            parser.error(
                "Os dois documentos devem referenciar cada variante exatamente uma vez."
            )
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
        changed.extend(
            sorted(x.name for x in args.saida.glob("gof-*.svg") if x.name not in out)
        )
        if changed:
            parser.error("Ausentes, extras ou divergentes: " + ", ".join(changed))
    print(f"{len(out)} variantes verificadas. {len(changed)} arquivos gravados.")


if __name__ == "__main__":
    main()
