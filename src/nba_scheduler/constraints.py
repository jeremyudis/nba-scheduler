from __future__ import annotations

from collections import defaultdict

import pandas as pd


def validate_schedule(schedule: list[dict] | pd.DataFrame) -> dict[str, object]:
    """
    Validate a schedule has 82 games per team and no duplicate dates.

    Args:
        schedule: Either a list of dicts or a pandas DataFrame with schedule data.

    Returns:
        Dict with keys: ok (bool), errors (list), teams (int), games (int).
    """
    errors = []
    by_team_games = defaultdict(int)
    by_team_date = defaultdict(set)

    # Convert DataFrame to iterable of dicts if needed
    if isinstance(schedule, pd.DataFrame):
        # Convert datetime to string for consistency
        rows = schedule.to_dict("records")
        for row in rows:
            if "date" in row and hasattr(row["date"], "strftime"):
                row["date"] = row["date"].strftime("%Y-%m-%d")
    else:
        rows = schedule

    for row in rows:
        team_home = row["home_team"]
        team_away = row["away_team"]
        date = row["date"]

        by_team_games[team_home] += 1
        by_team_games[team_away] += 1

        if date in by_team_date[team_home]:
            errors.append(f"{team_home} has duplicate date {date}")
        if date in by_team_date[team_away]:
            errors.append(f"{team_away} has duplicate date {date}")

        by_team_date[team_home].add(date)
        by_team_date[team_away].add(date)

    for team, n in by_team_games.items():
        if n != 82:
            errors.append(f"{team} has {n} games (expected 82)")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "teams": len(by_team_games),
        "games": len(rows),
    }
