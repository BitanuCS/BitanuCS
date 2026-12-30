"""Draws the last year of GitHub contributions as an SVG in the banner's colours.

Usage: GITHUB_TOKEN=... python3 scripts/contributions.py <user> <output.svg>
glyphs.json holds letter outlines from Bricolage Grotesque (SIL Open Font License).
"""
import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

GLYPHS = json.loads(Path(__file__).with_name("glyphs.json").read_text())
LEVELS = {"NONE": "#1f4f66", "FIRST_QUARTILE": "#8f4a5a", "SECOND_QUARTILE": "#e4654a",
          "THIRD_QUARTILE": "#f5a25d", "FOURTH_QUARTILE": "#ffd166"}
CREAM, SOFT = "#fff3dc", "#bfe0d6"
QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""


def fetch(user):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": user}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def text(s, x, y, size, fill, face="medium"):
    out, k = [], size / 100
    for ch in s:
        width, path = GLYPHS[face][ch]
        if path:
            out.append(f'<path transform="translate({x:.1f} {y}) scale({k})" d="{path}"/>')
        x += width * k
    return f'<g fill="{fill}">{"".join(out)}</g>', x


def draw(cal):
    weeks, total = cal["weeks"], f"{cal['totalContributions']:,}"
    left, top, step, cell = 45, 122, 22.5, 18
    body, end = text(total, left, 66, 44, "#ffd166", "bold")
    body += text("contributions in the last year", end + 12, 66, 27, CREAM)[0]
    x = 1025
    label, x = text("Less", x, 63, 19, SOFT)
    body += label
    x += 9
    for colour in LEVELS.values():
        body += f'<rect x="{x:.1f}" y="48" width="18" height="18" rx="5" fill="{colour}"/>'
        x += 23
    body += text("More", x + 4, 63, 19, SOFT)[0]
    last_month, last_x = None, -99
    for i, week in enumerate(weeks):
        wx = left + i * step
        month = date.fromisoformat(week["contributionDays"][0]["date"]).strftime("%b")
        if month != last_month:
            # Skip a month that only fills the first column or two, so the next one has room.
            ahead = weeks[min(i + 2, len(weeks) - 1)]["contributionDays"][0]["date"]
            if wx - last_x > 40 and i < len(weeks) - 2 and date.fromisoformat(ahead).strftime("%b") == month:
                body += text(month, wx, 108, 19, SOFT)[0]
                last_x = wx
            last_month = month
        cells = "".join(
            f'<rect x="{wx}" y="{top + d["weekday"] * step}" width="{cell}" height="{cell}" rx="5" '
            f'fill="{LEVELS[d["contributionLevel"]]}"/>' for d in week["contributionDays"])
        body += f'<g class="w" style="animation-delay:{i * .025:.3f}s">{cells}</g>'
    name = f"{total} contributions in the last year"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 306" width="1280" height="306" role="img" '
            f'aria-label="{name}"><style>.w{{animation:w .5s ease-out backwards}}@keyframes w{{from{{opacity:0;'
            f'transform:translateY(10px)}}}}@media(prefers-reduced-motion:reduce){{.w{{animation:none}}}}</style>'
            f'<rect width="1280" height="306" rx="26" fill="#123c56"/>{body}</svg>\n')


if __name__ == "__main__":
    user, target = sys.argv[1:]
    out = Path(target)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(draw(fetch(user)), encoding="utf-8")
