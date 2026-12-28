"""
Draws the night housing estate used in README.md.

  assets/hero.svg      – the estate, name on the rooftop sign, portrait on the LED screen
  assets/year.svg      – a block of flats where every window is one day of the last year
  assets/street.svg    – a street of shopfronts, one per project
  assets/doorbells.svg – tech stack as the intercom panel
  assets/box-*.svg     – contact letterboxes

Runs twice a day in GitHub Actions (stdlib only, no pip install needed).
  python scripts/generate_profile.py          # live data (needs GITHUB_TOKEN)
  python scripts/generate_profile.py --demo   # made-up busy year, local preview only
  python scripts/generate_profile.py --days days.json
"""
import base64
import datetime as dt
import json
import os
import random
import sys
import urllib.request
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
LOGIN = os.environ.get("PROFILE_LOGIN") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "kfrimer"
SHOW_TOTAL_FROM = 100      # the yearly total is printed once it reaches this number

# ── content ──────────────────────────────────────────────────────────────
NAME = "Kristián Frimer"
TAGLINE = "IT student · founder of OutfititLab"
BUS = "hello, world"
# name, tech line, neon colour, shopfront colour, width, sign size
SHOPS = [("LYRRA", "iPhone · SwiftUI", "gold", "#4d2a2b", 335, 44),
         ("Notchly", "macOS · SwiftUI", "ice", "#24364a", 335, 44),
         ("TabAI", "Safari", "mint", "#26443c", 165, 28),
         ("AI Overlay", "macOS", "coral", "#46382a", 165, 25)]
STACK = [("Apple", ["Swift", "SwiftUI", "SwiftData", "AppKit", "Xcode"]),
         ("Mobile", ["React Native", "Expo", "iOS", "Android"]),
         ("Web", ["JavaScript", "Node.js", "HTML5", "CSS"]),
         ("Networks", ["Cisco", "Linux", "Routing", "Switching"]),
         ("And also", ["Python", "Java", "Git", "GitHub", "Figma"])]
BOXES = [("email", "Email"), ("linkedin", "LinkedIn"), ("instagram", "Instagram"), ("facebook", "Facebook")]

# ── palette: blue hour, sodium lamps, repainted concrete ─────────────────
SKY = [(0, "#0a1322"), (.45, "#16283d"), (.75, "#3b4a5e"), (.92, "#a5694a"), (1, "#d68a4f")]
GLASS = ["#131c2a", "#172233", "#1b2839"]
LAMP = ["#a8763a", "#dc9d48", "#ffc66d", "#ffe3ab"]
WARM = "#ffc66d"
TV = "#86b9d6"
WALLS = ["#6d5b40", "#6b443a", "#4a5d53", "#46566d"]
CREAM = "#f3e6cf"
NEON = {"coral": "#ff6a55", "mint": "#7fe3b4", "ice": "#a9dcff", "gold": "#ffd58a"}
ROAD = "#10161f"

with open(os.path.join(ASSETS, "src", "glyphs.json"), encoding="utf-8") as f:
    GLYPHS = json.load(f)


# ── helpers ──────────────────────────────────────────────────────────────
def width(s, size, font="text", track=0):
    return sum(GLYPHS[font][c][0] for c in s) * size / 1000 + track * (len(s) - 1)


def text(s, x, y, size, fill, font="text", anchor="start", track=0, extra=""):
    w = width(s, size, font, track)
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    k = size / 1000
    pos, out = 0, []
    for c in s:
        adv, d = GLYPHS[font][c]
        if d:
            out.append(f'<path transform="translate({pos:.0f})" d="{d}"/>')
        pos += adv + track / k
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.4f} {-k:.4f})" fill="{fill}" {extra}>{"".join(out)}</g>'


def neon(s, x, y, size, color, anchor="start", track=0, cls=""):
    c = NEON[color]
    return (f'<g class="{cls}">' + text(s, x, y, size, c, "neon", anchor, track, 'filter="url(#glow)" opacity=".75"')
            + text(s, x, y, size, c, "neon", anchor, track) + "</g>")


def rect(x, y, w, h, fill, rx=0, extra=""):
    r = f' rx="{rx}"' if rx else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}"{r} fill="{fill}" {extra}/>'


