"""Render assets/cards/activity.svg: streaks, a 6-month heatmap and the koi, in the Nokto style.

Runs in GitHub Actions after the koi is redrawn (see .github/workflows/activity-card.yml),
using only the Python standard library.
"""
import base64
import datetime as dt
import json
import os
import urllib.request

USER = "Jay25-Git"
OUT = "assets/cards/activity.svg"
KOI = "koi/koi.gif"
FONTS = "assets/fonts"
WEEKS = 26

BG, INK, MUTED, LIGHT, RED = "#E1E1E1", "#4B4C57", "#A7A7AB", "#9C9CA3", "#A23B55"
LEVELS = ["#D3D3D6", "#E6BFCA", "#CC8296", "#A23B55", "#6E2238"]

Q = """query($login:String!,$from:DateTime,$to:DateTime){user(login:$login){createdAt
contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def gql(variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": Q, "variables": variables}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "Content-Type": "application/json", "User-Agent": "activity-card"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def days_of(user):
    return {d["date"]: d["contributionCount"]
            for w in user["contributionsCollection"]["contributionCalendar"]["weeks"]
            for d in w["contributionDays"]}


def fetch():
    first = gql({"login": USER})
    days = days_of(first)
    joined = dt.datetime.fromisoformat(first["createdAt"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    start = joined
    while start < now - dt.timedelta(days=365):  # older years, one year at a time
        end = min(start + dt.timedelta(days=365), now)
        days.update(days_of(gql({"login": USER, "from": start.isoformat(), "to": end.isoformat()})))
        start = end
    return joined, dict(sorted(days.items()))


def streaks(days):
    dates = [dt.date.fromisoformat(d) for d in days]
    counts = list(days.values())
    longest, best, run_start = 0, (None, None), None
    for i, c in enumerate(counts):
        if c:
            run_start = run_start if run_start is not None else i
            if i - run_start + 1 > longest:
                longest, best = i - run_start + 1, (dates[run_start], dates[i])
        else:
            run_start = None
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:  # today not counted yet
        i -= 1
    end, cur = i, 0
    while i >= 0 and counts[i]:
        cur, i = cur + 1, i - 1
    cur_range = (dates[i + 1], dates[end]) if cur else (None, None)
    return cur, cur_range, longest, best


def fmt(r):
    a, b = r
    if not a:
        return "Start one today"
    return a.strftime("%b %-d") if a == b else f"{a.strftime('%b %-d')} – {b.strftime('%b %-d')}"


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def level(c, peak):
    if c == 0:
        return LEVELS[0]
    return LEVELS[min(4, 1 + int(3 * c / max(peak, 1)))]


def render(joined, days):
    total = sum(days.values())
    cur, cur_r, longest, long_r = streaks(days)
    W, H = 1200, 540

    stats = ""
    cols = [(f"{total:,}", "CONTRIBUTIONS", f"Since {joined.strftime('%b %Y')}", INK),
            (str(cur), "CURRENT STREAK", fmt(cur_r), RED),
            (str(longest), "LONGEST STREAK", fmt(long_r), INK)]
    for i, (num, label, sub, color) in enumerate(cols):
        x = 50 + i * 225
        stats += (f'    <text class="n" x="{x}" y="232" fill="{color}">{num}</text>\n'
                  f'    <text class="l" x="{x + 2}" y="262">{label}</text>\n'
                  f'    <text class="s" x="{x + 2}" y="288">{sub}</text>\n')

    # heatmap: last WEEKS full weeks, Sunday-first columns
    last = dt.date.fromisoformat(list(days)[-1])
    start = last - dt.timedelta(days=(last.weekday() + 1) % 7 + 7 * (WEEKS - 1))
    recent = {d: c for d, c in days.items() if dt.date.fromisoformat(d) >= start}
    peak = max(recent.values() or [1])
    cells = ""
    for d, c in recent.items():
        off = (dt.date.fromisoformat(d) - start).days
        x, y = 50 + (off // 7) * 21, 352 + (off % 7) * 21
        cells += f'    <rect x="{x}" y="{y}" width="17" height="17" rx="4" fill="{level(c, peak)}"/>\n'

    koi = b64(KOI)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W + 24}" height="{H + 24}" viewBox="-12 -12 {W + 24} {H + 24}">
  <style>
    @font-face {{ font-family: 'Anton'; src: url(data:font/woff2;base64,{b64(os.path.join(FONTS, "anton.woff2"))}) format('woff2'); }}
    @font-face {{ font-family: 'Inter6'; src: url(data:font/woff2;base64,{b64(os.path.join(FONTS, "inter-600.woff2"))}) format('woff2'); }}
    .h {{ font-family: 'Anton', Impact, sans-serif; font-size: 78px; fill: {INK}; }}
    .n {{ font-family: 'Anton', Impact, sans-serif; font-size: 72px; }}
    .l {{ font-family: 'Inter6', sans-serif; font-size: 14px; letter-spacing: 3.5px; fill: {LIGHT}; }}
    .s {{ font-family: 'Inter6', sans-serif; font-size: 16px; fill: {MUTED}; }}
    .k {{ font-family: 'Inter6', sans-serif; font-size: 13px; letter-spacing: 3px; fill: #8E8F99; }}
    .pulse {{ transform-box: fill-box; transform-origin: center; animation: pulse 2.4s ease-out infinite; opacity: 0; }}
    @keyframes pulse {{ 0% {{ transform: scale(0.5); opacity: .45; }} 100% {{ transform: scale(1.6); opacity: 0; }} }}
  </style>
  <defs>
    <pattern id="g" width="65" height="65" patternUnits="userSpaceOnUse">
      <path d="M 65 0 L 0 0 0 65" fill="none" stroke="#3a3a3a" stroke-width="1"/>
    </pattern>
    <linearGradient id="fade" x1="0" x2="1" y1="0" y2="0">
      <stop offset="0" stop-color="#fff" stop-opacity="0.06"/>
      <stop offset="0.55" stop-color="#fff" stop-opacity="0.22"/>
      <stop offset="1" stop-color="#fff" stop-opacity="0.75"/>
    </linearGradient>
    <mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
    <clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{BG}"/>
    <rect width="{W}" height="{H}" fill="url(#g)" mask="url(#m)"/>
    <text class="h" x="48" y="100">ACTIVITY</text>
    <circle cx="307" cy="92" r="16" fill="{RED}" opacity="0.15"/>
    <circle class="pulse" cx="307" cy="92" r="16" fill="{RED}"/>
    <circle cx="307" cy="92" r="8" fill="{RED}"/>
{stats}    <text class="l" x="52" y="336">LAST 6 MONTHS</text>
{cells}    <rect x="740" y="40" width="410" height="460" rx="16" fill="#2E2F37"/>
    <image href="data:image/gif;base64,{koi}" x="765" y="70" width="360" height="360"/>
    <text class="k" x="945" y="470" text-anchor="middle">MY KOI · REDRAWN NIGHTLY</text>
  </g>
</svg>'''


if __name__ == "__main__":
    joined, days = fetch()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(joined, days))
    print(f"wrote {OUT}")
