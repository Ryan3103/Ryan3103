
import json
import os
import urllib.request
from datetime import date, datetime, timedelta, timezone

USERNAME = "Ryan3103"
TOKEN = os.environ["GITHUB_TOKEN"]
OUTPUT_PATH = "profile/github-streak.svg"

START_DATE = date(2026, 4, 7)

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""


def fetch_contributions() -> dict:
    today = datetime.now(timezone.utc).date()

    variables = {
        "login": USERNAME,
        "from": f"{START_DATE.isoformat()}T00:00:00Z",
        "to": f"{today.isoformat()}T23:59:59Z",
    }

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({
            "query": QUERY,
            "variables": variables
        }).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "GitHub-Actions-Streak-Updater",
        },
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))

    if "errors" in payload:
        raise RuntimeError(
            f"GraphQL errors: {json.dumps(payload['errors'])}"
        )

    user = payload.get("data", {}).get("user")

    if not user:
        raise RuntimeError("GitHub user not found.")

    calendar = user["contributionsCollection"]["contributionCalendar"]

    days = []

    for week in calendar["weeks"]:
        for day_data in week["contributionDays"]:
            days.append({
                "date": date.fromisoformat(day_data["date"]),
                "count": day_data["contributionCount"],
            })

    days.sort(key=lambda item: item["date"])

    return {
        "total": calendar["totalContributions"],
        "days": days,
        "today": today,
    }


def format_date(value: date) -> str:
    return value.strftime("%b %-d")


def format_period(start: date, end: date) -> str:
    if start == end:
        return format_date(start)

    return f"{format_date(start)} - {format_date(end)}"


def calculate_streaks(data: dict) -> dict:
    days = data["days"]
    today = data["today"]

    active_days = {
        item["date"]: item["count"] > 0
        for item in days
    }

    # Current streak: today, or yesterday if today has no contribution.
    current_end = today

    if not active_days.get(current_end, False):
        current_end = today - timedelta(days=1)

    current_streak = 0
    current_start = current_end

    if active_days.get(current_end, False):
        current_start = current_end

        while active_days.get(current_start, False):
            current_streak += 1
            current_start -= timedelta(days=1)

        current_start += timedelta(days=1)

    # Longest streak in the entire queried period.
    longest_streak = 0
    longest_start = None
    longest_end = None

    streak_count = 0
    streak_start = None

    for item in days:
        current_date = item["date"]

        if item["count"] > 0:
            if streak_count == 0:
                streak_start = current_date

            streak_count += 1

            if streak_count > longest_streak:
                longest_streak = streak_count
                longest_start = streak_start
                longest_end = current_date
        else:
            streak_count = 0
            streak_start = None

    current_period = (
        format_period(current_start, current_end)
        if current_streak > 0
        else "No active streak"
    )

    longest_period = (
        format_period(longest_start, longest_end)
        if longest_streak > 0
        else "No streak yet"
    )

    return {
        "total": data["total"],
        "current": current_streak,
        "current_period": current_period,
        "longest": longest_streak,
        "longest_period": longest_period,
        "since": format_date(START_DATE),
    }


def build_svg(data: dict) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg"
  viewBox="0 0 495 195"
  width="495px"
  height="195px"
  role="img"
  aria-label="{USERNAME}'s GitHub streak">

  <title>{USERNAME}'s GitHub streak</title>

  <defs>
    <clipPath id="streak-card-clip">
      <rect width="495" height="195" rx="4.5"/>
    </clipPath>

    <mask id="streak-ring-mask">
      <rect width="495" height="195" fill="white"/>
      <ellipse cx="247.5" cy="32" rx="13" ry="18" fill="black"/>
    </mask>
  </defs>

  <rect width="495" height="195" rx="4.5" fill="#080808"/>

  <g clip-path="url(#streak-card-clip)">

    <line x1="165" y1="28" x2="165" y2="170"
      stroke="#FFD700" stroke-width="1" opacity="0.25"/>

    <line x1="330" y1="28" x2="330" y2="170"
      stroke="#FFD700" stroke-width="1" opacity="0.25"/>

    <!-- Total Contributions -->
    <g text-anchor="middle">
      <text x="82.5" y="80" fill="#ffffff"
        font-family="Segoe UI, Ubuntu, sans-serif"
        font-size="28" font-weight="700">{data["total"]}</text>

      <text x="82.5" y="116" fill="#ffffff"
        font-family="Segoe UI, Ubuntu, sans-serif"
        font-size="14">Total Contributions</text>

      <text x="82.5" y="146" fill="#ffffff"
        font-family="Segoe UI, Ubuntu, sans-serif"
        font-size="12">Since {data["since"]}, 2026</text>
    </g>

    <!-- Current Streak -->
    <g text-anchor="middle">

      <circle cx="247.5" cy="71" r="40"
        fill="none" stroke="#FFD700"
        stroke-width="5" mask="url(#streak-ring-mask)"/>

      <!-- Flame -->
      <path
        d="M 1.5 0.67 C 1.5 0.67 2.24 3.32 2.24 5.47 C 2.24 7.53 0.89 9.2 -1.17 9.2 C -3.23 9.2 -4.79 7.53 -4.79 5.47 L -4.76 5.11 C -6.78 7.51 -8 10.62 -8 13.99 C -8 18.41 -4.42 22 0 22 C 4.42 22 8 18.41 8 13.99 C 8 8.6 5.41 3.79 1.5 0.67 Z"
        transform="translate(247.5 19.5) scale(0.9)"
        fill="#FFD700"
      />

      <text x="247.5" y="80" fill="#ffffff"
        font-family="Segoe UI, Ubuntu, sans-serif"
        font-size="28" font-weight="700">{data["current"]}</text>

      <text x="247.5" y="140" fill="#FFD700"
        font-family="Segoe UI, Ubuntu, sans-serif"
        font-size="14" font-weight="700">Current Streak</text>

      <text x="247.5" y="166" fill="#ffffff"
        font-family="Segoe UI, Ubuntu, sans-serif"
        font-size="12">{data["current_period"]}</text>
    </g>

    <!-- Longest Streak -->
    <g text-anchor="middle">
      <text x="412.5" y="80" fill="#ffffff"
        font-family="Segoe UI, Ubuntu, sans-serif"
        font-size="28" font-weight="700">{data["longest"]}</text>

      <text x="412.5" y="116" fill="#ffffff"
        font-family="Segoe UI, Ubuntu, sans-serif"
        font-size="14">Longest Streak</text>

      <text x="412.5" y="146" fill="#ffffff"
        font-family="Segoe UI, Ubuntu, sans-serif"
        font-size="12">{data["longest_period"]}</text>
    </g>

  </g>

  <rect x="0.5" y="0.5" width="494" height="194"
    rx="4" fill="none"
    stroke="#FFD700" stroke-opacity="0.25"/>
</svg>
"""


def main() -> None:
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    contributions = fetch_contributions()
    stats = calculate_streaks(contributions)

    svg = build_svg(stats)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        file.write(svg)

    print(f"Wrote {OUTPUT_PATH}")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
