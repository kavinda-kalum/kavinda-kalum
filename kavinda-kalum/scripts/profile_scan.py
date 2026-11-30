#!/usr/bin/env python3
"""Generate profile-scan.svg: a terminal-style GitHub profile card.

Left panel  : your avatar rendered as ASCII art (from avatar.png in the repo
              root if present, otherwise your GitHub avatar).
Right panel : live stats pulled from the GitHub API.
Animation   : SMIL (works inside <img> on GitHub).

Usage:
    GITHUB_TOKEN=xxx python scripts/profile_scan.py           # live data
    python scripts/profile_scan.py --offline                   # sample data
"""
import io
import json
import os
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from xml.sax.saxutils import escape

# ── Edit these ──────────────────────────────────────────────────────────────
USERNAME = os.environ.get("GH_USER", "kavinda-kalum")
NAME = "Kavinda Kalum"
ROLE = "Full Stack Dev | UI/UX Designer"
STATUS = "Open to Internships"
CONTACT = "linkedin.com/in/KavindaKalum"
OUTPUT = "profile-scan.svg"
# ────────────────────────────────────────────────────────────────────────────

TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def api(url, body=None):
    headers = {"User-Agent": "profile-scan", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def fetch_stats():
    user = api(f"https://api.github.com/users/{USERNAME}")
    repos, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&page={page}&type=owner")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r.get("fork")]
    stars = sum(r["stargazers_count"] for r in own)
    langs = Counter(r["language"] for r in own if r.get("language"))
    top_langs = ", ".join(l for l, _ in langs.most_common(3)) or "—"

    contributions, active_days = "—", "—"
    if TOKEN:  # GraphQL needs a token (GITHUB_TOKEN in Actions is enough)
        q = """query($login:String!){user(login:$login){contributionsCollection{
               contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}"""
        res = api("https://api.github.com/graphql", {"query": q, "variables": {"login": USERNAME}})
        cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        contributions = f"{cal['totalContributions']:,}"
        active_days = str(sum(1 for w in cal["weeks"] for d in w["contributionDays"] if d["contributionCount"] > 0))

    return {
        "Languages": top_langs,
        "Repositories": str(user.get("public_repos", len(own))),
        "Contributions": contributions,
        "Stars": str(stars),
        "Followers": str(user.get("followers", 0)),
        "Active Days": active_days,
    }


def sample_stats():
    return {"Languages": "JavaScript, Java, PHP", "Repositories": "24", "Contributions": "612",
            "Stars": "18", "Followers": "15", "Active Days": "143"}


# ── ASCII avatar ────────────────────────────────────────────────────────────
COLS, ROWS = 86, 46
RAMP = " .:+*#@"


def load_avatar():
    from PIL import Image
    local = os.path.join(ROOT, "avatar.png")
    if os.path.exists(local):
        return Image.open(local)
    try:
        with urllib.request.urlopen(f"https://github.com/{USERNAME}.png?size=240", timeout=30) as r:
            return Image.open(io.BytesIO(r.read()))
    except Exception:
        return placeholder_avatar()


def placeholder_avatar():
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("L", (240, 240), 20)
    d = ImageDraw.Draw(img)
    d.ellipse((70, 30, 170, 140), fill=200)          # head
    d.ellipse((30, 150, 210, 330), fill=150)         # shoulders
    try:
        f = ImageFont.load_default(size=40)
        d.text((120, 210), "KK", fill=30, font=f, anchor="mm")
    except Exception:
        pass
    return img


def ascii_rows():
    from PIL import Image, ImageOps
    img = load_avatar().convert("L")
    side = min(img.size)
    img = ImageOps.fit(img, (side, int(side * 1.07)))
    img = ImageOps.autocontrast(img, cutoff=2)
    img = img.resize((COLS, ROWS), Image.LANCZOS)
    px = img.load()
    rows = []
    for y in range(ROWS):
        line = ""
        for x in range(COLS):
            v = px[x, y] / 255
            line += RAMP[min(len(RAMP) - 1, int(v * len(RAMP)))]
        rows.append(line)
    return rows


# ── Portrait (pre-rendered ASCII image) ─────────────────────────────────────
PORTRAIT = os.path.join(ROOT, "portrait.png")


def portrait_data_uri():
    import base64
    with open(PORTRAIT, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


# ── SVG ─────────────────────────────────────────────────────────────────────
W, H = 980, 560
C_BG, C_PANEL, C_LINE = "#020e09", "#020e09", "#2ee6a6"
C_TEXT, C_DIM, C_ACCENT = "#9ff5d6", "#4f8f7a", "#2ee6a6"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"


def build_svg(stats):
    info = [("Subject", NAME), ("Handle", f"@{USERNAME}"), ("Role", ROLE), ("Status", STATUS)]
    info += list(stats.items()) + [("Contact", CONTACT)]
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    o = []
    a = o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
      f'font-family="{FONT}">')
    a("""<defs>
  <linearGradient id="scan" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#2ee6a6" stop-opacity="0"/>
    <stop offset="1" stop-color="#2ee6a6" stop-opacity=".35"/>
  </linearGradient>
  <clipPath id="pclip"><rect x="20" y="62" width="460" height="480" rx="10"/></clipPath>
  <clipPath id="reveal"><rect x="20" y="62" width="460" height="0">
    <animate attributeName="height" from="0" to="480" begin=".3s" dur="2.2s" fill="freeze" calcMode="discrete" values="0;40;80;120;160;200;240;280;320;360;400;440;480" keyTimes="0;.083;.166;.25;.333;.416;.5;.583;.666;.75;.833;.916;1"/></rect></clipPath>
  <filter id="glow"><feGaussianBlur stdDeviation="1.4" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>""")
    # window
    a(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="{C_BG}" stroke="{C_LINE}" stroke-width="2"/>')
    a(f'<line x1="1" y1="44" x2="{W-1}" y2="44" stroke="{C_LINE}" stroke-opacity=".5"/>')
    for i, col in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        a(f'<circle cx="{24 + i*20}" cy="23" r="6" fill="{col}"/>')
    title = f"{USERNAME}@github:~$ ./profile-scan --live"
    a(f'<text x="{W/2}" y="28" text-anchor="middle" font-size="13" font-weight="700" fill="{C_TEXT}">{escape(title)}'
      f'<tspan fill="{C_ACCENT}">▌<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></tspan></text>')

    # panels
    a(f'<rect x="20" y="62" width="460" height="480" rx="10" fill="{C_PANEL}" stroke="{C_LINE}" stroke-opacity=".7"/>')
    a(f'<rect x="496" y="62" width="464" height="480" rx="10" fill="{C_PANEL}" stroke="{C_LINE}" stroke-opacity=".7"/>')
    a(f'<text x="512" y="84" font-size="11" font-weight="700" fill="{C_DIM}" letter-spacing="1">SYSTEM.INFO</text>')
    a(f'<circle cx="906" cy="80" r="4" fill="{C_ACCENT}"><animate attributeName="opacity" values="1;.2;1" dur="1.4s" repeatCount="indefinite"/></circle>')
    a(f'<text x="916" y="84" font-size="11" font-weight="700" fill="{C_ACCENT}">LIVE</text>')

    # avatar: embedded portrait if present, else ASCII from photo
    if os.path.exists(PORTRAIT):
        a(f'<g clip-path="url(#reveal)"><image href="{portrait_data_uri()}" x="10" y="94" width="480" height="446" '
          f'preserveAspectRatio="xMidYMax meet"/></g>')
    else:
        rows = ascii_rows()
        fs, lh = 8.6, 9.6
        top = 100 + lh
        a(f'<g font-size="{fs}" fill="{C_TEXT}" filter="url(#glow)" xml:space="preserve">')
        for i, r in enumerate(rows):
            y = top + i * lh
            a(f'<text x="250" y="{y:.1f}" text-anchor="middle" opacity="0">{escape(r)}'
              f'<animate attributeName="opacity" from="0" to="1" begin="{0.3 + i*0.05:.2f}s" dur=".2s" fill="freeze"/></text>')
        a("</g>")
    # VISUAL.MAP label on top of the art
    a(f'<text x="34" y="84" font-size="11" font-weight="700" fill="{C_DIM}" letter-spacing="1">VISUAL.MAP</text>')
    # scan line sweeping down the portrait
    a(f'<g clip-path="url(#pclip)"><rect x="20" y="0" width="460" height="46" fill="url(#scan)">'
      f'<animate attributeName="y" values="40;540" dur="3.2s" repeatCount="indefinite"/></rect></g>')

    # info rows
    y0, step = 118, 38
    for i, (k, v) in enumerate(info):
        y = y0 + i * step
        t = 1.0 + i * 0.18
        a(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{t:.2f}s" dur=".3s" fill="freeze"/>')
        a(f'<text x="514" y="{y}" font-size="14" fill="{C_DIM}">{escape(k)}</text>')
        a(f'<text x="660" y="{y}" font-size="14" font-weight="700" fill="{C_TEXT}">{escape(v)}</text>')
        if i < len(info) - 1:
            a(f'<line x1="514" y1="{y+14}" x2="944" y2="{y+14}" stroke="{C_LINE}" stroke-opacity=".15"/>')
        a("</g>")
    a(f'<text x="944" y="530" text-anchor="end" font-size="10" fill="{C_DIM}">last scan · {updated}</text>')
    a("</svg>")
    return "\n".join(o)


def main():
    offline = "--offline" in sys.argv
    stats = sample_stats()
    if not offline:
        try:
            stats = fetch_stats()
        except Exception as e:
            print(f"warning: GitHub API failed ({e}); using sample data", file=sys.stderr)
    path = os.path.join(ROOT, OUTPUT)
    with open(path, "w", encoding="utf-8") as f:
        f.write(build_svg(stats))
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
