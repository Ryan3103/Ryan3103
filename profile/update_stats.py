import json
import os
import urllib.request

USERNAME = "Ryan3103"
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      nodes {
        stargazerCount
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    pullRequests {
      totalCount
    }
    issues {
      totalCount
    }
    repositoriesContributedTo(contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) {
      totalCount
    }
  }
}
"""


def format_number(num: int) -> str:
    if num >= 1000:
        return f"{num / 1000:.1f}k"
    return str(num)


def calculate_rank(commits: int, prs: int, issues: int, stars: int) -> str:
    score = commits * 1 + prs * 4 + issues * 2 + stars * 10
    if score >= 2500:
        return "A+"
    if score >= 1800:
        return "A"
    if score >= 1200:
        return "B+"
    if score >= 700:
        return "B"
    return "C+"


def main():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "GitHub-Actions-Stats-Updater",
        },
    )

    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    if "errors" in payload:
        raise RuntimeError(f"GraphQL errors: {json.dumps(payload['errors'])}")

    user = payload.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"User not found in response: {json.dumps(payload)}")

    stars = sum(repo["stargazerCount"] for repo in user["repositories"]["nodes"])
    commits = (
        user["contributionsCollection"]["totalCommitContributions"]
        + user["contributionsCollection"]["restrictedContributionsCount"]
    )
    prs = user["pullRequests"]["totalCount"]
    issues = user["issues"]["totalCount"]
    contribs = user["repositoriesContributedTo"]["totalCount"]
    rank = calculate_rank(commits, prs, issues, stars)

    with open("profile/github-stats.template.svg", "r", encoding="utf-8") as f:
        svg = f.read()

    replacements = {
        "{{STARS}}": format_number(stars),
        "{{COMMITS}}": format_number(commits),
        "{{PRS}}": format_number(prs),
        "{{ISSUES}}": format_number(issues),
        "{{CONTRIBS}}": format_number(contribs),
        "{{RANK}}": rank,
    }

    for placeholder, value in replacements.items():
        svg = svg.replace(placeholder, value)

    with open("profile/github-stats.svg", "w", encoding="utf-8") as f:
        f.write(svg)

    print(f"Updated github-stats.svg -> stars={stars}, commits={commits}, prs={prs}, issues={issues}, contribs={contribs}, rank={rank}")


if __name__ == "__main__":
    main()
