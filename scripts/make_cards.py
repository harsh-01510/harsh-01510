#!/usr/bin/env python3
"""Generate GitHub stats + top-language SVG cards for this profile README.

Runs in GitHub Actions with GITHUB_TOKEN. Uses only the standard library.
Usage: make_cards.py USERNAME OUTPUT_DIR   (or --demo OUTPUT_DIR for sample data)
"""
import json, os, sys, urllib.request
from html import escape

QUERY = """
query($login: String!) {
  user(login: $login) {
    name login
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar { totalContributions }
    }
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}"""

def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-cards"})
    with urllib.request.urlopen(req) as r:
        body = json.load(r)
    if "errors" in body:
        sys.exit(f"GraphQL error: {body['errors']}")
    u = body["data"]["user"]
    cc = u["contributionsCollection"]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        if repo["name"].lower() == u["login"].lower():
            continue  # skip this profile repo (its card script is not "your" code)
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            size, color = langs.get(n, (0, e["node"]["color"] or "#8b949e"))
            langs[n] = (size + e["size"], color)
    return {
        "name": u["name"] or u["login"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "contribs": cc["contributionCalendar"]["totalContributions"],
        "prs": u["pullRequests"]["totalCount"],
        "issues": u["issues"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "followers": u["followers"]["totalCount"],
        "langs": sorted(langs.items(), key=lambda kv: -kv[1][0]),
    }

BG, BORDER, TITLE, TEXT, MUTED, ACCENT = "#0d1117", "#30363d", "#58a6ff", "#c9d1d9", "#8b949e", "#39d353"
FONT = "font-family=\"'Segoe UI', Ubuntu, 'Helvetica Neue', Sans-Serif\""

def card(w, h, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
  <style>
    .t {{ fill: {TITLE}; font-size: 18px; font-weight: 600; }}
    .l {{ fill: {TEXT}; font-size: 14px; }}
    .v {{ fill: {TEXT}; font-size: 14px; font-weight: 700; }}
    .m {{ fill: {MUTED}; font-size: 12px; }}
    .row {{ opacity: 0; animation: in .5s ease-out forwards; }}
    @keyframes in {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
  </style>
  <rect x="0.5" y="0.5" rx="8" width="{w-1}" height="{h-1}" fill="{BG}" stroke="{BORDER}"/>
  <g {FONT}>
    <text x="25" y="35" class="t">{escape(title)}</text>
{body}
  </g>
</svg>
'''

ICONS = {  # 16x16 octicon paths
 "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z",
 "commit": "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
 "flame": "M7.998 14.5c2.832 0 5-1.98 5-4.5 0-1.463-.68-2.19-1.879-3.383l-.036-.037c-1.013-1.008-2.3-2.29-2.834-4.434-.322.256-.63.579-.864.953-.432.696-.621 1.58-.046 2.73.473.947.67 2.284-.278 3.232-.61.61-1.545.84-2.403.633a2.79 2.79 0 0 1-1.436-.874A3.198 3.198 0 0 0 3 10c0 2.53 2.164 4.5 4.998 4.5Z",
 "pr": "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354Z",
 "issue": "M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z",
 "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
}

def stats_svg(d):
    rows = [("star", "Total stars", d["stars"]), ("commit", "Commits (last year)", d["commits"]),
            ("flame", "Contributions (last year)", d["contribs"]), ("pr", "Pull requests", d["prs"]),
            ("issue", "Issues", d["issues"]), ("repo", "Public repositories", d["repos"])]
    body = []
    for i, (ic, label, val) in enumerate(rows):
        y = 62 + i * 25
        body.append(f'    <g class="row" style="animation-delay:{150*i}ms" transform="translate(25,{y})">'
                    f'<path d="{ICONS[ic]}" fill="{ACCENT}" transform="translate(0,-12)"/>'
                    f'<text x="26" y="0" class="l">{label}:</text>'
                    f'<text x="230" y="0" class="v">{val:,}</text></g>')
    # simple rank ring based on contributions
    pct = min(d["contribs"] / 500, 1)
    circ = 2 * 3.14159 * 40
    body.append(f'''    <g transform="translate(375,105)">
      <circle r="40" fill="none" stroke="{BORDER}" stroke-width="6"/>
      <circle r="40" fill="none" stroke="{ACCENT}" stroke-width="6" stroke-linecap="round"
        stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ*(1-pct):.1f}" transform="rotate(-90)"/>
      <text y="6" text-anchor="middle" class="v" style="font-size:20px">{d["contribs"]}</text>
      <text y="62" text-anchor="middle" class="m">this year</text>
    </g>''')
    return card(467, 220, f"{d['name']}'s GitHub Stats", "\n".join(body))

def langs_svg(d, top=6):
    langs = d["langs"][:top]
    total = sum(s for _, (s, _) in langs) or 1
    w, bar_w = 340, 290
    body, x = [], 25
    body.append(f'    <mask id="m"><rect x="25" y="52" width="{bar_w}" height="10" rx="5" fill="#fff"/></mask>')
    for name, (size, color) in langs:
        seg = bar_w * size / total
        body.append(f'    <rect mask="url(#m)" x="{x:.1f}" y="52" width="{seg:.1f}" height="10" fill="{color}"/>')
        x += seg
    for i, (name, (size, color)) in enumerate(langs):
        col, row = i % 2, i // 2
        gx, gy = 25 + col * 150, 92 + row * 28
        body.append(f'    <g class="row" style="animation-delay:{150*i}ms" transform="translate({gx},{gy})">'
                    f'<circle cx="5" cy="-5" r="5" fill="{color}"/>'
                    f'<text x="16" y="0" class="l">{escape(name)}</text>'
                    f'<text x="140" y="0" text-anchor="end" class="m">{100*size/total:.1f}%</text></g>')
    if not langs:
        body.append(f'    <text x="25" y="95" class="m">No language data yet</text>')
    return card(w, 220, "Most Used Languages", "\n".join(body))

if __name__ == "__main__":
    if sys.argv[1] == "--demo":
        data = {"name": "harsh-01510", "stars": 3, "commits": 71, "contribs": 71, "prs": 0,
                "issues": 0, "repos": 11, "followers": 2,
                "langs": [("Kotlin", (52000, "#A97BFF")), ("Java", (21000, "#b07219")),
                          ("PHP", (9000, "#4F5D95")), ("HTML", (4000, "#e34c26")),
                          ("CSS", (2500, "#563d7c")), ("JavaScript", (1200, "#f1e05a"))]}
        out = sys.argv[2]
    else:
        data = fetch(sys.argv[1], os.environ["GITHUB_TOKEN"])
        out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "stats.svg"), "w").write(stats_svg(data))
    open(os.path.join(out, "top-langs.svg"), "w").write(langs_svg(data))
    print("Wrote stats.svg and top-langs.svg to", out)
