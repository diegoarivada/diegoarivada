"""Builds the SVG art used by the profile README.

Everything is self-hosted: the Rubik font (SIL OFL) is subset and embedded,
and the icons come from the dev-playbook Lucide-style sprite (ISC).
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
SOFT_BLUE, SOFT_RED = "#9cc7ff", "#ffb3ba"

# ---------------------------------------------------------------- font ---

def _font_b64():
    font = TTFont(FONT)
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
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
) % FONT_B64


def svg(name, w, h, title, body, css=""):
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
           f'<title>{esc(title)}</title><style>{BASE_CSS}{css}</style>{body}</svg>\n')
    (OUT / name).write_text(doc, encoding="utf-8")
    print(f"  {name:28} {len(doc) / 1024:6.1f} KB")


def text(x, y, s, size, weight=400, fill="#fff", ls=0.0, opacity=1.0, anchor="start"):
    op = f' fill-opacity="{opacity}"' if opacity < 1 else ""
    ls_attr = f' letter-spacing="{ls}"' if ls else ""
    an = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}"{op}{ls_attr}{an}>{esc(s)}</text>')


def grad(gid, c1, c2, x1="0", y1="0", x2="1", y2="1", units=""):
    u = f' gradientUnits="{units}"' if units else ""
    return (f'<linearGradient id="{gid}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"{u}>'
            f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>')


def blur(fid, sd):
    return (f'<filter id="{fid}" x="-60%" y="-60%" width="220%" height="220%">'
            f'<feGaussianBlur stdDeviation="{sd}"/></filter>')


DOTS = ('<pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse">'
        '<circle cx="2" cy="2" r="1.2" fill="#fff" fill-opacity=".07"/></pattern>')


def logo(x, y, size, gid):
    s = size / 64
    return (f'<g transform="translate({x} {y}) scale({s:.4f})">'
            f'<rect width="64" height="64" rx="18" fill="url(#{gid})"/>'
            '<g fill="none" stroke="#fff" stroke-width="5.5" stroke-linecap="round" '
            'stroke-linejoin="round"><circle cx="25.5" cy="40" r="10"/><path d="M36 14v36"/>'
            '<path d="M36 42c0-8 4.5-12 12-12"/></g></g>')

# -------------------------------------------------------------- banner ---

def banner():
    W, H = 1280, 420
    css = (".o1{animation:d1 14s ease-in-out infinite alternate}"
           ".o2{animation:d2 16s ease-in-out infinite alternate}"
           ".fl{animation:fl 6s ease-in-out infinite alternate}"
           ".sp{transform-box:view-box;transform-origin:1065px 205px;animation:sp 22s linear infinite}"
           ".sp2{transform-box:view-box;transform-origin:1065px 205px;animation:sp 34s linear infinite reverse}"
           "@keyframes d1{to{transform:translate(110px,60px)}}"
           "@keyframes d2{to{transform:translate(-120px,-50px)}}"
           "@keyframes fl{to{transform:translateY(-12px)}}"
           "@keyframes sp{to{transform:rotate(360deg)}}")
    x0 = 64
    hi, name = "Hi, I'm ", "Diego Rivada"
    t_size, t_w = 66, 700
    nx = x0 + tw(hi, t_size, t_w, -1.3)
    nw = tw(name, t_size, t_w, -1.3)
    eyebrow = "Product Security Engineer II  ·  The Boeing Company"
    ew = 46 + tw(eyebrow, 17, 500) + 20
    lead = wrap("I secure commercial aircraft systems and build small, free apps I want to exist.",
                23, 400, 700)
    stats = [("3+", "years in aircraft security"), ("2", "apps on the Microsoft Store"),
             ("M.S.", "USC, expected Dec 2028")]

    b = ['<defs>', grad("tg", SOFT_BLUE, SOFT_RED, f"{nx:.1f}", "0", f"{nx + nw:.1f}", "0",
                         "userSpaceOnUse"),
         grad("lg", BLUE, RED), blur("bl", 70), blur("gl", 30), DOTS,
         f'<clipPath id="c"><rect width="{W}" height="{H}" rx="28"/></clipPath></defs>',
         '<g clip-path="url(#c)">', f'<rect width="{W}" height="{H}" fill="{HERO}"/>',
         f'<g class="o1"><circle cx="190" cy="40" r="250" fill="{BLUE}" fill-opacity=".85" filter="url(#bl)"/></g>',
         f'<g class="o2"><circle cx="1150" cy="420" r="230" fill="{RED}" fill-opacity=".7" filter="url(#bl)"/></g>',
         f'<rect width="{W}" height="{H}" fill="url(#dots)"/>']
    # eyebrow pill
    b.append(f'<rect x="{x0}" y="54" width="{ew:.1f}" height="40" rx="20" fill="#fff" '
             'fill-opacity=".12" stroke="#fff" stroke-opacity=".22"/>')
    b.append(icon("shield", x0 + 16, 64, 20, "#fff"))
    b.append(text(x0 + 46, 80, eyebrow, 17, 500))
    # title
    b.append(f'<text x="{x0}" y="172" font-size="{t_size}" font-weight="{t_w}" letter-spacing="-1.3" '
             f'fill="#fff">{esc(hi)}<tspan fill="url(#tg)">{esc(name)}</tspan></text>')
    for i, line in enumerate(lead):
        b.append(text(x0, 222 + i * 34, line, 23, 400, opacity=.86))
    # stats
    sx = x0
    for i, (num, label) in enumerate(stats):
        if i:
            b.append(f'<path d="M{sx - 28:.1f} 318v52" stroke="#fff" stroke-opacity=".18"/>')
        b.append(text(sx, 344, num, 32, 700))
        b.append(text(sx, 372, label, 16, 400, opacity=.72))
        sx += max(tw(num, 32, 700), tw(label, 16)) + 56
    # logo with orbit rings
    cx, cy = 1065, 205
    b.append(f'<circle cx="{cx}" cy="{cy}" r="150" fill="none" stroke="#fff" stroke-opacity=".10"/>')
    b.append(f'<g class="sp"><circle cx="{cx}" cy="{cy}" r="150" fill="none" stroke="#fff" '
             'stroke-opacity=".28" stroke-width="2" stroke-dasharray="2 14" stroke-linecap="round"/>'
             f'<circle cx="{cx + 150}" cy="{cy}" r="7" fill="{SOFT_BLUE}"/></g>')
    b.append(f'<g class="sp2"><circle cx="{cx}" cy="{cy}" r="112" fill="none" stroke="#fff" '
             f'stroke-opacity=".14"/><circle cx="{cx - 112}" cy="{cy}" r="5" fill="{SOFT_RED}"/></g>')
    b.append('<g class="fl">')
    b.append(f'<rect x="{cx - 66}" y="{cy - 50}" width="132" height="132" rx="38" fill="url(#lg)" '
             'fill-opacity=".75" filter="url(#gl)"/>')
    b.append(logo(cx - 70, cy - 70, 140, "lg"))
    b.append('</g>')
    b.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="28" fill="none" '
             'stroke="#fff" stroke-opacity=".08"/></g>')
    svg("banner.svg", W, H, "Hi, I'm Diego Rivada. Product Security Engineer II at The Boeing Company.",
        "".join(b), css)

# ------------------------------------------------------------- buttons ---

def button(name, label, icon_name, solid):
    size, wt, h = 18, 600, 52
    w = 22 + 20 + 10 + tw(label, size, wt) + 24
    defs = f'<defs>{grad("bg", BLUE, RED, "0", "0", "1", "0")}</defs>' if solid else ""
    fill = 'fill="url(#bg)"' if solid else 'fill="#1d3557" stroke="#fff" stroke-opacity=".14"'
    body = (f'{defs}<rect x=".5" y=".5" width="{w - 1:.1f}" height="{h - 1}" rx="12" {fill}/>'
            + icon(icon_name, 22, 16, 20, "#fff") + text(52, 32.5, label, size, wt))
    svg(name, round(w), h, label, body)

# ------------------------------------------------------ section header ---

THEMES = {
    "light": dict(text="#1d3557", tint="rgba(10,102,194,.09)", icon=BLUE, g1=BLUE, g2=RED,
                  line="rgba(29,53,87,.14)"),
    "dark": dict(text="#e8eef7", tint="rgba(122,167,255,.14)", icon="#7aa7ff", g1=SOFT_BLUE,
                 g2=SOFT_RED, line="rgba(255,255,255,.12)"),
}


def header(slug, kicker, title, icon_name):
    W, H = 1280, 108
    for mode, t in THEMES.items():
        kw = tw(kicker.upper(), 17, 700, 2.2)
        tx = 88
        title_w = tw(title, 38, 700, -.5)
        line_x = tx + title_w + 28
        b = ['<defs>', grad("kg", t["g1"], t["g2"], f"{tx}", "0", f"{tx + kw:.1f}", "0",
                            "userSpaceOnUse"),
             f'<linearGradient id="hl" x1="{line_x:.1f}" y1="0" x2="{W}" y2="0" '
             f'gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{t["line"]}"/>'
             f'<stop offset="1" stop-color="{t["line"]}" stop-opacity="0"/></linearGradient></defs>',
             f'<rect x="0" y="26" width="64" height="64" rx="16" fill="{t["tint"]}"/>',
             icon(icon_name, 16, 42, 32, t["icon"]),
             text(tx, 50, kicker.upper(), 17, 700, "url(#kg)", 2.2),
             text(tx, 90, title, 38, 700, t["text"], -.5),
             f'<rect x="{line_x:.1f}" y="76" width="{W - line_x:.1f}" height="2" fill="url(#hl)"/>']
        svg(f"h-{slug}-{mode}.svg", W, H, title, "".join(b))

# ---------------------------------------------------------------- cards ---

def _tags(tags, x, y):
    out = []
    for tag in tags:
        w = tw(tag, 15, 600) + 28
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="32" rx="16" fill="#fff" '
                   'fill-opacity=".10" stroke="#fff" stroke-opacity=".12"/>')
        out.append(text(x + 14, y + 21.5, tag, 15, 600, opacity=.92))
        x += w + 8
    return out


def card(name, title, tags, desc, cta, icon_name, accent, wide=False):
    W, H = (1280, 260) if wide else (620, 320)
    soft = SOFT_BLUE if accent == BLUE else SOFT_RED
    ox, oy = (W - 60, -30)
    b = ['<defs>', grad("cbg", "#123766", "#0b2244"), blur("bl", 55), DOTS,
         f'<clipPath id="c"><rect width="{W}" height="{H}" rx="24"/></clipPath></defs>',
         '<g clip-path="url(#c)">', f'<rect width="{W}" height="{H}" fill="url(#cbg)"/>',
         f'<circle cx="{ox}" cy="{oy}" r="170" fill="{accent}" fill-opacity=".55" filter="url(#bl)"/>',
         f'<rect width="{W}" height="{H}" fill="url(#dots)"/>']
    if wide:
        b.append(icon(icon_name, W - 300, 20, 230, "#fff", 1.2).replace(
            'stroke="#fff"', 'stroke="#fff" stroke-opacity=".07"'))
    b.append('<rect x="36" y="36" width="60" height="60" rx="16" fill="#fff" fill-opacity=".10" '
             'stroke="#fff" stroke-opacity=".14"/>')
    b.append(icon(icon_name, 51, 51, 30, soft))
    b.extend(_tags(tags, 114, 50))
    b.append(text(36, 146, title, 32, 700, ls=-.4))
    max_w = W - 72 - (300 if wide else 0)
    for i, line in enumerate(wrap(desc, 19, 400, max_w)[:3]):
        b.append(text(36, 186 + i * 28, line, 19, 400, opacity=.8))
    if cta:
        cy = H - 30
        if cta.startswith("Private"):
            b.append(icon("lock", 36, cy - 15, 18, soft))
            b.append(text(62, cy, cta, 17, 600, soft))
        else:
            b.append(text(36, cy, cta, 17, 600, soft))
            b.append(icon("arrow", 36 + tw(cta, 17, 600) + 8, cy - 15, 18, soft))
    b.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="24" fill="none" '
             'stroke="#fff" stroke-opacity=".10"/></g>')
    svg(name, W, H, f"{title}: {desc}", "".join(b))

# -------------------------------------------------------------- toolbox ---

TOOLBOX = [
    ("Security", "shield", ["Vulnerability Assessment & Management", "Penetration Testing",
                            "Threat Analysis", "Log Analysis", "Digital Forensics",
                            "Reverse Engineering", "PKI / SSL/TLS"]),
    ("Tools", "terminal", ["Nessus", "Nmap", "Wireshark", "Kali Linux", "Docker"]),
    ("Languages", "code", ["Python", "Rust", "JavaScript", "C", "C++"]),
    ("Building with", "zap", ["Tauri", "Cloudflare Workers", "GitHub Actions", "Ollama"]),
    ("Homelab", "server", ["Proxmox", "TrueNAS", "Home Assistant", "UniFi", "Tailscale"]),
    ("Standards", "plane", ["DO-326B", "DO-356B", "DO-178", "FAA / EASA continued airworthiness"]),
]


def toolbox():
    W, pad, chip_h, gap = 1280, 40, 40, 10
    cx0, cx1 = 290, W - pad
    rows, y = [], pad
    for label, ic, chips in TOOLBOX:
        x, ry, parts = cx0, y, []
        for chip in chips:
            w = tw(chip, 19, 500) + 32
            if x + w > cx1:
                x, ry = cx0, ry + chip_h + gap
            parts.append(f'<rect x="{x:.1f}" y="{ry}" width="{w:.1f}" height="{chip_h}" rx="10" '
                         'fill="#fff" fill-opacity=".07" stroke="#fff" stroke-opacity=".13"/>')
            parts.append(text(x + 16, ry + 26.5, chip, 19, 500, opacity=.92))
            x += w + gap
        lw = tw(label.upper(), 16, 700, 2)
        parts.insert(0, icon(ic, pad, y + 9, 22, SOFT_BLUE))
        parts.insert(1, grad(f"k{len(rows)}", SOFT_BLUE, SOFT_RED, f"{pad + 34}", "0",
                             f"{pad + 34 + lw:.1f}", "0", "userSpaceOnUse"))
        parts.insert(2, text(pad + 34, y + 26, label.upper(), 16, 700, f"url(#k{len(rows)})", 2))
        rows.append("".join(parts))
        y = ry + chip_h + 22
        rows.append(f'<path d="M{pad} {y - 11}H{W - pad}" stroke="#fff" stroke-opacity=".07"/>')
    rows.pop()
    H = y - 22 + pad
    b = ['<defs>', grad("cbg", "#123766", "#0b2244"), blur("bl", 60), DOTS,
         f'<clipPath id="c"><rect width="{W}" height="{H}" rx="24"/></clipPath></defs>',
         '<g clip-path="url(#c)">', f'<rect width="{W}" height="{H}" fill="url(#cbg)"/>',
         f'<circle cx="{W - 80}" cy="{H + 20}" r="200" fill="{RED}" fill-opacity=".35" filter="url(#bl)"/>',
         f'<circle cx="60" cy="-40" r="180" fill="{BLUE}" fill-opacity=".45" filter="url(#bl)"/>',
         f'<rect width="{W}" height="{H}" fill="url(#dots)"/>', *rows,
         f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="24" fill="none" '
         'stroke="#fff" stroke-opacity=".10"/></g>']
    alt = ". ".join(f"{label}: {', '.join(chips)}" for label, _, chips in TOOLBOX)
    svg("toolbox.svg", W, H, alt, "".join(b))

# ---------------------------------------------------------- bullet icons ---

def bullet_icon(name):
    b = ('<rect width="28" height="28" rx="8" fill="#2f81f7" fill-opacity=".16"/>'
         + icon(name, 6, 6, 16, "#2f81f7"))
    (OUT / f"i-{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28" '
        f'aria-hidden="true">{b}</svg>\n', encoding="utf-8")


def main():
    OUT.mkdir(exist_ok=True)
    banner()
    button("btn-website.svg", "diegoarivada.dev", "globe", True)
    button("btn-linkedin.svg", "LinkedIn", "linkedin", False)
    button("btn-youtube.svg", "YouTube", "play", False)
    header("about", "About", "What I do", "plane")
    header("shipped", "Shipped", "Things I've built", "zap")
    header("toolbox", "Toolbox", "What I work with", "cpu")
    card("card-eardeck.svg", "EarDeck", ["Rust + Tauri", "Microsoft Store"],
         "Free, lightweight AirPods app for Windows: battery, one-click connect and easy pairing.",
         "Get it on the Microsoft Store", "headphones", BLUE)
    card("card-updateall.svg", "UpdateAll", ["Python", "Microsoft Store"],
         "Keep the apps on your Windows PC up to date in one click.",
         "Get it on the Microsoft Store", "refresh", RED)
    card("card-local-video-studio.svg", "Local Video Studio", ["Python", "Runs locally"],
         "Topic in, narrated YouTube video draft out: script, voice, stock footage, captions, "
         "chapters and thumbnail, all local and free.", "View on GitHub", "film", RED)
    card("card-ultrobot.svg", "UltroBot", ["Self-hosted", "Homelab"],
         "My self-hosted AI agent platform: Discord bot, web dashboard and video pipeline "
         "running on my homelab.", "Private project", "cpu", BLUE)
    card("card-site.svg", "diegoarivada.dev", ["HTML / CSS / JS", "Strict CSP", "Live status"],
         "My portfolio site. Plain HTML/CSS/JS with a strict CSP and a live homelab status feed.",
         "Visit diegoarivada.dev", "globe", BLUE, wide=True)
    toolbox()
    for name in ("shield", "branch", "grad", "cpu"):
        bullet_icon(name)


if __name__ == "__main__":
    main()
