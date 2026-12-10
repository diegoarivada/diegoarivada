"""Builds the SVG art used by the profile README.

Everything is self-hosted: the Rubik font (SIL OFL) is subset and embedded,
and the icons come from the dev-playbook Lucide-style sprite (ISC).
Cards and the toolbox come in light and dark versions that match GitHub's
own themes, so they sit in the page instead of floating on top of it.
Run from the repo root:  python tools/build_svgs.py
"""
import base64
import html
import io
import pathlib
import re

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONT = ROOT / "tools" / "fonts" / "rubik-latin-wght-normal.woff2"
SPRITE = ROOT / "tools" / "icons.svg"
CHARS = "".join(chr(c) for c in range(32, 127)) + "·’"

HERO = "#0d2a52"
BLUE, RED = "#0a66c2", "#e63946"

# GitHub's own light and dark palettes, so the art blends with the page.
THEMES = {
    "light": dict(bg="#ffffff", border="#d1d9e0", text="#1f2328", muted="#59636e",
                  chip="#f6f8fa", link="#0969da", accent={BLUE: BLUE, RED: "#cf2a37"}),
    "dark": dict(bg="#151b23", border="#3d444d", text="#f0f6fc", muted="#9198a1",
                 chip="#212830", link="#4493f8", accent={BLUE: "#4493f8", RED: "#f0717f"}),
}

# ---------------------------------------------------------------- font ---

def _font_b64():
    font = TTFont(FONT, recalcTimestamp=False)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["*"]
    sub = subset.Subsetter(opts)
    sub.populate(text=CHARS)
    sub.subset(font)
    buf = io.BytesIO()
    subset.save_font(font, buf, opts)
    return base64.b64encode(buf.getvalue()).decode()


FONT_B64 = _font_b64()
_metrics = {}


def _m(weight):
    if weight not in _metrics:
        inst = instantiateVariableFont(TTFont(FONT), {"wght": weight})
        _metrics[weight] = (inst.getBestCmap(), inst["hmtx"].metrics, inst["head"].unitsPerEm)
    return _metrics[weight]


def tw(text, size, weight=400, ls=0.0):
    """Rendered width of text in px."""
    cmap, hmtx, upm = _m(weight)
    units = sum(hmtx[cmap.get(ord(c), cmap[32])][0] for c in text)
    return units * size / upm + ls * len(text)


def wrap(text, size, weight, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and tw(trial, size, weight) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def esc(s):
    return html.escape(s, quote=True)

# --------------------------------------------------------------- icons ---

ICONS = dict(re.findall(r'<symbol id="i-([\w-]+)" viewBox="0 0 24 24">(.*?)</symbol>',
                        SPRITE.read_text(encoding="utf-8")))


def icon(name, x, y, size, stroke, sw=2):
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 24:.4f})" fill="none" '
            f'stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICONS[name]}</g>')

# ----------------------------------------------------------------- svg ---

BASE_CSS = (
    "@font-face{font-family:Rubik;src:url(data:font/woff2;base64,%s) format('woff2');"
    "font-weight:300 900}"
    "text{font-family:Rubik,'Segoe UI',system-ui,-apple-system,sans-serif}"
) % FONT_B64


def svg(name, w, h, title, body, css=""):
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
           f'<title>{esc(title)}</title><style>{BASE_CSS}{css}</style>{body}</svg>\n')
    (OUT / name).write_text(doc, encoding="utf-8")
    print(f"  {name:30} {len(doc) / 1024:6.1f} KB")


def text(x, y, s, size, weight=400, fill="#fff", ls=0.0, opacity=1.0, anchor="start"):
    op = f' fill-opacity="{opacity}"' if opacity < 1 else ""
    ls_attr = f' letter-spacing="{ls}"' if ls else ""
    an = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}"{op}{ls_attr}{an}>{esc(s)}</text>')


def logo(x, y, size, gid):
    s = size / 64
    return (f'<g transform="translate({x} {y}) scale({s:.4f})">'
            f'<rect width="64" height="64" rx="18" fill="url(#{gid})"/>'
            '<g fill="none" stroke="#fff" stroke-width="5.5" stroke-linecap="round" '
            'stroke-linejoin="round"><circle cx="25.5" cy="40" r="10"/><path d="M36 14v36"/>'
            '<path d="M36 42c0-8 4.5-12 12-12"/></g></g>')


