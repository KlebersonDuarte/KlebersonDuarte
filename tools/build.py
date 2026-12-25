"""Usage: python tools/build.py <Overpass variable TTF> <folder with the logo SVG files>"""
import math
import re
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FONT, LOGOS = Path(sys.argv[1]), Path(sys.argv[2])
ASSETS = Path(__file__).resolve().parent.parent / "assets"
SECONDS_PER_UNIT = 1 / 70


class Face:
    def __init__(self, weight):
        self.font = instantiateVariableFont(TTFont(FONT), {"wght": weight})
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.unit = self.font["head"].unitsPerEm

    def width(self, text, size):
        return sum(self.glyphs[self.cmap[ord(c)]].width for c in text) * size / self.unit

    def path(self, text, x, y, size, anchor="start"):
        scale = size / self.unit
        x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * self.width(text, size)
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for char in text:
            glyph = self.glyphs[self.cmap[ord(char)]]
            glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
            x += glyph.width * scale
        return pen.getCommands()


BOLD, MEDIUM = Face(800), Face(600)

THEMES = {
    "light": dict(ink="#14233C", muted="#4A5B78", hole="#FFFFFF", backend="#1667D9",
                  ai="#C2307E", mobile="#D9600F", security="#0B8A5B", plate="#FFFFFF"),
    "dark": dict(ink="#EEF2F8", muted="#A9B6CB", hole="#0D1117", backend="#4C9AFF",
                 ai="#F373B2", mobile="#FF9D47", security="#35C48D", plate="#0D1117"),
}
LINES = {"backend": "Back-end", "ai": "AI", "mobile": "Mobile", "security": "Security"}

WIDE = dict(
    size=(1200, 620), name=(40, 92, 74), about=[(42, 136, "Software developer in São Bernardo do Campo, Brazil")],
    about_size=26, parked=dict(backend=33, ai=88, mobile=30, security=72), label=21, plate=20, stroke=11,
    routes={
        "backend": [(150, 400), (760, 400), (840, 320), (1140, 320)],
        "ai": [(570, 400), (570, 330), (650, 250), (735, 250), (825, 160), (1090, 160)],
        "mobile": [(885, 320), (885, 440), (945, 500), (1100, 500)],
        "security": [(230, 400), (230, 480), (300, 550), (790, 550)],
    },
    plates={"backend": (40, 400, "start"), "ai": (1090, 160, "start"),
            "mobile": (1100, 500, "start"), "security": (790, 550, "start")},
    stations=[
        ("AuthenticationSystem", 230, 400, "above", "backend security"),
        ("Financial API", 385, 400, "below", "backend"),
        ("Appointments API", 570, 400, "below", "backend ai"),
        ("OrderFlow", 732, 400, "below", "backend"),
        ("SupportFlow", 885, 320, "above", "backend mobile"),
        ("TransferGuard", 1060, 320, "below", "backend"),
        ("AgentBridge", 680, 250, "above", "ai"),
        ("DocMind", 880, 160, "above", "ai"),
        ("TriagemPT", 1010, 160, "below", "ai"),
        ("InspectTrail", 965, 500, "below", "mobile"),
        ("PocketTransit", 1045, 500, "above", "mobile"),
        ("SecScan", 350, 550, "below", "security"),
        ("PCAP Analyzer", 520, 550, "above", "security"),
        ("Linux Hardening Lab", 690, 550, "below", "security"),
    ],
)
NARROW = dict(
    size=(600, 1200), name=(24, 72, 62),
    about=[(26, 116, "Software developer in"), (26, 150, "São Bernardo do Campo, Brazil")],
    about_size=29, parked=dict(backend=30, ai=30, mobile=30, security=30), label=26, plate=24, stroke=12,
    routes={
        "backend": [(60, 246), (60, 1155)],
        "ai": [(60, 630), (300, 630), (350, 680), (350, 860)],
        "mobile": [(60, 965), (300, 965), (350, 1015), (350, 1135)],
        "security": [(60, 310), (300, 310), (350, 360), (350, 530)],
    },
    plates={"backend": (24, 224, "start"), "ai": (350, 882, "middle"),
            "mobile": (350, 1157, "middle"), "security": (350, 552, "middle")},
    stations=[
        ("AuthenticationSystem", 60, 310, "over", "backend security"),
        ("Financial API", 60, 440, "right", "backend"),
        ("Appointments API", 60, 630, "over", "backend ai"),
        ("OrderFlow", 60, 770, "right", "backend"),
        ("SupportFlow", 60, 965, "over", "backend mobile"),
        ("TransferGuard", 60, 1105, "right", "backend"),
        ("SecScan", 350, 380, "right", "security"),
        ("PCAP Analyzer", 350, 435, "right", "security"),
        ("Linux Hardening", 350, 490, "right", "security"),
        ("AgentBridge", 350, 700, "right", "ai"),
        ("DocMind", 350, 755, "right", "ai"),
        ("TriagemPT", 350, 810, "right", "ai"),
        ("InspectTrail", 350, 1035, "right", "mobile"),
        ("PocketTransit", 350, 1090, "right", "mobile"),
    ],
)


