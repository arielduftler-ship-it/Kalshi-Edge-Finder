"""
backfill_outcomes.py

Fills in the 'outcome' column of data/scan_log.csv using ESPN's public
scoreboard API. 'outcome' = 'yes' if the logged team (the favorite, home or
away) won, 'no' if they lost, left blank if the game hasn't finished yet.
This matches the logged Kalshi contract, where YES = that team wins.

Uses team_aliases.py for matching rather than a bare last-word nickname
(see run_daily_scan.py's match_kalshi_market docstring for why the naive
approach is unsafe — "Red Sox" and "White Sox" both reduce to "Sox").

Run periodically (daily is fine — settled games don't un-settle):
    python backfill_outcomes.py
"""

import csv
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from espn_client import ESPNClient
import team_aliases

LOG_PATH = Path(__file__).parent / "data" / "scan_log.csv"
ET = ZoneInfo("America/New_York")


def _team_matches(logged_team: str, sport: str, espn_team_name: str) -> bool:
    """True if espn_team_name (ESPN's displayName, e.g. 'Boston Red Sox')
    refers to the same team as logged_team (The Odds API's name for it)."""
    alias = team_aliases.lookup(sport, logged_team)
    if alias:
        _, nickname_key = alias
        return nickname_key in team_aliases.normalize(espn_team_name)
    # Not in the table — fall back to a loud, fragile last-word match.
    print(f"WARNING: '{logged_team}' not in team_aliases.py during backfill — "
          f"falling back to fragile last-word matching. Add this team to team_aliases.py.")
    nickname = team_aliases.normalize(logged_team.split()[-1])
    return bool(nickname) and nickname in team_aliases.normalize(espn_team_name)


def game_day(timestamp: str) -> str:
    """The US Eastern calendar day of a game, as 'YYYYMMDD'. ESPN files games
    under their US date, but the log stores UTC, where a 7:30pm ET game already
    carries the next day's date. Date-only values (older rows) are used as is."""
    if len(timestamp) <= 10:
        return timestamp.replace("-", "")
    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    return dt.astimezone(ET).strftime("%Y%m%d")


def find_result(espn: ESPNClient, sport: str, date_str: str, team_name: str, game_label: str):
    """'yes'/'no' for whether team_name won the logged game, or None if ESPN has
    no finished game for it. Searches only the game's own date and requires BOTH
    teams in game_label ('Away @ Home') to match, so a team's next game can
    never be mistaken for the logged one."""
    away, home = game_label.split(" @ ", 1)
    try:
        games = espn.get_scoreboard(sport, date_str)
    except Exception as e:
        print(f"ESPN fetch failed for {sport} {date_str}: {e}")
        return None
    for g in games:
        if not (g["completed"] and _team_matches(home, sport, g["home_team"])
                and _team_matches(away, sport, g["away_team"])):
            continue
        won = g["home_won"] if team_name == home else g["away_won"]
        return "yes" if won else "no"
    return None


def backfill():
    if not LOG_PATH.exists():
        print(f"No log file at {LOG_PATH} yet — run run_daily_scan.py first.")
        return

    with open(LOG_PATH, newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("Log file is empty.")
        return

    espn = ESPNClient()
    updated = 0

    for row in rows:
        if row.get("outcome"):
            continue  # already backfilled

        # Use the actual game date when we have it (game_time -- added once
        # we started scanning up to a week ahead, so scan_timestamp and the
        # game's real date can now be days apart). Older rows logged before
        # this column existed fall back to scan_timestamp, which is only
        # reliable for same-day signals.
        date_source = row.get("game_time") or row["scan_timestamp"]
        result = find_result(espn, row["sport"], game_day(date_source), row["team"], row["game_label"])
        if result:
            row["outcome"] = result
            updated += 1

    if updated:
        with open(LOG_PATH, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    print(f"Backfilled {updated} outcome(s) out of {len(rows)} logged rows.")


if __name__ == "__main__":
    backfill()
