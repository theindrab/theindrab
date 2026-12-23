"""Build the profile README images (assets/*.svg).

GitHub blocks web fonts inside README images, so every word is converted
to vector outlines here, using the same fonts as indrab.com.

    pip install fonttools uharfbuzz
    python tools/build.py
"""

import base64
import pathlib
import urllib.request

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / ".fonts"
OUT = ROOT / "assets"

GF = "https://github.com/google/fonts/raw/main/ofl/"
FONT_FILES = {
    "cinzel": "cinzel/Cinzel%5Bwght%5D.ttf",
    "serif": "cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf",
    "serif-it": "cormorantgaramond/CormorantGaramond-Italic%5Bwght%5D.ttf",
    "sans": "intertight/InterTight%5Bwght%5D.ttf",
    "mono": "ibmplexmono/IBMPlexMono-Medium.ttf",
}

GOLD = "#d4af37"
GOLD_HI = "#f3e5ab"


def font_path(key):
    FONTS.mkdir(parents=True, exist_ok=True)
    path = FONTS / FONT_FILES[key].split("/")[-1].replace("%5B", "[").replace("%5D", "]")
    if not path.exists():
        urllib.request.urlretrieve(GF + FONT_FILES[key], path)
    return path


_fonts = {}


def hb_font(key, wght):
    if (key, wght) not in _fonts:
        face = hb.Face(hb.Blob.from_file_path(str(font_path(key))))
        font = hb.Font(face)
        if wght:
            try:
                font.set_variations({"wght": wght})
            except Exception:
                pass  # static font
        _fonts[(key, wght)] = (font, face.upem)
    return _fonts[(key, wght)]


def shape(key, text, size, wght=None, tracking=0.0):
    font, upem = hb_font(key, wght)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": True, "liga": True})
    scale = size / upem
    glyphs, x = [], 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        glyphs.append((info.codepoint, x + pos.x_offset * scale))
        x += pos.x_advance * scale + tracking
    width = x - tracking if glyphs else 0
    return font, scale, glyphs, width


def text_width(key, text, size, wght=None, tracking=0.0):
    return shape(key, text, size, wght, tracking)[3]


