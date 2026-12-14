import json
import os
import urllib.request
from html import escape

USERNAME = "Ryan3103"
TOKEN = os.environ["GITHUB_TOKEN"]
TOP_N = 5
TOTAL_WIDTH = 280

# Tons neutros monocromáticos alinhados ao tema cinza/grafite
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


def fetch_all_repos():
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


def get_top_languages():
    totals = {}
    for repo_name in fetch_all_repos():
        langs = api_get(f"https://api.github.com/repos/{USERNAME}/{repo_name}/languages")
        for lang, byte_count in langs.items():
            totals[lang] = totals.get(lang, 0) + byte_count

    if not totals:
        return []

    sorted_langs = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:TOP_N]
    total_bytes = sum(count for _, count in sorted_langs) or 1

    result = []
    for idx, (lang, byte_count) in enumerate(sorted_langs):
        pct = (byte_count / total_bytes) * 100
        result.append(
            {
                "name": lang,
                "pct": pct,
                "color": SHADES[idx % len(SHADES)],
            }
        )
    return result


def build_svg(langs):
    with open("profile/top-langs.template.svg", "r", encoding="utf-8") as f:
        svg = f.read()

    if not langs:
        return svg.replace("{{BAR_SEGMENTS}}", "").replace(
            "{{LANG_ROWS}}",
            '<text x="0" y="16" class="lang-pct">No public language data available</text>',
        )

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

    return svg.replace("{{BAR_SEGMENTS}}", "\n    ".join(bar_parts)).replace(
        "{{LANG_ROWS}}", "\n    ".join(row_parts)
    )


def main():
    langs = get_top_languages()
    output_svg = build_svg(langs)
    with open("profile/top-langs.svg", "w", encoding="utf-8") as f:
        f.write(output_svg)


if __name__ == "__main__":
    main()