def animated_logo(cx, cy):
    """Gradient logo tile that floats, with two slow orbit rings.
    Motion stops under prefers-reduced-motion."""
    css = (".fl{animation:fl 6s ease-in-out infinite alternate}"
           f".sp{{transform-box:view-box;transform-origin:{cx}px {cy}px;"
           "animation:sp 22s linear infinite}"
           f".sp2{{transform-box:view-box;transform-origin:{cx}px {cy}px;"
           "animation:sp 34s linear infinite reverse}"
           "@keyframes fl{to{transform:translateY(-10px)}}"
           "@keyframes sp{to{transform:rotate(360deg)}}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    defs = ('<linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{BLUE}"/><stop offset="1" stop-color="{RED}"/>'
            '</linearGradient><filter id="gl" x="-60%" y="-60%" width="220%" height="220%">'
            '<feGaussianBlur stdDeviation="30"/></filter>')
    art = (f'<circle cx="{cx}" cy="{cy}" r="140" fill="none" stroke="#fff" stroke-opacity=".10"/>'
           f'<g class="sp"><circle cx="{cx}" cy="{cy}" r="140" fill="none" stroke="#fff" '
           'stroke-opacity=".28" stroke-width="2" stroke-dasharray="2 14" stroke-linecap="round"/>'
           f'<circle cx="{cx + 140}" cy="{cy}" r="7" fill="#9cc7ff"/></g>'
           f'<g class="sp2"><circle cx="{cx}" cy="{cy}" r="104" fill="none" stroke="#fff" '
           f'stroke-opacity=".14"/><circle cx="{cx - 104}" cy="{cy}" r="5" fill="#ffb3ba"/></g>'
           '<g class="fl">'
           f'<rect x="{cx - 62}" y="{cy - 46}" width="124" height="124" rx="36" fill="url(#lg)" '
           'fill-opacity=".7" filter="url(#gl)"/>'
           + logo(cx - 66, cy - 66, 132, "lg") + '</g>')
    return defs, art, css

# -------------------------------------------------------------- banner ---

def banner():
    W, H, x0 = 1280, 360, 64
    lead = wrap("I secure commercial aircraft systems and build small, free apps I want to exist.", 22, 400, 780)
    facts = ["Seattle, WA", "Product Security Engineer II", "M.S. at USC, Dec 2028"]
    b = [f'<rect width="{W}" height="{H}" rx="16" fill="{HERO}"/>',
         text(x0, 132, "Diego Rivada", 64, 700, ls=-1.2)]
    for i, line in enumerate(lead):
        b.append(text(x0, 186 + i * 32, line, 22, 400, opacity=.82))
    # plain fact line, separated by short rules instead of icons
    fx, fy = x0, 292
    for i, fact in enumerate(facts):
        if i:
            b.append(f'<path d="M{fx:.1f} {fy - 13}v16" stroke="#fff" stroke-opacity=".3"/>')
            fx += 18
        b.append(text(fx, fy, fact, 17, 500, opacity=.7))
        fx += tw(fact, 17, 500) + 18
    defs, art, css = animated_logo(W - 64 - 140, H // 2)
    b.insert(0, f'<defs>{defs}<clipPath id="bc"><rect width="{W}" height="{H}" rx="16"/>'
                '</clipPath></defs>')
    b.append(f'<g clip-path="url(#bc)">{art}</g>')
    b.append(f'<rect x="{x0}" y="62" width="40" height="4" rx="2" fill="{RED}"/>')
    svg("banner.svg", W, H,
        "Diego Rivada. I secure commercial aircraft systems and build small, free apps I "
        "want to exist. Seattle, WA. Product Security Engineer II. "
        "M.S. at USC, Dec 2028.", "".join(b), css)

# ------------------------------------------------------------- buttons ---

def button(name, label, icon_name, fill):
    size, wt, h = 17, 500, 48
    w = 20 + 18 + 10 + tw(label, size, wt) + 22
    body = (f'<rect width="{w:.1f}" height="{h}" rx="8" fill="{fill}"/>'
            + icon(icon_name, 20, 15, 18, "#fff") + text(48, 30, label, size, wt))
    svg(name, round(w), h, label, body)

# ---------------------------------------------------------------- cards ---

def card(slug, title, meta, desc, link, accent):
    W, H = 620, 244
    for mode, t in THEMES.items():
        b = [f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t["bg"]}" '
             f'stroke="{t["border"]}"/>',
             f'<circle cx="44" cy="58" r="7" fill="{t["accent"][accent]}"/>',
             text(64, 68, title, 28, 600, t["text"], -.3)]
        for i, line in enumerate(wrap(desc, 19, 400, W - 80)[:3]):
            b.append(text(36, 112 + i * 28, line, 19, 400, t["muted"]))
        b.append(text(36, H - 30, meta, 16, 400, t["muted"]))
        if link:
            b.append(text(W - 36, H - 30, link, 16, 500, t["link"], anchor="end"))
        svg(f"card-{slug}-{mode}.svg", W, H, f"{title}: {desc}", "".join(b))

