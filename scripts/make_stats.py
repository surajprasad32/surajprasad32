"""Draw the two GitHub cards for the profile page. Uses only public data and the Python standard library."""

import json
import os
import urllib.request
from html import escape
from pathlib import Path

LOGIN = os.environ.get("PROFILE_LOGIN", "surajprasad32")
HIDE = {"HTML", "CSS"}
OUT = Path(__file__).resolve().parent.parent / "stats"
BG, TITLE, TEXT, ACCENT = "#1a1b27", "#70a5fd", "#38bdae", "#bf91f3"
FONT = "font-family=\"'Segoe UI', Ubuntu, Helvetica, Arial, sans-serif\""

QUERY = """
query($login: String!) {
  user(login: $login) {
    pullRequests { totalCount }
    contributionsCollection { totalCommitContributions contributionCalendar { totalContributions } }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } }
      }
    }
  }
}
"""


def fetch() -> dict:
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors") or not body.get("data", {}).get("user"):
        raise SystemExit(f"GitHub did not return the data: {body.get('errors')}")
    return body["data"]["user"]


def frame(title: str, width: int, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="195" viewBox="0 0 {width} 195" role="img" '
        f'aria-label="{escape(title)}"><rect width="{width}" height="195" rx="6" fill="{BG}"/>'
        f'<text x="25" y="36" {FONT} font-size="18" font-weight="600" fill="{TITLE}">{escape(title)}</text>{body}</svg>\n'
    )


def stats_card(user: dict) -> str:
    repos = user["repositories"]
    activity = user["contributionsCollection"]
    rows = [
        ("Contributions (last year)", activity["contributionCalendar"]["totalContributions"]),
        ("Commits (last year)", activity["totalCommitContributions"]),
        ("Pull requests", user["pullRequests"]["totalCount"]),
        ("Public repositories", repos["totalCount"]),
        ("Stars earned", sum(r["stargazerCount"] for r in repos["nodes"])),
    ]
    rows = [r for r in rows if r[1] > 0]
    body = "".join(
        f'<circle cx="31" cy="{60 + i * 26}" r="4" fill="{ACCENT}"/>'
        f'<text x="46" y="{65 + i * 26}" {FONT} font-size="14" font-weight="600" fill="{TEXT}">{escape(name)}</text>'
        f'<text x="375" y="{65 + i * 26}" text-anchor="end" {FONT} font-size="14" font-weight="700" fill="{TEXT}">{value:,}</text>'
        for i, (name, value) in enumerate(rows)
    )
    return frame("Suraj's GitHub Stats", 400, body)


def languages_card(user: dict) -> str:
    sizes: dict[str, int] = {}
    colors: dict[str, str] = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in HIDE:
                sizes[name] = sizes.get(name, 0) + edge["size"]
                colors[name] = edge["node"]["color"] or "#8b949e"
    top = sorted(sizes.items(), key=lambda item: -item[1])[:8]
    total = sum(size for _, size in top) or 1
    body, x = '<clipPath id="bar"><rect x="25" y="54" width="300" height="9" rx="4.5"/></clipPath><g clip-path="url(#bar)">', 25.0
    for name, size in top:
        width = 300 * size / total
        body += f'<rect x="{x:.2f}" y="54" width="{width + 0.5:.2f}" height="9" fill="{escape(colors[name])}"/>'
        x += width
    body += "</g>"
    for i, (name, size) in enumerate(top):
        cx, cy = (30 if i % 2 == 0 else 205), 88 + (i // 2) * 26
        body += (
            f'<circle cx="{cx}" cy="{cy - 4}" r="5" fill="{escape(colors[name])}" stroke="#8b949e" stroke-width="0.5"/>'
            f'<text x="{cx + 12}" y="{cy}" {FONT} font-size="12" fill="{TEXT}">{escape(name)} {100 * size / total:.1f}%</text>'
        )
    return frame("Most Used Languages", 350, body)


def main() -> None:
    user = fetch()
    OUT.mkdir(exist_ok=True)
    (OUT / "github-stats.svg").write_text(stats_card(user), encoding="utf-8")
    (OUT / "top-languages.svg").write_text(languages_card(user), encoding="utf-8")


if __name__ == "__main__":
    main()
