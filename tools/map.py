"""Usage: python tools/map.py <Overpass variable TTF>"""
import math
import re
import sys
from itertools import accumulate
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ASSETS = Path(__file__).resolve().parent.parent / "assets"
NIGHT, PLATFORM, RAIL, TEXT, MUTED, THREAT = "#0d1b2a", "#14283c", "#2b4a66", "#edf4f8", "#a5bbca", "#ff5d5d"
TRAIN, RADIUS = 24, 26
LINES = [
    ("Security", "#a8e05f", "shield", "linux kali ansible nginx apache"),
    ("AI", "#ffc44d", "network", "python pytorch sklearn fastapi"),
    ("Back-end", "#56b8ff", "braces", "java spring csharp dotnet nodejs nestjs php go rust cpp kafka"),
    ("Full stack", "#ff8a78", "window", "typescript javascript react nextjs angular tailwind flutter dart android"),
    ("Databases", "#4fe0c0", "cylinder", "postgresql sqlserver mysql redis"),
    ("Cloud", "#bba3ff", "cloud", "azure gcp docker kubernetes githubactions git"),
]
SHIELD = "M0-13C4-10 8-9 11-9V-1C11 7 6 12 0 15C-6 12-11 7-11-1V-9C-8-9-4-10 0-13Z"
SIGNS = {
    "shield": f'<path d="{SHIELD}" transform="scale(.8)"/>',
    "network": '<path d="M-9-7L0 0L9-7M-9 7L0 0L9 7M-9-7V7M9-7V7"/>'
    + "".join(f'<circle class="neuron" style="animation-delay:{d}s" cx="{x}" cy="{y}" r="3.2"/>'
              for d, x, y in [(0, -9, -7), (0.2, -9, 7), (0.6, 0, 0), (1, 9, -7), (1.2, 9, 7)]),
    "braces": '<path d="M-5-9C-12-9-5 0-12 0C-5 0-12 9-5 9M5-9C12-9 5 0 12 0C5 0 12 9 5 9"/>',
    "window": '<path d="M-11-9H11V9H-11ZM-11-3H11M-7-6H-6.9"/>',
    "cylinder": '<path d="M-9-7V7C-9 11 9 11 9 7V-7M-9 0C-9 4 9 4 9 0"/><ellipse cy="-7" rx="9" ry="3.4"/>',
    "cloud": '<path d="M-7 7H7C13 7 13-1 7-2C6-10-5-10-6-3C-13-3-13 7-7 7Z"/>',
}
STYLE = """
.rail{fill:none;stroke-width:7;stroke-linejoin:round}
.train{fill:none;stroke:#edf4f8;stroke-width:5;stroke-linecap:round;stroke-linejoin:round;stroke-dashoffset:var(--parked)}
.sign{fill:none;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
.neuron{stroke:none;fill:#ffc44d}
.packet{fill:none;stroke:#ff5d5d;stroke-width:4.5;stroke-linecap:round}
.halo{stroke:#0d1b2a;stroke-width:11}
.alarm{fill:none;stroke:#ff5d5d;stroke-width:3;opacity:0;transform-box:fill-box;transform-origin:center}
@media (prefers-reduced-motion:no-preference){
.train{animation:ride var(--time) linear var(--wait) infinite}
.neuron{animation:fire 2.4s ease-in-out infinite}
.packet{animation:attack 7s linear infinite}
.burst{animation:burst 7s linear infinite}
.alarm{animation:alarm 7s ease-out infinite}
}
@keyframes ride{from{stroke-dashoffset:var(--start)}to{stroke-dashoffset:var(--end)}}
@keyframes fire{0%,45%,100%{opacity:.35}15%{opacity:1}}
@keyframes burst{0%{opacity:0;transform:scale(1)}3%,56%{opacity:1;transform:scale(1)}59%{opacity:1;transform:scale(1.5)}64%,100%{opacity:0;transform:scale(.4)}}
@keyframes alarm{0%,56%{opacity:0;transform:scale(.95)}58%{opacity:1;transform:scale(1)}74%,100%{opacity:0;transform:scale(1.35)}}
"""


class Face:
    def __init__(self, source, weight):
        font = instantiateVariableFont(TTFont(source), {"wght": weight})
        self.glyphs, self.cmap, self.unit = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm

    def width(self, text, size):
        return sum(self.glyphs[self.cmap[ord(c)]].width for c in text) * size / self.unit

    def draw(self, text, x, y, size, color):
        scale = size / self.unit
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for char in text:
            glyph = self.glyphs[self.cmap[ord(char)]]
            glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
            x += glyph.width * scale
        return f'<path fill="{color}" d="{pen.getCommands()}"/>'