def text_path(key, text, size, x, y, wght=None, tracking=0.0, anchor="start"):
    """Return SVG path data for text whose baseline starts at (x, y)."""
    font, scale, glyphs, width = shape(key, text, size, wght, tracking)
    if anchor == "middle":
        x -= width / 2
    elif anchor == "end":
        x -= width
    pen = SVGPathPen(None, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for gid, gx in glyphs:
        font.draw_glyph_with_pen(gid, TransformPen(pen, (scale, 0, 0, -scale, x + gx, y)))
    return pen.getCommands()


def svg(width, height, title, body, defs="", style=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{title}">
<title>{title}</title>
<defs>
  <linearGradient id="gold" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#fceecb"/><stop offset=".5" stop-color="{GOLD}"/><stop offset="1" stop-color="#997a15"/>
  </linearGradient>
  <linearGradient id="hair" x1="0" x2="1">
    <stop offset="0" stop-color="{GOLD}" stop-opacity="0"/><stop offset=".5" stop-color="{GOLD}" stop-opacity=".7"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/>
  </linearGradient>
  {defs}
</defs>
<style>
  {style}
  @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
</style>
{body}
</svg>
"""


def card(width, height):
    return (
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="22" fill="#030303" '
        f'stroke="{GOLD}" stroke-opacity=".22"/>'
    )


# ---------------------------------------------------------------------------
# Banner: the homepage hero, plus the gold-ring portrait
# ---------------------------------------------------------------------------

BANNER_DESKTOP = dict(W=1200, H=470, size=104, gap=26, base=338, sub=15, track=5.2, sub_y=398,
                      line=44, mark=23, mx=52, my=64, site=12.5, pr=70, py=150, rx=560, ry=250, inset=140)
BANNER_MOBILE = dict(W=600, H=540, size=78, gap=18, base=392, sub=17, track=4.4, sub_y=452,
                     line=26, mark=21, mx=36, my=58, site=11.5, pr=88, py=196, rx=300, ry=230, inset=60)


def banner(L=BANNER_DESKTOP):
    W, H = L["W"], L["H"]
    cx = W / 2
    portrait = base64.b64encode((ROOT / "tools" / "portrait.webp").read_bytes()).decode()

    # Headline: "Your" in white, "AI Partner" in gold italic, centred as one line.
    size, gap = L["size"], L["gap"]
    w_your = text_width("serif", "Your", size, 400)
    w_ai = text_width("serif-it", "AI Partner", size, 500)
    left = cx - (w_your + gap + w_ai) / 2
    base = L["base"]
    your = text_path("serif", "Your", size, left, base, 400)
    ai = text_path("serif-it", "AI Partner", size, left + w_your + gap, base, 500)
    ai_x0, ai_x1 = left + w_your + gap, left + w_your + gap + w_ai

    sub_size, sub_track = L["sub"], L["track"]
    sub_w = text_width("sans", "SYSTEMS & STRATEGY", sub_size, 600, sub_track)
    sub = text_path("sans", "SYSTEMS & STRATEGY", sub_size, cx, L["sub_y"], 600, sub_track, "middle")
    line_l = (cx - sub_w / 2 - 22 - L["line"], cx - sub_w / 2 - 22)
    line_r = (cx + sub_w / 2 + 22, cx + sub_w / 2 + 22 + L["line"])
    line_y = L["sub_y"] - 5

    mark = text_path("cinzel", "Indra B", L["mark"], L["mx"], L["my"], 600, 3.4)
    site = text_path("mono", "INDRAB.COM", L["site"], W - L["mx"], L["my"] - 4, None, 3.2, "end")

    pr, py = L["pr"], L["py"]  # portrait radius and centre y
    defs = f"""
  <radialGradient id="glow" cx=".5" cy="1" r=".62">
    <stop offset="0" stop-color="{GOLD}" stop-opacity=".16"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="white" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#cfcfcf"/>
  </linearGradient>
  <linearGradient id="aiGold" gradientUnits="userSpaceOnUse" x1="{ai_x0:.0f}" y1="0" x2="{ai_x1:.0f}" y2="0">
    <stop offset="0" stop-color="{GOLD_HI}"/><stop offset=".45" stop-color="{GOLD}"/><stop offset="1" stop-color="#a88a24"/>
  </linearGradient>
  <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="-160" y1="0" x2="0" y2="0">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff8e1" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <clipPath id="aiClip"><path d="{ai}"/></clipPath>
  <clipPath id="round"><circle cx="{cx}" cy="{py}" r="{pr}"/></clipPath>"""
    style = f"""
  .glow {{ animation: breathe 6s ease-in-out infinite; }}
  .orbit {{ transform-origin: {cx}px {py}px; animation: spin 18s linear infinite; }}
  .sweep {{ animation: sweep 7s ease-in-out infinite; }}
  .rise {{ animation: rise 1.2s ease-out both; }}
  .rise2 {{ animation: rise 1.2s .25s ease-out both; }}
  .rise3 {{ animation: rise 1.2s .5s ease-out both; }}
  @keyframes breathe {{ 0%,100% {{ opacity: .65; }} 50% {{ opacity: 1; }} }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
  @keyframes sweep {{ 0%,55% {{ transform: translateX({ai_x0 - 40:.0f}px); }} 100% {{ transform: translateX({ai_x1 + 220:.0f}px); }} }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}"""
    body = f"""{card(W, H)}
<ellipse class="glow" cx="{cx}" cy="{H - 30}" rx="{L['rx']}" ry="{L['ry']}" fill="url(#glow)"/>
<path d="{mark}" fill="url(#gold)"/>
<path d="{site}" fill="#8a8a8a"/>
<g class="rise">
  <circle cx="{cx}" cy="{py}" r="{pr + 14}" fill="none" stroke="{GOLD}" stroke-opacity=".12"/>
  <g class="orbit"><circle cx="{cx}" cy="{py}" r="{pr + 14}" fill="none" stroke="url(#gold)" stroke-width="2" stroke-linecap="round" stroke-dasharray="120 {2 * 3.1416 * (pr + 14) - 120:.1f}"/></g>
  <image href="data:image/webp;base64,{portrait}" x="{cx - pr}" y="{py - pr}" width="{2 * pr}" height="{2 * pr}" clip-path="url(#round)"/>
</g>
<g class="rise2">
  <path d="{your}" fill="url(#white)"/>
  <path d="{ai}" fill="url(#aiGold)"/>
  <g clip-path="url(#aiClip)"><rect class="sweep" x="-160" y="{base - size * 1.1:.0f}" width="160" height="{size * 1.4:.0f}" fill="url(#shine)"/></g>
</g>
<g class="rise3">
  <line x1="{line_l[0]:.0f}" y1="{line_y}" x2="{line_l[1]:.0f}" y2="{line_y}" stroke="{GOLD}" stroke-opacity=".6"/>
  <path d="{sub}" fill="#a3a3a3"/>
  <line x1="{line_r[0]:.0f}" y1="{line_y}" x2="{line_r[1]:.0f}" y2="{line_y}" stroke="{GOLD}" stroke-opacity=".6"/>
</g>
<rect x="{L['inset']}" y="{H - 34}" width="{W - 2 * L['inset']}" height="1" fill="url(#hair)"/>"""
    return svg(W, H, "Indra B, Your AI Partner. Systems and Strategy.", body, defs, style)


# ---------------------------------------------------------------------------
# HOT Agents thesis card
# ---------------------------------------------------------------------------

def hot_card():
    W, H = 1200, 410
    eyebrow = text_path("mono", "THE THESIS", 12.5, 64, 74, None, 3.4)
    lead_size = 42
    lead = "Every agent I build proves one idea:"
    w_lead = text_width("serif", lead, lead_size, 500)
    head = text_path("serif", lead, lead_size, 64, 128, 500)
    hot = text_path("serif-it", "HOT Agents", lead_size, 64 + w_lead + 14, 128, 600)

    cols = [
        ("H", "Harness", ["Retries, timeouts,", "guardrails and state"]),
        ("O", "Observability", ["A trace for", "every step"]),
        ("T", "Tokenomics", ["Cost per run, budget caps,", "caching, model routing"]),
    ]
    col_w = (W - 128) / 3
    parts = []
    for i, (letter, word, lines) in enumerate(cols):
        x = 64 + i * col_w
        if i:
            parts.append(f'<rect x="{x - 28:.0f}" y="190" width="1" height="150" fill="{GOLD}" fill-opacity=".22"/>')
        parts.append(f'<path class="pulse p{i}" d="{text_path("cinzel", letter, 64, x, 252, 700)}" fill="url(#gold)"/>')
        lx = x + text_width("cinzel", letter, 64, 700) + 16
        parts.append(f'<path d="{text_path("serif", word, 36, lx, 246, 600)}" fill="#f2f2f2"/>')
        for j, line in enumerate(lines):
            parts.append(f'<path d="{text_path("sans", line, 21, x, 298 + j * 31, 400)}" fill="#9a9a9a"/>')

    style = """
  .pulse { animation: pulse 6s ease-in-out infinite; }
  .p1 { animation-delay: 2s; }
  .p2 { animation-delay: 4s; }
  @keyframes pulse { 0%,100% { opacity: .7; } 15% { opacity: 1; filter: drop-shadow(0 0 10px rgba(212,175,55,.55)); } 35% { opacity: .7; } }"""
    body = f"""{card(W, H)}
<path d="{eyebrow}" fill="{GOLD}"/>
<path d="{head}" fill="#f2f2f2"/>
<path d="{hot}" fill="url(#gold)"/>
{"".join(parts)}"""
    return svg(W, H, "Every agent I build proves one idea: HOT Agents. Harness, Observability, Tokenomics.", body, style=style)


HOT_COLS = [
    ("H", "Harness", "Retries, timeouts, guardrails and state"),
    ("O", "Observability", "A trace for every step"),
    ("T", "Tokenomics", "Cost per run, budget caps, caching, model routing"),
]
PULSE = """
  .pulse { animation: pulse 6s ease-in-out infinite; }
  .p1 { animation-delay: 2s; }
  .p2 { animation-delay: 4s; }
  @keyframes pulse { 0%,100% { opacity: .7; } 15% { opacity: 1; filter: drop-shadow(0 0 10px rgba(212,175,55,.55)); } 35% { opacity: .7; } }"""


def hot_card_mobile():
    """The thesis card stacked into rows, readable on a phone."""
    W, x = 600, 40
    parts = [
        f'<path d="{text_path("mono", "THE THESIS", 13, x, 64, None, 3.4)}" fill="{GOLD}"/>',
        f'<path d="{text_path("serif", "Every agent I build", 42, x, 118, 500)}" fill="#f2f2f2"/>',
    ]
    w = text_width("serif", "proves one idea:", 42, 500)
    parts.append(f'<path d="{text_path("serif", "proves one idea:", 42, x, 166, 500)}" fill="#f2f2f2"/>')
    parts.append(f'<path d="{text_path("serif-it", "HOT Agents", 42, x + w + 12, 166, 600)}" fill="url(#gold)"/>')
    y = 250
    for i, (letter, word, detail) in enumerate(HOT_COLS):
        if i:
            parts.append(f'<rect x="{x}" y="{y - 62}" width="{W - 2 * x}" height="1" fill="{GOLD}" fill-opacity=".2"/>')
        parts.append(f'<path class="pulse p{i}" d="{text_path("cinzel", letter, 54, x, y, 700)}" fill="url(#gold)"/>')
        lx = x + text_width("cinzel", letter, 54, 700) + 14
        parts.append(f'<path d="{text_path("serif", word, 36, lx, y - 4, 600)}" fill="#f2f2f2"/>')
        size = 21
        while text_width("sans", detail, size, 400) > W - 2 * x and size > 16:
            size -= 0.5
        parts.append(f'<path d="{text_path("sans", detail, size, x, y + 38, 400)}" fill="#9a9a9a"/>')
        y += 120
    H = y - 120 + 80
    return svg(W, H, "Every agent I build proves one idea: HOT Agents. Harness, Observability, Tokenomics.",
               card(W, H) + "\n" + "\n".join(parts), style=PULSE)


def work_card(number, name, pitch, meta, mobile=False):
    """A project card for the Work section. The whole image links to the repo."""
    style = """
  .nudge { animation: nudge 3.2s ease-in-out infinite; }
  @keyframes nudge { 0%,70%,100% { transform: translateX(0); } 80% { transform: translateX(5px); } }"""
    eyebrow = f"WORK  ·  {number}"
    if not mobile:
        W, H, x = 1200, 250, 64
        lines = [pitch]
        title_y, pitch_y, meta_y, ax, ay = 132, 176, 214, W - 112, 125
    else:
        W, H, x = 600, 330, 40
        words, lines, cur = pitch.split(), [], ""
        for word in words:  # wrap the pitch to the card width
            trial = f"{cur} {word}".strip()
            if text_width("sans", trial, 21, 400) > W - 2 * x - 10:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
        title_y, pitch_y, meta_y, ax, ay = 124, 168, 168 + 31 * len(lines) + 30, W - 76, 92
    parts = [
        f'<path d="{text_path("mono", eyebrow, 13, x, 66 if not mobile else 60, None, 3.4)}" fill="{GOLD}"/>',
        f'<path d="{text_path("serif", name, 52, x, title_y, 600)}" fill="#f2f2f2"/>',
    ]
    for j, line in enumerate(lines):
        parts.append(f'<path d="{text_path("sans", line, 21, x, pitch_y + j * 31, 400)}" fill="#a3a3a3"/>')
    parts.append(f'<path d="{text_path("mono", meta, 12.5, x, meta_y, None, 2.6)}" fill="{GOLD}" fill-opacity=".7"/>')
    parts.append(f'<circle cx="{ax}" cy="{ay}" r="34" fill="none" stroke="{GOLD}" stroke-opacity=".55" stroke-width="1.5"/>')
    parts.append(f'<g class="nudge"><path d="{ARROW}" transform="translate({ax - 7} {ay})" fill="none" stroke="{GOLD_HI}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></g>')
    H = meta_y + 50 if mobile else H
    return svg(W, H, f"{name}: {pitch}", card(W, H) + "\n" + "\n".join(parts), style=style)


# ---------------------------------------------------------------------------
# Buttons
# ---------------------------------------------------------------------------

ARROW = "M0 0h14M8-6l6 6-6 6"


def button(label, primary=False):
    size, track, h = 14, 3.2, 52
    w_text = text_width("sans", label, size, 600, track)
    w = round(w_text + 56 + (30 if primary else 0))
    text = text_path("sans", label, size, 28, 31, 600, track)
    if primary:
        defs = """<linearGradient id="btn" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#f6e7b4"/><stop offset=".55" stop-color="#d4af37"/><stop offset="1" stop-color="#a7841f"/>
  </linearGradient>
  <linearGradient id="gleam" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  <clipPath id="pill"><rect width="{w}" height="{h}" rx="26"/></clipPath>""".replace("{w}", str(w)).replace("{h}", str(h))
        style = f""".gleam {{ animation: gleam 5s ease-in-out infinite; }}
  @keyframes gleam {{ 0%,60% {{ transform: translateX(-80px); }} 100% {{ transform: translateX({w + 80}px); }} }}"""
        body = f"""<rect width="{w}" height="{h}" rx="26" fill="url(#btn)"/>
<g clip-path="url(#pill)"><rect class="gleam" width="60" height="{h}" fill="url(#gleam)" transform="skewX(-20)"/></g>
<path d="{text}" fill="#141109"/>
<path d="{ARROW}" transform="translate({28 + w_text + 14:.0f} 26)" fill="none" stroke="#141109" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>"""
    else:
        defs, style = "", ""
        body = f"""<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="25.25" fill="#050505" stroke="{GOLD}" stroke-opacity=".55" stroke-width="1.5"/>
<path d="{text}" fill="{GOLD_HI}"/>"""
    return svg(w, h, label.title(), body, defs, style)


HOT_KIT_PITCH = "Every agent step gets a safety harness, a trace and a price tag."
HOT_KIT_META = "PYTHON  ·  V0.1  ·  CI  ·  MIT"


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    files = {
        "banner.svg": banner(),
        "banner-mobile.svg": banner(BANNER_MOBILE),
        "hot-agents.svg": hot_card(),
        "hot-agents-mobile.svg": hot_card_mobile(),
        "work-hot-kit.svg": work_card("01", "HOT Kit", HOT_KIT_PITCH, HOT_KIT_META),
        "work-hot-kit-mobile.svg": work_card("01", "HOT Kit", HOT_KIT_PITCH, HOT_KIT_META, mobile=True),
        "btn-book.svg": button("BOOK 30 MIN", primary=True),
        "btn-site.svg": button("INDRAB.COM"),
        "btn-linkedin.svg": button("LINKEDIN"),
    }
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
        print(f"{name:18} {len(content) / 1024:6.1f} KB")