def svg(name, w, h, body, title, css="", defs="", round_corners=True):
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in SKY)
    clip = f'<clipPath id="card"><rect width="{w}" height="{h}" rx="{14 if round_corners else 0}"/></clipPath>'
    out = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
           f'<title>{escape(title)}</title><style>'
           # everything is visible without animation; motion only adds to it
           f'{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style><defs>'
           f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient>'
           f'<filter id="glow" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="90"/></filter>'
           f'<filter id="soft" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>'
           f'{clip}{defs}</defs><g clip-path="url(#card)">{body}</g></svg>')
    path = os.path.join(ASSETS, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"wrote {os.path.relpath(path, ROOT)}  ({len(out.encode())/1024:.0f} KB)")


def is_winter():
    return dt.date.today().month in (12, 1, 2)


def snow(w, h, n, rnd):
    """Falling snow, December to February only."""
    if not is_winter():
        return "", ""
    css = "@keyframes fall{from{transform:translate(0,-20px)}to{transform:translate(-40px,%dpx)}}.s{animation:fall linear infinite}" % (h + 20)
    flakes = []
    for _ in range(n):
        d = rnd.uniform(9, 20)
        # static position = a flake frozen mid-air when animations are off
        flakes.append(f'<circle class="s" cx="{rnd.uniform(0, w+40):.0f}" cy="{0}" r="{rnd.choice([1, 1.3, 1.8])}" '
                      f'style="animation-duration:{d:.1f}s;animation-delay:-{rnd.uniform(0, d):.1f}s"/>')
    return css, f'<g fill="#e9eef5" opacity=".75">{"".join(flakes)}</g>'


def lamp(x, ground, h):
    y = ground - h
    return (f'<path d="M{x} {ground}V{y+8}q0 -8 8 -8h16" fill="none" stroke="#26303f" stroke-width="3"/>'
            f'<ellipse cx="{x+24}" cy="{y+4}" rx="30" ry="24" fill="{WARM}" opacity=".35" filter="url(#soft)"/>'
            f'<path d="M{x+14} {y+3}h20l22 {h-3}h-64z" fill="{WARM}" opacity=".07"/>' + rect(x + 14, y - 2, 20, 5, "#ffe9bf", 2))


# ── data ─────────────────────────────────────────────────────────────────
def fetch_days():
    token = os.environ.get("GH_STATS_TOKEN") or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("No GITHUB_TOKEN – run with --demo for a local preview.")
    q = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
           weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-readme-generator"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        sys.exit(json.dumps(payload["errors"], indent=2))
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def demo_days():
    today = dt.date.today()
    start = today - dt.timedelta(days=364 + (today.weekday() + 1) % 7)
    rnd = random.Random(7)
    return [(start + dt.timedelta(days=i), 0 if rnd.random() > .5 else int(rnd.expovariate(1 / 6)) + 1)
            for i in range((today - start).days + 1)]


# ── hero ─────────────────────────────────────────────────────────────────
def led_portrait(x, y, w, h):
    """assets/src/portrait.jpg on the LED screen (embedded, GitHub blocks external images in SVGs)."""
    with open(os.path.join(ASSETS, "src", "portrait.jpg"), "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" href="data:image/jpeg;base64,{data}"/>'
            + rect(x, y, w, h, "url(#led)"))


