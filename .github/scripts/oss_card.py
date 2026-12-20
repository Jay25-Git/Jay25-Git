"""Render assets/oss-card.svg: Jay's open-source pull requests in the Nokto style.

Runs in GitHub Actions (see .github/workflows/oss-card.yml) with only the
Python standard library. Lists merged and open PRs in the orgs below.
"""
import base64
import html
import json
import os
import urllib.parse
import urllib.request

USER = "Jay25-Git"
ORGS = ["fossasia", "sugarlabs", "accordproject", "aboutcode-org"]
MAX_ROWS = 6
OUT = "assets/oss-card.svg"
FONTS = "assets/fonts"

BG, INK, MUTED, LIGHT, RED, CHIP = "#E1E1E1", "#4B4C57", "#A7A7AB", "#9C9CA3", "#A23B55", "#D3D3D6"


def search():
    q = f"author:{USER} is:pr " + " ".join(f"org:{o}" for o in ORGS)
    url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
        {"q": q, "sort": "created", "order": "desc", "per_page": 100})
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "oss-card"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        items = json.load(r)["items"]
    prs = []
    for it in items:
        merged = bool((it.get("pull_request") or {}).get("merged_at"))
        if it["state"] == "closed" and not merged:
            continue  # closed without merging: leave off the card
        repo = it["repository_url"].split("/repos/")[1]
        prs.append({"repo": repo, "num": it["number"], "title": it["title"], "merged": merged})
    return prs


def font(name):
    with open(os.path.join(FONTS, name), "rb") as f:
        return base64.b64encode(f.read()).decode()


def clip(text, n):
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def grid(w, h, step=65):
    return f'''
  <defs>
    <pattern id="g" width="{step}" height="{step}" patternUnits="userSpaceOnUse">
      <path d="M {step} 0 L 0 0 0 {step}" fill="none" stroke="#3a3a3a" stroke-width="1"/>
    </pattern>
    <linearGradient id="fade" x1="0" x2="1" y1="0" y2="0">
      <stop offset="0" stop-color="#fff" stop-opacity="0.06"/>
      <stop offset="0.55" stop-color="#fff" stop-opacity="0.22"/>
      <stop offset="1" stop-color="#fff" stop-opacity="0.75"/>
    </linearGradient>
    <mask id="m"><rect width="{w}" height="{h}" fill="url(#fade)"/></mask>
    <clipPath id="c"><rect width="{w}" height="{h}" rx="18"/></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{w}" height="{h}" fill="{BG}"/>
    <rect width="{w}" height="{h}" fill="url(#g)" mask="url(#m)"/>
'''


def render(prs):
    merged = sum(p["merged"] for p in prs)
    review = len(prs) - merged
    projects = len({p["repo"] for p in prs})
    rows = sorted(prs, key=lambda p: not p["merged"])[:MAX_ROWS]  # merged first, newest first
    W, top, RH = 1200, 330, 76
    H = top + max(len(rows), 1) * RH + 20

    stats = ""
    for i, (num, label) in enumerate([(merged, "MERGED"), (review, "IN REVIEW"), (projects, "PROJECTS")]):
        x = 50 + i * 230
        stats += (f'    <text class="n" x="{x}" y="245">{num}</text>\n'
                  f'    <text class="l" x="{x + 2}" y="275">{label}</text>\n')

    body = ""
    for i, p in enumerate(rows):
        y = top + i * RH
        if p["merged"]:
            pill = f'<rect x="50" y="{y + 2}" width="108" height="32" rx="16" fill="{RED}"/><text class="pw" x="104" y="{y + 23}" text-anchor="middle">MERGED</text>'
        else:
            pill = f'<rect x="50" y="{y + 2}" width="108" height="32" rx="16" fill="{CHIP}"/><text class="pi" x="104" y="{y + 23}" text-anchor="middle">IN REVIEW</text>'
        body += f'''    <line x1="50" x2="{W - 50}" y1="{y - 22}" y2="{y - 22}" stroke="#C9C9CC"/>
    {pill}
    <text class="r" x="182" y="{y + 8}">{html.escape(p["repo"])}</text>
    <text class="t" x="182" y="{y + 34}">{html.escape(clip(p["title"], 82))}</text>
    <text class="r" x="{W - 50}" y="{y + 8}" text-anchor="end">#{p["num"]}</text>
'''
    if not rows:
        body = f'    <text class="t" x="50" y="{top + 22}">First PRs on the way.</text>\n'

    tw = 381  # width of "OPEN SOURCE" in Anton at 78px
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <style>
    @font-face {{ font-family: 'Anton'; src: url(data:font/woff2;base64,{font("anton.woff2")}) format('woff2'); }}
    @font-face {{ font-family: 'Inter6'; src: url(data:font/woff2;base64,{font("inter-600.woff2")}) format('woff2'); }}
    @font-face {{ font-family: 'Inter7'; src: url(data:font/woff2;base64,{font("inter-700.woff2")}) format('woff2'); }}
    .h {{ font-family: 'Anton', Impact, sans-serif; font-size: 78px; fill: {INK}; }}
    .n {{ font-family: 'Anton', Impact, sans-serif; font-size: 64px; fill: {INK}; }}
    .l {{ font-family: 'Inter6', sans-serif; font-size: 15px; letter-spacing: 3.5px; fill: {LIGHT}; }}
    .d {{ font-family: 'Inter7', sans-serif; font-size: 25px; fill: {MUTED}; letter-spacing: -0.4px; }}
    .r {{ font-family: 'Inter6', sans-serif; font-size: 16px; fill: {LIGHT}; }}
    .t {{ font-family: 'Inter7', sans-serif; font-size: 19px; fill: {INK}; letter-spacing: -0.2px; }}
    .pw {{ font-family: 'Inter6', sans-serif; font-size: 13px; letter-spacing: 1.5px; fill: #fff; }}
    .pi {{ font-family: 'Inter6', sans-serif; font-size: 13px; letter-spacing: 1.5px; fill: {INK}; }}
    .pulse {{ transform-box: fill-box; transform-origin: center; animation: pulse 2.4s ease-out infinite; opacity: 0; }}
    @keyframes pulse {{ 0% {{ transform: scale(0.5); opacity: .45; }} 100% {{ transform: scale(1.6); opacity: 0; }} }}
  </style>{grid(W, H)}
    <text class="h" x="48" y="100">OPEN SOURCE</text>
    <circle cx="{48 + tw + 16}" cy="92" r="16" fill="{RED}" opacity="0.15"/>
    <circle class="pulse" cx="{48 + tw + 16}" cy="92" r="16" fill="{RED}"/>
    <circle cx="{48 + tw + 16}" cy="92" r="8" fill="{RED}"/>
    <text class="l" x="{W - 50}" y="60" text-anchor="end">UPDATED DAILY</text>
    <text class="d" x="50" y="150">Pull requests to FOSSASIA, Sugar Labs, Accord Project &amp; AboutCode.</text>
{stats}{body}  </g>
</svg>'''


if __name__ == "__main__":
    svg = render(search())
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote {OUT}")