def progress(route, x, y):
    done, total, found = 0, 0, None
    for (ax, ay), (bx, by) in zip(route, route[1:]):
        length = math.dist((ax, ay), (bx, by))
        offset = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / length
        if found is None and -1 <= offset <= length + 1 and \
                math.dist((x, y), (ax + (bx - ax) * offset / length, ay + (by - ay) * offset / length)) < 2:
            found = done + offset
        done += length
        total += length
    if found is None:
        raise ValueError(f"station {x},{y} is off its line")
    return found / total, total


def label(text, x, y, place, size):
    gap = size * 1.05
    return {
        "above": lambda: BOLD.path(text, x, y - gap, size, "middle"),
        "below": lambda: BOLD.path(text, x, y + gap + size * 0.66, size, "middle"),
        "right": lambda: BOLD.path(text, x + gap + 2, y + size * 0.34, size),
        "over": lambda: BOLD.path(text, x + gap + 2, y - size * 0.62, size),
    }[place]()


def variables(theme):
    return "".join(f"--{name}:{value};" for name, value in THEMES[theme].items())


def draw_map(layout, theme=None):
    c = THEMES[theme] if theme else {name: f"var(--{name})" for name in THEMES["light"]}
    width, height = layout["size"]
    names = ", ".join(s[0] for s in layout["stations"])
    css = [
        ".train{offset-rotate:auto;animation:ride linear infinite}",
        "@keyframes ride{0%{offset-distance:0%;opacity:0}3%,97%{opacity:1}100%{offset-distance:100%;opacity:0}}",
        ".arrival{transform-box:fill-box;transform-origin:center;opacity:0;animation:arrival ease-out infinite}",
        "@keyframes arrival{0%{opacity:.75;transform:scale(1)}14%,100%{opacity:0;transform:scale(2.5)}}",
        "@media(prefers-reduced-motion:reduce){.train{animation:none;offset-distance:var(--stop)}.arrival{animation:none}}",
    ]
    background = ""
    if not theme:
        css.append(f"svg{{{variables('light')}}}@media(prefers-color-scheme:dark){{svg{{{variables('dark')}}}}}")
        background = f'<rect width="{width}" height="{height}" rx="20" fill="{c["hole"]}"/>'
    tracks, trains, halos, stops, labels, plates = [], [], [], [], [], []
    durations = {}
    for key, route in layout["routes"].items():
        d = "M" + "L".join(f"{x} {y}" for x, y in route)
        durations[key] = progress(route, *route[0])[1] * SECONDS_PER_UNIT
        tracks.append(f'<path d="{d}" stroke="{c[key]}"/>')
        css.append(f'.{key}{{--stop:{layout["parked"][key]}%;offset-path:path("{d}");animation-duration:{durations[key]:.2f}s}}')
        trains.append(f'<g class="train {key}"><rect x="-23" y="-9" width="46" height="18" rx="7" fill="{c["ink"]}"/>'
                      f'<path d="M-15-3h7v6h-7zM-4-3h7v6h-7zM8-3h8v6h-8z" fill="{c[key]}"/></g>')
    radius = layout["stroke"] * 0.95
    for text, x, y, place, served in layout["stations"]:
        lines = served.split()
        r = radius * (1.35 if len(lines) > 1 else 1)
        for key in lines:
            share, _ = progress(layout["routes"][key], x, y)
            halos.append(f'<circle class="arrival" cx="{x}" cy="{y}" r="{r:.1f}" fill="{c[key]}" '
                         f'style="animation-duration:{durations[key]:.2f}s;animation-delay:{share * durations[key]:.2f}s"/>')
        stops.append(f'<circle cx="{x}" cy="{y}" r="{r:.1f}" fill="{c["hole"]}" stroke="{c["ink"]}" stroke-width="{4.5 if len(lines) > 1 else 3.5}"/>')
        labels.append(label(text, x, y, place, layout["label"]))
    for key, (x, y, anchor) in layout["plates"].items():
        size = layout["plate"]
        w, h = BOLD.width(LINES[key], size) + size * 1.3, size * 1.75
        left = x if anchor == "start" else x - w / 2
        plates.append(f'<rect x="{left:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="6" fill="{c[key]}"/>'
                      f'<path d="{BOLD.path(LINES[key], left + w / 2, y + size * 0.35, size, "middle")}" fill="{c["plate"]}"/>')
    nx, ny, ns = layout["name"]
    about = "".join(f'<path d="{MEDIUM.path(t, x, y, layout["about_size"])}"/>' for x, y, t in layout["about"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">'
            f'<title>Kleberson Duarte, software developer. Transit map of projects: {names}</title><style>{"".join(css)}</style>{background}'
            f'<path d="{BOLD.path("Kleberson Duarte", nx, ny, ns)}" fill="{c["ink"]}"/><g fill="{c["muted"]}">{about}</g>'
            f'<g fill="none" stroke-width="{layout["stroke"]}" stroke-linejoin="round" stroke-linecap="round">{"".join(tracks)}</g>'
            f'{"".join(plates)}{"".join(halos)}{"".join(trains)}{"".join(stops)}<path d="{"".join(labels)}" fill="{c["ink"]}"/></svg>\n')


def draw_link(text):
    size, height = 22, 46
    width = BOLD.width(text, size) + 44
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height}" width="{width:.0f}" height="{height}">'
            f'<rect width="{width:.0f}" height="{height}" rx="8" fill="#1667D9"/>'
            f'<path d="{BOLD.path(text, width / 2, 30.5, size, "middle")}" fill="#fff"/></svg>\n')