def icon(name, x, y, size):
    code = (ASSETS / "stack" / f"{name}.svg").read_text("utf-8").strip()
    code = re.sub(r'\bid="([^"]+)"', rf'id="{name}-\1"', code)
    code = re.sub(r"url\(#([^)]+)\)", rf"url(#{name}-\1)", code)
    code = re.sub(r'href="#([^"]+)"', rf'href="#{name}-\1"', code)
    head, body = re.match(r"(<svg[^>]*>)(.*)", code, re.S).groups()
    fill = ' fill="none"' if 'fill="none"' in head else ""
    box = re.search(r'viewBox="[^"]+"', head).group()
    return f'<svg x="{x:g}" y="{y:g}" width="{size}" height="{size}" {box}{fill}>{body}'


def station(name, color, x, y, size):
    half = size / 2 + 3
    return (f'<rect x="{x - half:g}" y="{y - half:g}" width="{size + 6}" height="{size + 6}" rx="{size * .3:g}" '
            f'fill="{NIGHT}" stroke="{color}" stroke-width="2"/>' + icon(name, x - size / 2, y - size / 2, size))


def toward(start, end, distance):
    share = min(distance, math.dist(start, end) / 2) / math.dist(start, end)
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share


def rounded(points, radius):
    corners = [point for index, point in enumerate(points) if not index or math.dist(point, points[index - 1]) > .5]
    turns = [(toward(corner, before, radius), corner, toward(corner, after, radius))
             for before, corner, after in zip(corners, corners[1:], corners[2:])]
    show = "{0[0]:.1f} {0[1]:.1f}".format
    path = "M" + show(corners[0]) + "".join(f"L{show(start)}Q{show(corner)} {show(end)}" for start, corner, end in turns) + "L" + show(corners[-1])
    trace = [corners[0]]
    for start, corner, end in turns:
        trace += [tuple((1 - t) ** 2 * start[k] + 2 * t * (1 - t) * corner[k] + t * t * end[k] for k in (0, 1))
                  for t in (step / 12 for step in range(13))]
    return path, trace + [corners[-1]]


def distances(trace):
    return list(accumulate((math.dist(a, b) for a, b in zip(trace, trace[1:])), initial=0))


def rail(points, color, radius=RADIUS):
    return f'<path class="rail" stroke="{color}" d="{rounded(points, radius)[0]}"/>'


def train(points, index, parked, radius=RADIUS):
    path, trace = rounded(points, radius)
    total = distances(trace)[-1]
    period = TRAIN + total + 60
    return (f'<path class="train" stroke-dasharray="{TRAIN} {total + 60:.1f}" d="{path}" style="--start:{period + TRAIN + 4:.1f};'
            f'--end:{period - total - 30:.1f};--parked:{period - total * parked:.1f};--time:{total / 95:.1f}s;--wait:{-index * 2.3:.1f}s"/>')


def attack(points, radius=RADIUS):
    trace = rounded(points, radius)[1]
    done = distances(trace)
    steps = [f"{step / done[-1] * 56:.2f}%{{transform:translate({x:.1f}px,{y:.1f}px)}}" for step, (x, y) in zip(done, trace)]
    x, y = trace[-1]
    steps.append(f"100%{{transform:translate({x:.1f}px,{y:.1f}px)}}")
    parked = trace[len(trace) // 3]
    return (f"@keyframes attack{{{''.join(steps)}}}.packet{{transform:translate({parked[0]:.1f}px,{parked[1]:.1f}px)}}",
            '<g class="packet"><g class="burst"><path class="halo" d="M-6-6L6 6M6-6L-6 6"/><path d="M-6-6L6 6M6-6L-6 6"/></g></g>')


def sign(kind, color, x, y):
    return (f'<circle cx="{x}" cy="{y}" r="20" fill="{NIGHT}" stroke="{color}" stroke-width="2.5"/>'
            f'<g class="sign" stroke="{color}" transform="translate({x} {y}) scale(.95)">{SIGNS[kind]}</g>')


def page(width, height, style, body):
    names = "; ".join(f"{name}: {tools.replace(' ', ', ')}" for name, _, _, tools in LINES)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">'
            f"<title>Kleberson Duarte, full-stack developer. {names}</title><style>{STYLE}{style}</style>"
            f'<defs><clipPath id="card"><rect width="{width}" height="{height}" rx="16"/></clipPath></defs>'
            f'<g clip-path="url(#card)"><rect width="{width}" height="{height}" fill="{NIGHT}"/>{"".join(body)}</g></svg>')


