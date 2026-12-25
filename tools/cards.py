import datetime as dt
import json
import math
import os
import pathlib
import sys
import urllib.request

LOGIN = "KlebersonDuarte"
MARKUP = {"HTML", "CSS", "SCSS", "Hack", "Dockerfile", "Makefile", "CMake", "Jinja", "Batchfile"}
WIDTH, HEIGHT = 272, 172

PROFILE = """query($login:String!){user(login:$login){createdAt followers{totalCount}
contributionsCollection{totalCommitContributions totalPullRequestReviewContributions}
pullRequests{totalCount} issues{totalCount}
repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{stargazerCount
languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""
CALENDAR = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""

STYLE = """
.t{font:700 13px 'Segoe UI',Ubuntu,Arial,sans-serif;fill:#a8e05f}
.l{font:500 11.5px 'Segoe UI',Ubuntu,Arial,sans-serif;fill:#cfdde6}
.v{font:700 11.5px 'Segoe UI',Ubuntu,Arial,sans-serif;fill:#edf4f8}
.s{font:500 10px 'Segoe UI',Ubuntu,Arial,sans-serif;fill:#a5bbca}
.n{font:800 26px 'Segoe UI',Ubuntu,Arial,sans-serif;fill:#edf4f8}
.m{text-anchor:middle}.e{text-anchor:end}
.ring{animation:draw 1.4s ease-out both}@keyframes draw{from{stroke-dashoffset:var(--c)}}
.bar{transform-origin:16px 0;animation:grow 1s ease-out both}@keyframes grow{from{transform:scaleX(0)}}
@media (prefers-reduced-motion:reduce){.ring,.bar{animation:none}}"""


def ask(token, query, **variables):
    body = json.dumps({"query": query, "variables": {"login": LOGIN, **variables}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql", body, {"Authorization": f"Bearer {token}", "User-Agent": "profile-cards"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors") or not (answer.get("data") or {}).get("user"):
        raise SystemExit(f"GitHub did not return the profile: {answer.get('errors')}")
    return answer["data"]["user"]


def read_days(token, created_at, now):
    days = {}
    start = dt.datetime.fromisoformat(created_at)
    while start < now:
        end = min(start + dt.timedelta(days=364), now)
        user = ask(token, CALENDAR, **{"from": start.isoformat(), "to": end.isoformat()})
        for week in user["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for day in week["contributionDays"]:
                days[day["date"]] = max(days.get(day["date"], 0), day["contributionCount"])
        start = end
    return sorted(days.items())


def streaks(days):
    runs, first = [], None
    for index, (date, count) in enumerate(days):
        if count and first is None:
            first = index
        if first is not None and (not count or index == len(days) - 1):
            last = index if count else index - 1
            runs.append((last - first + 1, days[first][0], days[last][0]))
            first = None
    longest = max(runs, default=(0, "", ""))
    recent = {date for date, _ in days[-2:]}
    current = runs[-1] if runs and runs[-1][2] in recent else (0, "", "")
    return current, longest


def grade(commits, pulls, issues, reviews, stars, followers):
    half_life = lambda value: 1 - 2**-value
    saturation = lambda value: value / (1 + value)
    score = (
        2 * half_life(commits / 250)
        + 3 * half_life(pulls / 50)
        + half_life(issues / 25)
        + half_life(reviews / 2)
        + 4 * saturation(stars / 50)
        + saturation(followers / 10)
    ) / 12
    percentile = 100 * (1 - score)
    limits = [(1, "S"), (12.5, "A+"), (25, "A"), (37.5, "A-"), (50, "B+"), (62.5, "B"), (75, "B-"), (87.5, "C+")]
    return next((name for limit, name in limits if percentile <= limit), "C"), score


def languages(repositories, limit=6):
    sizes, colors = {}, {}
    for repository in repositories:
        for edge in repository["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in MARKUP:
                sizes[name] = sizes.get(name, 0) + edge["size"]
                colors[name] = edge["node"]["color"] or "#a5bbca"
    total = sum(sizes.values())
    top = sorted(sizes, key=sizes.get, reverse=True)[:limit]
    return [(name, 100 * sizes[name] / total, colors[name]) for name in top]


def short_date(value):
    return dt.date.fromisoformat(value).strftime("%b %d").replace(" 0", " ") if value else ""


def period(run):
    return "No active streak" if not run[0] else " - ".join(dict.fromkeys(map(short_date, run[1:])))


def card(label, content):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'role="img" aria-label="{label}"><style>{STYLE}</style>'
        f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" fill="#0d1b2a" stroke="#2b4a66"/>'
        f"{content}</svg>\n"
    )


def ring(x, y, radius, share):
    length = 2 * math.pi * radius
    return (
        f'<circle cx="{x}" cy="{y}" r="{radius}" fill="none" stroke="#2b4a66" stroke-width="5"/>'
        f'<circle class="ring" style="--c:{length:.1f}" cx="{x}" cy="{y}" r="{radius}" fill="none" stroke="#a8e05f" '
        f'stroke-width="5" stroke-linecap="round" stroke-dasharray="{length:.1f}" '
        f'stroke-dashoffset="{length * (1 - share):.1f}" transform="rotate(-90 {x} {y})"/>'
    )


def streak_card(current, longest, total):
    return card(
        f"{current[0]} day streak, longest {longest[0]} days, {total} contributions",
        '<text class="t" x="16" y="26">Current streak</text>'
        + ring(136, 78, 33, 1)
        + '<path d="M136 34c1 6 8 8 8 15a8 8 0 0 1-16 0c0-4 3-5 3-9 2 1 3 2 3 4 2-2 3-6 2-10z" fill="#ffc44d" '
        'stroke="#0d1b2a" stroke-width="3" paint-order="stroke"/>'
        f'<text class="n m" x="136" y="90">{current[0]}</text>'
        f'<text class="s m" x="136" y="127">{period(current)}</text>'
        f'<text class="l" x="16" y="156">Longest <tspan class="v">{longest[0]} days</tspan></text>'
        f'<text class="l e" x="256" y="156">Total <tspan class="v">{total:,}</tspan></text>',
    )


def stats_card(name, score, rows):
    lines = "".join(
        f'<text class="l" x="16" y="{54 + 22 * i}">{label}</text>'
        f'<text class="v e" x="150" y="{54 + 22 * i}">{value:,}</text>'
        for i, (label, value) in enumerate(rows)
    )
    return card(
        f"GitHub grade {name}",
        f'<text class="t" x="16" y="26">GitHub stats</text>{lines}'
        + ring(212, 94, 34, score)
        + f'<text class="n m" x="212" y="103">{name}</text>',
    )


def languages_card(items):
    shown = sum(share for _, share, _ in items)
    x, bar, legend = 16, "", ""
    for i, (name, share, color) in enumerate(items):
        width = 240 * share / shown
        bar += f'<rect x="{x:.1f}" y="42" width="{width:.1f}" height="9" fill="{color}"/>'
        x += width
        left, top = 16 + 124 * (i % 2), 80 + 28 * (i // 2)
        legend += (
            f'<circle cx="{left + 4}" cy="{top - 4}" r="4.5" fill="{color}"/>'
            f'<text class="l" x="{left + 14}" y="{top}">{name}</text>'
            f'<text class="s e" x="{left + 114}" y="{top}">{share:.0f}%</text>'
        )
    return card(
        "Most used languages: " + ", ".join(name for name, _, _ in items),
        '<text class="t" x="16" y="26">Most used languages</text>'
        '<clipPath id="r"><rect x="16" y="42" width="240" height="9" rx="4.5"/></clipPath>'
        f'<g clip-path="url(#r)"><g class="bar">{bar}</g></g>{legend}',
    )


def main(folder):
    token = os.environ["GITHUB_TOKEN"]
    user = ask(token, PROFILE)
    days = read_days(token, user["createdAt"], dt.datetime.now(dt.timezone.utc))
    total = sum(count for _, count in days)
    items = languages(user["repositories"]["nodes"])
    if not total or not items:
        raise SystemExit("GitHub returned an empty profile, keeping the previous cards")
    year = user["contributionsCollection"]
    commits, pulls = year["totalCommitContributions"], user["pullRequests"]["totalCount"]
    reviews, issues = year["totalPullRequestReviewContributions"], user["issues"]["totalCount"]
    stars = sum(repository["stargazerCount"] for repository in user["repositories"]["nodes"])
    name, score = grade(commits, pulls, issues, reviews, stars, user["followers"]["totalCount"])
    rows = [
        ("Commits (year)", commits),
        ("Pull requests", pulls),
        ("Public repos", len(user["repositories"]["nodes"])),
        ("Languages", len({e["node"]["name"] for r in user["repositories"]["nodes"] for e in r["languages"]["edges"]} - MARKUP)),
        ("Stars", stars),
    ]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "streak.svg").write_text(streak_card(*streaks(days), total), "utf-8")
    (folder / "stats.svg").write_text(stats_card(name, score, rows), "utf-8")
    (folder / "languages.svg").write_text(languages_card(items), "utf-8")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