def block(x, y, w, h, wall, rnd, cell=(24, 30), win=(12, 15), lit=.3):
    """Front of a block of flats with panel joints and random evening windows."""
    out = [rect(x, y, w, h, wall)]
    cols, rows = int(w // cell[0]), int(h // cell[1])
    ox = x + (w - cols * cell[0]) / 2
    joints = "".join(f"M{x} {y+(r+1)*cell[1]:.1f}h{w}" for r in range(rows)) + "".join(f"M{ox+c*cell[0]*2:.1f} {y}v{h}" for c in range(cols // 2 + 1))
    out.append(f'<path d="{joints}" stroke="#0a1322" stroke-opacity=".22"/>')
    for r in range(rows):
        for c in range(cols):
            on = rnd.random() < lit
            fill = rnd.choice(LAMP[1:] + [LAMP[1], TV]) if on else rnd.choice(GLASS)
            wx, wy = ox + c * cell[0] + (cell[0] - win[0]) / 2, y + r * cell[1] + (cell[1] - win[1]) / 2
            out.append(rect(wx, wy, *win, fill))
            if on and rnd.random() < .35:
                out.append(rect(wx, wy, win[0] / 2, win[1], "#0a1322", extra='opacity=".25"'))
    return "".join(out)


def build_hero():
    W, H, G = 1000, 500, 424
    rnd = random.Random(38)
    s = [rect(0, 0, W, G, "url(#sky)")]
    s += [f'<circle cx="{rnd.uniform(0, W):.0f}" cy="{rnd.uniform(0, 150):.0f}" r="{rnd.choice([.7, .9, 1.3])}" fill="#dfe8f3" opacity="{rnd.uniform(.3, .9):.2f}"/>' for _ in range(60)]
    # Šariš Castle on its hill
    s.append('<path d="M380 424C470 392 560 318 612 252q10 -12 24 -14h36q16 2 26 14C750 318 830 390 920 424z" fill="#121c29"/>'
             '<path d="M610 252v-22h6v5h6v-5h6v5h7v-34h5v-6h6v6h6v-6h6v6h5v28h9v-11h6v5h6v-5h6v11h9v-6h5v24z" fill="#0f1824"/>'
             f'<rect x="644" y="208" width="4" height="7" fill="{WARM}"/>')
    # distant estate in the haze
    x = 0
    while x < W:
        w, h = rnd.choice([52, 70, 88]), rnd.randint(36, 78)
        s.append(rect(x, G - h, w, h, rnd.choice(["#2a3645", "#2f3a48", "#313746"])))
        s += [rect(x + 6 + c * 9, G - h + 7 + r * 11, 4, 5, WARM, extra='opacity=".5"')
              for c in range(int((w - 8) // 9)) for r in range(int((h - 8) // 11)) if rnd.random() < .2]
        x += w + rnd.choice([0, 0, 14])
    # long block with the rooftop sign
    bx, by, bw = 44, 254, 548
    size = 78
    tw = width(NAME, size, "neon", 2)
    sx = bx + (bw - tw) / 2
    legs = "".join(f"M{lx:.0f} {by}V{by-112}" for lx in [sx + i * tw / 8 for i in range(9)])
    s.append(f'<path d="{legs}M{sx:.0f} {by-34}H{sx+tw:.0f}M{sx:.0f} {by-104}H{sx+tw:.0f}" stroke="#2c3949" stroke-width="2" fill="none"/>')
    s.append(block(bx, by, bw, G - by, "#46566d", rnd, (27.4, 34), (14, 17), .34))
    s.append(rect(bx - 4, by - 6, bw + 8, 8, "#2c3949"))
    s.append(neon(NAME, sx, by - 44, size, "coral", track=2, cls="sign"))
    s.append(neon(TAGLINE, bx + bw / 2, by - 13, 21, "mint", "middle", .6))
    # tower gable with the LED screen
    tx, ty, tww = 712, 38, 246
    s.append(rect(tx, ty, tww, G - ty, "#6b443a"))
    s.append(rect(tx + tww, ty + 6, 26, G - ty - 6, "#43302f"))
    s.append(f'<path d="{"".join(f"M{tx} {ty+34*i}h{tww}" for i in range(1, 12))}M{tx+82} {ty}V{G}M{tx+164} {ty}V{G}" stroke="#0a1322" stroke-opacity=".2"/>')
    s.append(rect(tx - 4, ty - 6, tww + 34, 8, "#39292a"))
    s.append(f'<path d="M{tx+200} {ty-6}v-24m-9 6h18m-14 6h10" stroke="#2c3949" stroke-width="2" fill="none"/>'
             f'<circle class="beacon" cx="{tx+200}" cy="{ty-31}" r="3" fill="{NEON["coral"]}"/>')
    lx, ly, lw, lh = tx + 14, ty + 20, 218, 308
    s.append(rect(lx - 10, ly - 8, lw + 20, lh + 16, WARM, extra='opacity=".28" filter="url(#soft)"'))
    s.append(rect(lx - 5, ly - 5, lw + 10, lh + 10, "#0a0f17", 3))
    s.append(led_portrait(lx, ly, lw, lh))
    # street
    s.append(rect(0, G, W, H - G, ROAD) + rect(0, G, W, 10, "#2a3442"))
    if is_winter():
        s.append(f'<path d="M0 {G+10}q120 -7 260 -3t300 -1t440 1v3z" fill="#c9d5e2" opacity=".55"/>')
        s.append(rect(bx - 4, by - 8, bw + 8, 3, "#dbe5ef", 1.5) + rect(tx - 4, ty - 8, tww + 34, 3, "#dbe5ef", 1.5))
    s += [rect(i * 90 + 20, H - 9, 44, 3, "#5b6675") for i in range(12)]
    s += [lamp(x, G + 6, 118) for x in (16, 604)]
    s.append(f'<path d="M0 372Q500 382 1000 372M0 377Q500 387 1000 377" stroke="#0a1019" stroke-width="1.2" fill="none"/>')
    # trolleybus
    dw = width(BUS, 11, "bold")
    bus = ['<path d="M150 -52L96 -73M156 -52L102 -78" stroke="#0a1019" stroke-width="2"/>',
           rect(0, -50, 218, 46, "#b23a34", 7), rect(0, -22, 218, 9, CREAM),
           "".join(rect(10 + i * 31, -43, 26, 18, "#ffe0a3", 2) for i in range(6)), rect(196, -44, 18, 26, "#cfe2ee", 3),
           "".join(f'<circle cx="{25+i*31}" cy="-30" r="4.5" fill="#6b4a2c"/><path d="M{17+i*31} -25q8 -9 16 0z" fill="#6b4a2c"/>' for i in (0, 2, 3)),
           rect(108, -62, dw + 14, 14, "#0c1118", 2), text(BUS, 115, -51.5, 11, "#ffb03a", "bold"),
           f'<path d="M218 -14l90 14h-90z" fill="{WARM}" opacity=".16"/>', rect(213, -14, 5, 5, "#fff3d0", 2),
           "".join(f'<circle cx="{c}" cy="-3" r="9" fill="#07090d"/><circle cx="{c}" cy="-3" r="4" fill="#6b7583"/>' for c in (42, 176))]
    s.append(f'<g transform="translate(330 478)"><g class="bus">{"".join(bus)}</g></g>')
    css, flakes = snow(W, H, 55, rnd)
    s.append(flakes)
    css += (".bus{animation:drive 26s linear infinite}@keyframes drive{0%{transform:translateX(0)}38%{transform:translateX(780px)}"
            "38.01%{transform:translateX(-700px)}72%,100%{transform:translateX(0)}}"
            ".sign{animation:strike 2.2s linear 1}@keyframes strike{0%,8%{opacity:.12}10%,14%{opacity:1}16%,30%{opacity:.2}32%,38%{opacity:1}40%,46%{opacity:.35}50%,100%{opacity:1}}"
            ".beacon{animation:beacon 2.4s ease-in-out infinite}@keyframes beacon{50%{opacity:.2}}")
    svg("hero.svg", W, H, "".join(s), f"{NAME} — {TAGLINE}", css,
        '<pattern id="led" width="3" height="3" patternUnits="userSpaceOnUse"><path d="M0 2.6H3M2.6 0V3" stroke="#0a1322" stroke-width=".7" opacity=".1"/></pattern>')


# ── the year as a block of flats ─────────────────────────────────────────
def build_year(days):
    W, H = 1000, 352
    cw, fh = 17, 27
    days = sorted(days)
    offset = (days[0][0].weekday() + 1) % 7         # Sunday on the top floor, like GitHub
    ncols = (offset + len(days) + 6) // 7
    x0, y0 = (W - ncols * cw) / 2, 62
    yg = y0 + 7 * fh + 8                             # top of the ground floor
    G = yg + 46
    rnd = random.Random(12)
    busy = sorted(c for _, c in days if c)
    q = [busy[int(len(busy) * f)] for f in (.25, .5, .75)] if busy else [1, 2, 3]
    s = [rect(0, 0, W, G, "url(#sky)")]
    s += [f'<circle cx="{rnd.uniform(0, W):.0f}" cy="{rnd.uniform(0, 56):.0f}" r="{rnd.choice([.7, 1, 1.2])}" fill="#dfe8f3" opacity=".6"/>' for _ in range(34)]
    # one entrance per month, each repainted in its own colour
    months, prev = [], None
    for col in range(ncols):
        d = days[min(len(days) - 1, max(0, col * 7 - offset + 3))][0]
        if (d.year, d.month) != prev:
            months.append([col, col, d])
            prev = (d.year, d.month)
        months[-1][1] = col + 1
    if months[0][1] - months[0][0] < 2 and len(months) > 12:
        months[1][0] = months[0][0]
        months.pop(0)
    if months[-1][1] - months[-1][0] < 2 and len(months) > 12:
        months[-2][1] = months[-1][1]
        months.pop()
    for i, (a, b, d) in enumerate(months):
        mx, mw = x0 + a * cw, (b - a) * cw
        s.append(rect(mx, y0 - 8, mw + .4, G - y0 + 8, WALLS[i % 4]))
        s.append(rect(mx, yg, mw + .4, G - yg, "#0a1322", extra='opacity=".3"'))
        dx = mx + mw / 2 - 10
        s.append(f'<ellipse cx="{dx+10:.1f}" cy="{G-10}" rx="26" ry="20" fill="{WARM}" opacity=".3" filter="url(#soft)"/>')
        s.append(rect(dx - 5, yg + 17, 30, 3, "#1d2735") + rect(dx, yg + 20, 20, G - yg - 20, "#f0c888") + rect(dx + 9.3, yg + 20, 1.4, G - yg - 20, "#4a3a28"))
        s.append(text(d.strftime("%b"), dx + 10, yg + 12, 11.5, CREAM, "bold", "middle"))
    end = x0 + ncols * cw
    s.append("<path d='" + "".join(f"M{x0:.1f} {y0+r*fh}H{end:.1f}" for r in range(8)) + "' stroke='#0a1322' stroke-opacity='.25'/>")
    s.append(rect(x0 - 5, y0 - 14, ncols * cw + 10, 8, "#2c3949"))
    for ax in (x0 + 120, x0 + 420, x0 + 700):
        s.append(rect(ax, y0 - 30, 44, 17, "#334155") + f'<path d="M{ax+60} {y0-14}v-28m-8 6h16m-13 6h10" stroke="#334155" stroke-width="2" fill="none"/>')
    lit_days = 0
    for i, (d, c) in enumerate(days):
        col, row = divmod(offset + i, 7)
        x, y = x0 + col * cw + 2.8, y0 + row * fh + 5
        if c:
            lit_days += 1
            lvl = sum(c > v for v in q)
            s.append(rect(x - 3, y - 3, 17.4, 23, LAMP[lvl], 4, 'opacity=".4" filter="url(#near)"'))
            s.append(rect(x, y, 11.4, 17, LAMP[max(1, lvl)]))
            s.append(rect(x + 5.2, y, 1, 17, "#7a5324"))
        else:
            s.append(rect(x, y, 11.4, 17, rnd.choice(GLASS)))
            if rnd.random() < .3:
                s.append(rect(x, y, rnd.choice([4, 11.4]), rnd.choice([17, 8]), "#2b3a4d", extra='opacity=".7"'))
    for i in range(len(days), ncols * 7 - offset):   # days that have not happened yet
        col, row = divmod(offset + i, 7)
        s.append(rect(x0 + col * cw + 2.8, y0 + row * fh + 5, 11.4, 17, GLASS[0]))
    if is_winter():
        s.append(rect(x0 - 5, y0 - 16, ncols * cw + 10, 3, "#dbe5ef", 1.5))
    s.append(rect(0, G, W, H - G, ROAD))
    total = sum(c for _, c in days)
    note = "Every window is one day of my last year. It lights up on days I contribute."
    if total >= SHOW_TOTAL_FROM:
        note = f"Every window is one day. {total:,} contributions kept {lit_days} of them lit."
    s.append(text(note, W / 2, G + 29, 15.5, CREAM, "text", "middle"))
    css, flakes = snow(W, G, 30, rnd)
    s.append(flakes)
    svg("year.svg", W, H, "".join(s), f"{total} contributions in the last year", css,
        '<filter id="near" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>')


# ── projects as shopfronts ───────────────────────────────────────────────
def coat(x, y, w, h, fill, collar):
    """A garment on a hanger; x is the hanger centre."""
    a = w / 2
    return (f'<path d="M{x} {y-9}v5" stroke="#6b5b48" stroke-width="1.6"/>'
            f'<path d="M{x-5} {y}L{x-a} {y+9}L{x-a-5} {y+h*.62}l7 2L{x-a+5} {y+24}V{y+h}H{x+a-5}V{y+24}l3 {h*.62-13}l7 -2L{x+a} {y+9}L{x+5} {y}z" fill="{fill}"/>'
            f'<path d="M{x-5} {y}l5 15l5 -15z" fill="{collar}"/><path d="M{x} {y+15}V{y+h}" stroke="#000" stroke-opacity=".18"/>')


def inside_lyrra(x, y, w, h):
    # brass rail, standing mirror, and the app on a phone
    s = [f'<path d="M{x+14} {y+26}H{x+138}M{x+20} {y+26}V{y+h}M{x+132} {y+26}V{y+h}" stroke="#8a6a35" stroke-width="3" fill="none"/>']
    for i, (c, k, gh) in enumerate([("#a87542", CREAM, 82), ("#8f3f4a", CREAM, 66), ("#2f3f55", "#d9a441", 72)]):
        s.append(coat(x + 43 + i * 34, y + 38, 28, gh, c, k))
    mx = x + 184
    s.append(f'<path d="M{mx-26} {y+h}l9 -16M{mx+26} {y+h}l-9 -16" stroke="#6b5b48" stroke-width="4"/>'
             f'<rect x="{mx-32}" y="{y+12}" width="64" height="{h-24}" rx="32" fill="#8a6a35"/><rect x="{mx-27}" y="{y+17}" width="54" height="{h-34}" rx="27" fill="#b8cdd6"/>'
             + coat(mx, y + 44, 34, 66, "#a87542", CREAM))
    px = x + w - 70
    s.append(rect(px, y + 10, 56, h - 18, "#141b26", 10) + rect(px + 4, y + 14, 48, h - 26, "#f7f0e4", 7))
    s.append(rect(px + 9, y + 23, 30, 3.5, "#2b241c", 1.5) + rect(px + 9, y + 30, 22, 3, "#b08d57", 1.5))
    s.append(rect(px + 7, y + 39, 42, 38, "#1c1815", 5))
    s += [rect(px + 10 + i * 13, y + 43, 10.5, 17, "#f7f0e4", 2) + rect(px + 12.5 + i * 13, y + 46, 5.5, 11, c, 1) for i, c in enumerate(["#a87542", "#6d7f8f", "#8f3f4a"])]
    s.append(rect(px + 10, y + 66, 18, 3, "#f7f0e4", 1.5) + rect(px + 34, y + 64, 12, 7, "#d8b67a", 3.5))
    s += [rect(px + 9 + i * 14, y + 84, 10, 13, c, 2) for i, c in enumerate(["#2f3f55", "#d9a441", "#4f7a62"])]
    return "".join(s)


def inside_notchly(x, y, w, h):
    # a laptop whose notch has opened into the island
    sx, sy, sw, sh = x + 26, y + 9, w - 52, h - 22
    s = [rect(sx, sy, sw, sh, "#0c1017", 8), rect(sx + 4, sy + 4, sw - 8, sh - 6, "url(#desk)", 5),
         rect(sx - 16, sy + sh, sw + 32, 8, "#aab3bd", 3), rect(sx + sw / 2 - 20, sy + sh, 40, 3, "#7d8894", 1.5)]
    iw, ih = 186, 66
    ix, iy = x + w / 2 - iw / 2, sy + 4
    s.append(f'<path d="M{ix-7} {iy}q7 0 7 7V{iy+ih-13}q0 13 13 13H{ix+iw-13}q13 0 13 -13V{iy+7}q0 -7 7 -7z" fill="#05070a"/>')
    s.append(rect(ix + 9, iy + 13, 82, 44, "#8a4a3c", 7) + rect(ix + 14, iy + 18, 26, 26, "#f0894f", 4) + f'<circle cx="{ix+27}" cy="{iy+31}" r="6" fill="#d14f86"/>')
    s.append(rect(ix + 46, iy + 21, 36, 4, "#fbeee4", 2) + rect(ix + 46, iy + 29, 24, 3, "#dcae9d", 1.5) + rect(ix + 14, iy + 49, 70, 2.5, "#b97b6a", 1.2) + rect(ix + 14, iy + 49, 30, 2.5, "#fbeee4", 1.2))
    s.append(rect(ix + 96, iy + 13, 81, 44, "#2b3541", 7) + text("28", ix + 103, iy + 42, 24, "#fff", "text"))
    s += [rect(ix + 136, iy + 20 + i * 12, 2.5, 8, c, 1) + rect(ix + 142, iy + 22 + i * 12, lw, 4, "#aeb9c6", 2) for i, (c, lw) in enumerate([("#6b93ff", 28), ("#f29a4a", 22), ("#7ad08c", 26)])]
    dx, dy = x + w / 2 - 44, iy + ih + 6
    s.append(rect(dx, dy, 88, 15, "#05070a", 7.5) + rect(dx + 2.5, dy + 2.5, 24, 10, "#3f7a5a", 5))
    s += [f'<circle cx="{dx+38+i*13}" cy="{dy+7.5}" r="2.6" fill="{"#7fe3b4" if i == 0 else "#7d8894"}" {"class='caret'" if i == 0 else ""}/>' for i in range(4)]
    return "".join(s)


def inside_tabai(x, y, w, h):
    # a page with a cited passage and the side panel that quotes it
    s = [rect(x + 8, y + 16, w - 16, h - 32, "#f7f0e4", 7), rect(x + 8, y + 16, w - 16, 14, "#d8cbb4", 6), rect(x + 34, y + 20, w - 68, 6, "#f7f0e4", 3)]
    s.append(rect(x + 14, y + 53, 48, 15, "#ffd66b", 2))
    s += [rect(x + 17, y + 38 + i * 9, lw, 3.5, "#8a8378", 1.7) for i, lw in enumerate([40, 34, 42, 38, 28, 40, 32])]
    px = x + w - 62
    s.append(rect(px, y + 34, 50, h - 54, "#26443c", 5) + rect(px + 18, y + 39, 27, 9, "#7fe3b4", 4))
    s += [rect(px + 6, y + 55 + i * 8, lw, 3.5, "#d9ebe0", 1.7) for i, lw in enumerate([36, 30, 34, 18])]
    s.append(f'<circle cx="{px+32}" cy="{y+80.5}" r="4.5" fill="#ffd66b"/>' + rect(px + 5, y + h - 30, 40, 6, "#3f6a5c", 3))
    return "".join(s)


def inside_overlay(x, y, w, h):
    # the floating panel in front of another app
    s = [rect(x + 8, y + 20, w - 34, 74, "#141b26", 5), rect(x + 12, y + 24, w - 42, 66, "#26415a", 3)]
    s += [rect(x + 19, y + 34 + i * 10, lw, 4, "#5d7d99", 2) for i, lw in enumerate([30, 40, 24, 36])]
    px, py = x + 44, y + 40
    s.append(rect(px + 2, py + 4, 78, 66, "#000", 7, 'opacity=".3"') + rect(px, py, 78, 66, "#f5f1e8", 7) + rect(px + 30, py + 8, 41, 11, "#b9523f", 5))
    s += [rect(px + 8, py + 26 + i * 8, lw, 4, "#8a8378", 2) for i, lw in enumerate([56, 44])]
    s.append(rect(px + 7, py + 46, 64, 12, "#e2dbcc", 5) + f'<rect class="caret" x="{px+13}" y="{py+48.5}" width="1.8" height="7" fill="#b9523f"/>')
    return "".join(s)


def build_street():
    W, H, G = 1000, 318, 282
    rnd = random.Random(5)
    s = [rect(0, 0, W, H, ROAD), rect(0, 0, W, G, "#46566d"), block(0, 0, W, 62, "#3d4b60", rnd, (40, 62), (20, 34), .3)]
    inside = [inside_lyrra, inside_notchly, inside_tabai, inside_overlay]
    x = 0
    for i, (name, tech, color, wall, sw, size) in enumerate(SHOPS):
        s.append(rect(x + 5, 66, sw - 10, G - 66, wall, 3))
        s.append(rect(x + 12, 72, sw - 24, 56, "#0d141e", 3))
        s.append(neon(name, x + sw / 2, 100 + size * .33, size, color, "middle", 3 if name.isupper() else 1, f"sign d{i}"))
        wx, wy, ww, wh = x + 15, 136, sw - 30, 124
        s.append(rect(wx, wy, ww, wh, "url(#shop)") + inside[i](wx, wy, ww, wh))
        s.append(f'<path d="M{wx+ww*.62:.0f} {wy}h{ww*.09:.0f}l-{ww*.14:.0f} {wh}h-{ww*.09:.0f}z" fill="#fff" opacity=".07"/>')
        s.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="none" stroke="#0d141e" stroke-width="4"/>')
        s.append(text(tech, x + sw / 2, 276, 13.5, CREAM, "text", "middle"))
        s.append(f'<ellipse cx="{x+sw/2:.0f}" cy="{G+8}" rx="{sw*.42:.0f}" ry="12" fill="{WARM}" opacity=".28" filter="url(#soft)"/>')
        x += sw
    s.append(rect(0, G, W, H - G, "#2a3442", extra='opacity=".55"') + rect(0, H - 14, W, 14, ROAD))
    css = (".sign{animation:strike 2s linear 1}.d1{animation-delay:.4s}.d2{animation-delay:.7s}.d3{animation-delay:1s}"
           "@keyframes strike{0%,8%{opacity:.12}10%,14%{opacity:1}16%,34%{opacity:.2}38%,100%{opacity:1}}"
           ".caret{animation:caret 1.1s steps(1) infinite}@keyframes caret{50%{opacity:0}}")
    svg("street.svg", W, H, "".join(s), "Shopfronts: " + ", ".join(n for n, *_ in SHOPS), css,
        '<linearGradient id="shop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe6b4"/><stop offset="1" stop-color="#e3ab62"/></linearGradient>'
        '<linearGradient id="desk" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1f4a52"/><stop offset="1" stop-color="#5a2f4f"/></linearGradient>')


# ── stack as the intercom panel ──────────────────────────────────────────
def build_doorbells():
    rows = max(len(t) for _, t in STACK)
    cols = len(STACK)
    W, rh, top = 1000, 40, 66
    H = top + rows * rh + 26
    cw = (W - 56) / cols
    s = [rect(0, 0, W, H, "#6b443a"),
         f'<path d="M0 {H*.36:.0f}H{W}M0 {H*.8:.0f}H{W}" stroke="#0a1322" stroke-opacity=".2"/>',
         rect(16, 14, W - 32, H - 28, "#0a1322", 10, 'opacity=".35"'), rect(14, 11, W - 28, H - 28, "url(#steel)", 10)]
    for cx, cy in ((28, 25), (W - 28, 25), (28, H - 31), (W - 28, H - 31)):
        s.append(f'<circle cx="{cx}" cy="{cy}" r="4" fill="#7d8894"/><path d="M{cx-2.5} {cy-2.5}l5 5" stroke="#454f5b" stroke-width="1.4"/>')
    for c, (group, items) in enumerate(STACK):
        x = 28 + c * cw + 12
        s.append(text(group, x, 48, 15.5, "#26303c", "bold"))
        for r in range(rows):
            y = top + r * rh
            name = items[r] if r < len(items) else ""
            lw = cw - 24 - 34
            s.append(rect(x, y, lw, 27, "#5a6571", 3) + rect(x + 1.5, y + 1.5, lw - 3, 24, "#fbf3df" if name else "#cfd3d3", 2))
            if name:
                s.append(text(name, x + 10, y + 18.6, 14.5, "#26241f"))
            bx = x + lw + 19
            s.append(f'<circle cx="{bx:.1f}" cy="{y+13.5}" r="11.5" fill="#5a6571"/><circle cx="{bx:.1f}" cy="{y+12.6}" r="9" fill="#e6eaed"/>'
                     + (f'<circle cx="{bx:.1f}" cy="{y+12.6}" r="2.6" fill="{NEON["coral"]}"/>' if name else ""))
    svg("doorbells.svg", W, H, "".join(s), "Tech stack: " + ", ".join(i for _, t in STACK for i in t),
        defs='<linearGradient id="steel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c3cad1"/><stop offset=".5" stop-color="#a2abb5"/><stop offset="1" stop-color="#b7bfc7"/></linearGradient>')


# ── contact letterboxes ──────────────────────────────────────────────────
def build_boxes():
    for i, (slug, label) in enumerate(BOXES):
        W, H = 250, 112
        s = [rect(0, 0, W, H, "#26303c"), rect(5, 5, W - 10, H - 10, "#4a5d53", 4), rect(5, 5, W - 10, 3, "#6a7f74", 2),
             rect(26, 22, W - 52, 13, "#131a22", 3), rect(26, 32, W - 52, 4, "#6a7f74", 2),
             rect(26, 56, 150, 34, "#fbf3df", 3), text(label, 38, 79, 19, "#26241f", "bold"),
             '<circle cx="212" cy="73" r="8" fill="#a2abb5"/><path d="M212 69v8" stroke="#26303c" stroke-width="2.4"/>']
        if slug == "email":                        # a letter waiting in the slot
            s.insert(3, '<path d="M150 8l58 6l-3 22h-57z" fill="#f3e6cf"/><path d="M150 8l27 15l31 -9" fill="none" stroke="#b9a37e" stroke-width="1.5"/>')
        svg(f"box-{slug}.svg", W, H, "".join(s), label, round_corners=False)


def main():
    if "--demo" in sys.argv:
        days = demo_days()
    elif "--days" in sys.argv:
        with open(sys.argv[sys.argv.index("--days") + 1], encoding="utf-8") as f:
            days = [(dt.date.fromisoformat(d), c) for d, c in json.load(f)]
    else:
        days = fetch_days()
    build_hero()
    build_year(days)
    build_street()
    build_doorbells()
    build_boxes()


if __name__ == "__main__":
    main()