def wide(bold, medium):
    width, height, hub, slot, top, gap = 1000, 540, 344, 10, 162, 66
    middle = top + gap * 2.5
    rails, trains, stops = [], [], []
    for index, (name, color, kind, tools) in enumerate(LINES):
        y, lane = top + index * gap, middle + (index - 2.5) * slot
        reach = abs(y - lane)
        enter, leave = hub - 28, hub + 28
        incoming = [(0, y), (enter - reach, y), (enter, lane)]
        points = incoming + [(leave, lane), (leave + reach, y), (width, y)]
        rails.append(rail(points, color))
        trains.append(train(points, index, (.62, .86, .2, .97, .8, .3)[index]))
        if not index:
            style, packet = attack([*incoming[:2], (enter, lane), (hub - 27, lane)])
        stops += [sign(kind, color, 46, y), bold.draw(name, 78, y - 12, 19, color)]
        start = leave + reach + 34
        stops += [station(tool, color, start + step * 52, y, 34) for step, tool in enumerate(tools.split())]
    tall = slot * 5 + 40
    pill = f'x="{hub - 19}" y="{middle - tall / 2:g}" width="38" height="{tall}" rx="19"'
    gate = (f'<rect class="alarm" {pill}/><rect {pill} fill="{NIGHT}" stroke="{TEXT}" stroke-width="4"/>'
            f'<path fill="{TEXT}" d="{SHIELD}" transform="translate({hub} {middle - 1:g})"/>')
    head = [bold.draw("Kleberson Duarte", 38, 70, 54, TEXT),
            medium.draw("Full-stack developer", 40, 104, 21, MUTED)]
    return page(width, height, style, head + rails + trains + [packet, gate] + stops)


def narrow(bold, medium):
    width, height, slot, first, top, gap = 390, 606, 8, 18, 196, 72
    rails, trains, stops = [], [], []
    for index, (name, color, _, tools) in enumerate(LINES):
        lane, y = first + (5 - index) * slot, top + index * gap
        points = [(lane, 104), (lane, y), (width, y)]
        rails.append(rail(points, color, 10))
        trains.append(train(points, index, .97, 10))
        if not index:
            style, packet = attack([(width + 10, 134), (180, 134), (90, 134)])
        stops.append(bold.draw(name, 72, y - 23, 17, color))
        stops += [station(tool, color, 80 + step * 29, y, 21) for step, tool in enumerate(tools.split())]
    center = first + slot * 2.5
    pill = f'x="{center - 32:g}" y="117" width="64" height="34" rx="17"'
    gate = (f'<rect class="alarm" {pill}/><rect {pill} fill="{NIGHT}" stroke="{TEXT}" stroke-width="3.5"/>'
            f'<path fill="{TEXT}" d="{SHIELD}" transform="translate({center:g} 133.5) scale(.82)"/>')
    head = [bold.draw("Kleberson Duarte", 18, 48, 40, TEXT),
            medium.draw("Full-stack developer", 19, 78, 19, MUTED)]
    return page(width, height, style, head + rails + trains + [packet, gate] + stops)


def link(bold, text, color):
    width = round(bold.width(text, 17) + 40)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="40" viewBox="0 0 {width} 40" role="img"><title>{text}</title>'
            f'<rect x="1" y="1" width="{width - 2}" height="38" rx="9" fill="{NIGHT}" stroke="{color}" stroke-width="2"/>'
            f"{bold.draw(text, 20, 26, 17, TEXT)}</svg>")


def main():
    bold, medium = Face(sys.argv[1], 800), Face(sys.argv[1], 600)
    files = {"map.svg": wide(bold, medium), "map-narrow.svg": narrow(bold, medium),
             "link-portfolio.svg": link(bold, "Portfolio", "#a8e05f"), "link-linkedin.svg": link(bold, "LinkedIn", "#56b8ff"),
             "link-gmail.svg": link(bold, "Gmail", "#ff8a78")}
    for name, code in files.items():
        (ASSETS / name).write_text(code, "utf-8", newline="\n")


if __name__ == "__main__":
    main()
