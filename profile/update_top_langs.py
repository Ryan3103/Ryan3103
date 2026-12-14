from html import escape
import json
import os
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
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_all_repos() -> list[str]:
    repos = []
    page = 1
    while True:
        batch = api_get(
            f"https://api.github.com/users/{USERNAME}/repos?type=owner&sort=updated&per_page=100&page={page}"
        )
        if not batch:
            break
        for repo in batch:
            if not repo.get("fork") and not repo.get("archived"):
                repos.append(repo["name"])
        if len(batch) < 100:
            break
        page += 1
    return repos


def get_top_languages() -> list[dict]:
    totals: dict[str, int] = {}
    for repo_name in fetch_all_repos():
        langs = api_get(f"https://api.github.com/repos/{USERNAME}/{repo_name}/languages")
        for lang, byte_count in langs.items():
            totals[lang] = totals.get(lang, 0) + byte_count

    if not totals:
        return []

    sorted_langs = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:TOP_N]
    total_bytes = sum(count for _, count in sorted_langs) or 1

    return [
        {
            "name": lang,
            "pct": (byte_count / total_bytes) * 100,
            "color": SHADES[idx % len(SHADES)],
        }
        for idx, (lang, byte_count) in enumerate(sorted_langs)
    ]


def build_svg(langs: list[dict]) -> str:
    if not langs:
        bar_segments = ""
        lang_rows = '<text x="0" y="16" class="lang-pct">No public language data available</text>'
    else:
        bar_parts = []
        current_x = 0.0
        for item in langs:
            seg_w = max(4.0, (item["pct"] / 100.0) * TOTAL_WIDTH)
            if current_x + seg_w > TOTAL_WIDTH:
                seg_w = max(0.0, TOTAL_WIDTH - current_x)
            if seg_w > 0:
                bar_parts.append(
                    f'<rect x="{current_x:.1f}" y="0" width="{seg_w:.1f}" height="8" rx="4" fill="{item["color"]}" />'
                )
                current_x += seg_w

        row_parts = []
        line_height = 21
        for idx, item in enumerate(langs):
            y = idx * line_height + 12
            safe_name = escape(item["name"])
            pct_text = f"{item['pct']:.1f}%"
            row_parts.append(
                f'<g transform="translate(0, {y})">'
                f'<circle cx="5" cy="-4" r="4.5" fill="{item["color"]}" />'
                f'<text x="16" y="0" class="lang-name">{safe_name}</text>'
                f'<text x="280" y="0" text-anchor="end" class="lang-pct">{pct_text}</text>'
                f"</g>"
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
      animation: fadeInAnimation 0.8s ease-in-out forwards;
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
    @keyframes fadeInAnimation {{
      from {{ opacity: 0; }}
      to {{ opacity: 1; }}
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
    <rect x="0" y="0" width="280" height="8" rx="4" class="progress-bar-bg" />
    {bar_segments}
  </g>

  <g transform="translate(25, 76)">
    {lang_rows}
  </g>
</svg>
"""


def main() -> None:
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    langs = get_top_languages()
    output_svg = build_svg(langs)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(output_svg)
    print(f"Wrote {OUTPUT_PATH}: {[l['name'] for l in langs]}")


if __name__ == "__main__":
    main()