# -------------------------------------------------------------- toolbox ---

TOOLBOX = [
    ("Security", ["Vulnerability Assessment & Management", "Penetration Testing",
                  "Threat Analysis", "Log Analysis", "Digital Forensics",
                  "Reverse Engineering", "PKI / SSL/TLS"]),
    ("Tools", ["Nessus", "Nmap", "Wireshark", "Kali Linux", "Docker"]),
    ("Languages", ["Python", "Rust", "JavaScript", "C", "C++"]),
    ("Building with", ["Tauri", "Cloudflare Workers", "GitHub Actions", "Ollama"]),
    ("Homelab", ["Proxmox", "TrueNAS", "Home Assistant", "UniFi", "Tailscale"]),
    ("Standards", ["DO-326B", "DO-356B", "DO-178", "FAA / EASA continued airworthiness"]),
]


def toolbox():
    W, pad, chip_h, gap = 1280, 36, 36, 8
    cx0, cx1 = 240, W - pad
    for mode, t in THEMES.items():
        rows, y = [], pad
        for label, chips in TOOLBOX:
            x, ry, parts = cx0, y, []
            for chip in chips:
                w = tw(chip, 18, 400) + 28
                if x + w > cx1:
                    x, ry = cx0, ry + chip_h + gap
                parts.append(f'<rect x="{x:.1f}" y="{ry}" width="{w:.1f}" height="{chip_h}" '
                             f'rx="18" fill="{t["chip"]}" stroke="{t["border"]}"/>')
                parts.append(text(x + 14, ry + 24.5, chip, 18, 400, t["text"]))
                x += w + gap
            parts.insert(0, text(pad, y + 24.5, label, 18, 600, t["muted"]))
            rows.append("".join(parts))
            y = ry + chip_h + 20
            rows.append(f'<path d="M{pad} {y - 10}H{W - pad}" stroke="{t["border"]}" '
                        'stroke-opacity=".6"/>')
        rows.pop()
        H = y - 20 + pad
        b = [f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t["bg"]}" '
             f'stroke="{t["border"]}"/>', *rows]
        alt = ". ".join(f"{label}: {', '.join(chips)}" for label, chips in TOOLBOX)
        svg(f"toolbox-{mode}.svg", W, H, alt, "".join(b))


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    banner()
    button("btn-website.svg", "diegoarivada.dev", "globe", BLUE)
    button("btn-linkedin.svg", "LinkedIn", "linkedin", "#1d3557")
    button("btn-youtube.svg", "YouTube", "play", "#1d3557")
    card("eardeck", "EarDeck", "Rust · Tauri",
         "Lightweight AirPods app for Windows: battery, one-click connect and easy "
         "pairing.", "Microsoft Store", BLUE)
    card("updateall", "UpdateAll", "Python",
         "Keep the apps on your Windows PC up to date in one click.", "Microsoft Store", RED)
    card("local-video-studio", "Local Video Studio", "Python",
         "Topic in, narrated YouTube video draft out: script, voice, stock footage, "
         "captions, chapters and thumbnail, all local and free.", "GitHub", RED)
    card("ultrobot", "UltroBot", "Python · Private",
         "My self-hosted AI agent platform: Discord bot, web dashboard and video pipeline "
         "running on my homelab.", "", BLUE)
    toolbox()


if __name__ == "__main__":
    main()
