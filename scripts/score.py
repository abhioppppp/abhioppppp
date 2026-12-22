#!/usr/bin/env python3
"""Draw assets/score.svg: the last year of GitHub contributions as sheet music.

One note per week. Higher note = busier week, rest = no contributions.
Standard library only; needs GITHUB_TOKEN.
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request
from pathlib import Path

USER = os.environ.get("GH_USER", "abhioppppp")
OUT = Path(__file__).resolve().parent.parent / "assets" / "score.svg"
QUERY = """query($login:String!){user(login:$login){
  repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount}
  contributionsCollection{contributionCalendar{totalContributions
    weeks{contributionDays{date contributionCount}}}}}}"""

W, H, LEFT, RIGHT, TOP, GAP = 880, 210, 40, 842, 84, 12
BOTTOM = TOP + 4 * GAP


def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-score"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        sys.exit(f"GraphQL error: {body['errors']}")
    user = body["data"]["user"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = [
        (week["contributionDays"][0]["date"], sum(d["contributionCount"] for d in week["contributionDays"]))
        for week in calendar["weeks"]
    ]
    return weeks, calendar["totalContributions"], user["repositories"]["totalCount"]


def frame(caption, body=""):
    staff = "".join(
        f'<path d="M{LEFT} {TOP + i * GAP}H{RIGHT}" stroke="#6B4636" stroke-width="1"/>' for i in range(5)
    )
    ends = (
        f'<path d="M{RIGHT - 7} {TOP}V{BOTTOM}" stroke="#B79F8C" stroke-width="1.2"/>'
        f'<path d="M{RIGHT - 1.5} {TOP}V{BOTTOM}" stroke="#B79F8C" stroke-width="3"/>'
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{caption}">
<style>
.t{{font:italic 21px Georgia,'Times New Roman',serif;fill:#F6EBDD}}
.c{{font:15px system-ui,-apple-system,'Segoe UI',sans-serif;fill:#CDB8A6}}
.m{{font:13px system-ui,-apple-system,'Segoe UI',sans-serif;fill:#B79F8C}}
.n{{animation:in .35s ease-out both}}
@keyframes in{{from{{opacity:0;transform:translateY(-6px)}}}}
@media(prefers-reduced-motion:reduce){{.n{{animation:none}}}}
</style>
<rect width="{W}" height="{H}" rx="14" fill="#1E0E0B"/>
<text class="t" x="{LEFT}" y="42">A year on GitHub, as a score</text>
<text class="c" x="{RIGHT}" y="41" text-anchor="end">{caption}</text>
{staff}{ends}
{body}
</svg>
"""


def render(weeks, total, repos):
    peak = max(count for _, count in weeks) or 1
    step = (RIGHT - LEFT - 34) / len(weeks)
    parts, month, last_label = [], None, -100
    for i, (date, count) in enumerate(weeks):
        x = LEFT + 14 + i * step
        day = dt.date.fromisoformat(date)
        if day.month != month:
            if month is not None:
                parts.append(f'<path d="M{x - step / 2:.1f} {TOP}V{BOTTOM}" stroke="#6B4636"/>')
            if x - last_label > 34:
                parts.append(f'<text class="m" x="{x - 4:.1f}" y="{BOTTOM + 42}">{day:%b}</text>')
                last_label = x
            month = day.month
        delay = f'style="animation-delay:{i * 0.03:.2f}s"'
        if not count:
            parts.append(f'<rect class="n" {delay} x="{x - 3.5:.1f}" y="{TOP + 2 * GAP - 5}" width="7" height="5" fill="#8A6552"/>')
            continue
        level = max(1, round(8 * math.sqrt(count / peak)))
        y = BOTTOM - level * GAP / 2
        stem = f"M{x + 4.6:.1f} {y:.1f}v-27" if level < 4 else f"M{x - 4.6:.1f} {y:.1f}v27"
        colour = "#F6D9A8" if count == peak else "#E8963A"
        parts.append(
            f'<g class="n" {delay}><title>Week of {date}: {count}</title>'
            f'<path d="{stem}" stroke="{colour}" stroke-width="1.4"/>'
            f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="5.4" ry="4" transform="rotate(-20 {x:.1f} {y:.1f})" fill="{colour}"/></g>'
        )
    return frame(f"{total:,} contributions · busiest week {peak} · {repos} public repos", "\n".join(parts))


if __name__ == "__main__":
    OUT.write_text(render(*fetch()), encoding="utf-8")