def draw_bullet(key):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 24" width="48" height="24">'
            f'<path d="M4 12H44" stroke="{THEMES["light"][key]}" stroke-width="8" stroke-linecap="round"/>'
            f'<circle cx="24" cy="12" r="8" fill="#fff" stroke="#14233C" stroke-width="3"/></svg>\n')


def draw_tile(slug, text):
    raw = (LOGOS / f"{slug}.svg").read_text(encoding="utf-8")
    raw = re.sub(r"<\?xml.*?\?>|<!--.*?-->|<!DOCTYPE.*?>|<title>.*?</title>", "", raw, flags=re.S).strip()
    head = re.match(r"<svg[^>]*>", raw).group(0)
    box = re.search(r'viewBox="([^"]+)"', head).group(1)
    fill = re.search(r'\sfill="([^"]+)"', head)
    body = raw[len(head):raw.rindex("</svg>")]
    size = min(13.5, 13.5 * 86 / MEDIUM.width(text, 13.5))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 96 101" width="96" height="101">'
            f'<rect x="1" y="1" width="94" height="94" rx="10" fill="#F3F6FB" stroke="#C9D3E2" stroke-width="1.5"/>'
            f'<svg x="27" y="14" width="42" height="42" viewBox="{box}"{f" fill={chr(34)}{fill.group(1)}{chr(34)}" if fill else ""}>{body}</svg>'
            f'<path d="{MEDIUM.path(text, 48, 79, size, "middle")}" fill="#14233C"/></svg>\n')


STACK = {
    "java": "Java", "csharp": "C#", "cplusplus": "C++", "python": "Python", "typescript": "TypeScript",
    "javascript": "JavaScript", "php": "PHP", "go": "Go", "rust": "Rust", "kotlin": "Kotlin", "dart": "Dart",
    "spring": "Spring Boot", "dotnetcore": ".NET", "nodejs": "Node.js", "nestjs": "NestJS", "fastapi": "FastAPI",
    "react": "React", "nextjs": "Next.js", "angular": "Angular", "flutter": "Flutter", "android": "Android",
    "postgresql": "PostgreSQL", "microsoftsqlserver": "SQL Server", "mysql": "MySQL", "redis": "Redis", "apachekafka": "Kafka",
    "azure": "Azure", "googlecloud": "Google Cloud", "docker": "Docker", "githubactions": "GitHub Actions",
    "linux": "Linux", "ansible": "Ansible", "nginx": "Nginx", "apache": "Apache",
    "pytorch": "PyTorch", "scikitlearn": "scikit-learn", "langgraph": "LangGraph", "ollama": "Ollama",
}


def write(name, content):
    target = ASSETS / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8", newline="\n")


for theme in THEMES:
    write(f"map-{theme}.svg", draw_map(WIDE, theme))
write("map-narrow.svg", draw_map(NARROW))
for link in ("Portfolio", "LinkedIn", "Email"):
    write(f"link-{link.lower()}.svg", draw_link(link))
for line in LINES:
    write(f"line-{line}.svg", draw_bullet(line))
for logo, title in STACK.items():
    write(f"stack/{logo}.svg", draw_tile(logo, title))
