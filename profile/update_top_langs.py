
from html import escape
import json
import os
import urllib.error
import urllib.request

USERNAME = "Ryan3103"
TOKEN = os.environ["GITHUB_TOKEN"]
OUTPUT_PATH = "profile/top-langs.svg"

TOP_N = 5
TOTAL_WIDTH = 280

SHADES = [
    "#E6EDF3",
    "#C9D1D9",
    "#9BA3AE",
    "#768390",
    "#545D68",
]


def api_get(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "GitHub-Actions-Top-Langs-Updater",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"GitHub API error ({error.code}): {details}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Connection error: {error.reason}"
        ) from error


def fetch_all_repos() -> list[dict]:
    repos = []
    page = 1

    while True:
        batch = api_get(
            "https://api.github.com/user/repos"
            f"?visibility=all&affiliation=owner"
            f"&sort=updated&per_page=100&page={page}"
        )

        if not batch:
            break

        for repo in batch:
            owner = repo.get("owner", {}).get("login", "")

            if owner.lower() != USERNAME.lower():
                continue

            if repo.get("fork") or repo.get("archived"):
                continue

            repos.append(repo)

        if len(batch) < 100:
            break

        page += 1

    public_count = sum(not repo["private"] for repo in repos)
    private_count = sum(repo["private"] for repo in repos)

    print(f"Public repositories: {public_count}")
    print(f"Private repositories: {private_count}")
    print(f"Total repositories: {len(repos)}")

    return repos


def get_top_languages() -> list[dict]:
    totals: dict[str, int] = {}

    repos = fetch_all_repos()

    print(f"Repositories found: {len(repos)}")

    for repo in repos:
        languages_url = (
            f"https://api.github.com/repos/"
            f"{repo['full_name']}/languages"
        )

        try:
            languages = api_get(languages_url)

        except RuntimeError as error:
            print(f"Skipping {repo['full_name']}: {error}")
            continue

        for language, byte_count in languages.items():
            totals[language] = (
                totals.get(language, 0) + byte_count
            )

    if not totals:
        return []

    sorted_langs = sorted(
        totals.items(),
        key=lambda item: item[1],
        reverse=True
    )[:TOP_N]

    # Percentages use all detected languages.
    total_bytes = sum(totals.values()) or 1

    return [
        {
            "name": language,
            "pct": (byte_count / total_bytes) * 100,
            "color": SHADES[index % len(SHADES)],
        }
        for index, (language, byte_count)
        in enumerate(sorted_langs)
    ]


def build_svg(langs: list[dict]) -> str:
    if not langs:
        bar_segments = ""
        lang_rows = (
            '<text x="0" y="16" class="lang-pct">'
            'No language data available'
            '</text>'
        )

    else:
        bar_parts = []
        current_x = 0.0

        for item in langs:
            segment_width = (
                item["pct"] / 100.0
            ) * TOTAL_WIDTH

            if segment_width <= 0:
                continue

            bar_parts.append(
                f'<rect x="{current_x:.2f}" y="0" '
                f'width="{segment_width:.2f}" height="8" '
                f'rx="2" fill="{item["color"]}" />'
            )

            current_x += segment_width

        row_parts = []
        line_height = 21

        for index, item in enumerate(langs):
            y = index * line_height + 12
            safe_name = escape(item["name"])
            percentage = f'{item["pct"]:.1f}%'

            row_parts.append(
                f'<g transform="translate(0, {y})">'
                f'<circle cx="5" cy="-4" r="4.5" '
                f'fill="{item["color"]}" />'
                f'<text x="16" y="0" class="lang-name">'
                f'{safe_name}</text>'
                f'<text x="280" y="0" text-anchor="end" '
                f'class="lang-pct">{percentage}</text>'
                f'</g>'
            )

        bar_segments = "\n    ".join(bar_parts)
        lang_rows = "\n    ".join(row_parts)

    return f"""<svg
  width="330"
  height="195"
  viewBox="0 0 330 195"
  fill="none"
  xmlns="http://www.w3.org/2000/svg"
  role="img"
  aria-labelledby="topLangsTitleId"
>
  <title id="topLangsTitleId">{USERNAME}'s Top Languages</title>

  <style>
    .header {{
      font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif;
      fill: #E6EDF3;
    }}

    .lang-name {{
      font: 600 12.5px 'Segoe UI', Ubuntu, Sans-Serif;
      fill: #C9D1D9;
    }}

    .lang-pct {{
      font: 600 12px 'Segoe UI', Ubuntu, Sans-Serif;
      fill: #8B949E;
    }}

    .progress-bar-bg {{
      fill: #21262D;
    }}
  </style>

  <rect
    x="0.5"
    y="0.5"
    rx="6"
    height="99%"
    stroke="#30363D"
    width="329"
    fill="#161B22"
    stroke-opacity="0.9"
  />

  <g transform="translate(25, 35)">
    <text x="0" y="0" class="header">Most Used Languages</text>
  </g>

  <g transform="translate(25, 54)">
    <rect
      x="0"
      y="0"
      width="280"
      height="8"
      rx="4"
      class="progress-bar-bg"
    />
    {bar_segments}
  </g>

  <g transform="translate(25, 76)">
    {lang_rows}
  </g>
</svg>
"""


def main() -> None:
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    languages = get_top_languages()
    output_svg = build_svg(languages)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        file.write(output_svg)

    print(f"Updated: {OUTPUT_PATH}")

    for language in languages:
        print(
            f'{language["name"]}: {language["pct"]:.1f}%'
        )


if __name__ == "__main__":
    main()
