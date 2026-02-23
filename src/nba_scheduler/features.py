from __future__ import annotations

import datetime as dt
from collections import defaultdict

import pandas as pd


def parse_date(value: str | pd.Timestamp) -> dt.date:
    """Parse date from string or pandas Timestamp."""
    if isinstance(value, pd.Timestamp):
        return value.date()
    return dt.date.fromisoformat(value)


def annotate_game_rest_advantage(schedule: list[dict]) -> list[dict]:
    rows = sorted(schedule, key=lambda r: (r["date"], r["game_id"]))
    last_game_date: dict[str, dt.date] = {}
    out = []
    for row in rows:
        d = parse_date(row["date"])
        h = row["home_team"]
        a = row["away_team"]
        h_rest = (d - last_game_date[h]).days - 1 if h in last_game_date else 2
        a_rest = (d - last_game_date[a]).days - 1 if a in last_game_date else 2

        new_row = dict(row)
        new_row["home_rest_days_calc"] = h_rest
        new_row["away_rest_days_calc"] = a_rest
        new_row["rest_advantage_home"] = h_rest - a_rest
        out.append(new_row)

        last_game_date[h] = d
        last_game_date[a] = d
    return out


def team_game_log(
    schedule: list[dict] | pd.DataFrame,
    team_locations: dict[str, tuple[float, float]] | None = None,
) -> dict[str, list[dict]]:
    """
    Build per-team game logs from a schedule.

    Args:
        schedule: List of game dictionaries or DataFrame with date, home_team, away_team, etc.
        team_locations: Optional dict mapping team_id -> (lat, lon). If provided,
                       includes "location" field in each game log entry.

    Returns:
        Dict mapping team_id -> list of game dicts, sorted by date.
        Each game dict includes: date, opponent, is_home, rest_days, rest_adv,
        cup_window, cup_night, is_played, home_win, team_win, and optionally
        game_id, location, post_cup_add_on.
    """
    # Convert DataFrame to list[dict] if needed
    if isinstance(schedule, pd.DataFrame):
        rows = schedule.to_dict("records")
    else:
        rows = schedule

    # First annotate with rest advantage if not already present
    if rows and "home_rest_days_calc" not in rows[0]:
        rows = annotate_game_rest_advantage(rows)

    logs: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        d = parse_date(row["date"])
        h = row["home_team"]
        a = row["away_team"]
        is_played = int(row.get("is_played", 1))
        home_win = int(row.get("home_win", 0))
        home_team_win = home_win if is_played else 0
        away_team_win = (1 - home_win) if is_played else 0

        # Base fields for home team
        home_entry = {
            "date": d,
            "opponent": a,
            "is_home": 1,
            "rest_days": row.get("home_rest_days_calc", row.get("home_rest_days", 2)),
            "rest_adv": row.get("rest_advantage_home", row.get("home_rest_days", 2) - row.get("away_rest_days", 2)),
            "cup_window": int(row.get("is_cup_window", 0)),
            "cup_night": int(row.get("is_cup_night", 0)),
            "is_played": is_played,
            "home_win": home_win,
            "team_win": home_team_win,
        }

        # Base fields for away team
        away_entry = {
            "date": d,
            "opponent": h,
            "is_home": 0,
            "rest_days": row.get("away_rest_days_calc", row.get("away_rest_days", 2)),
            "rest_adv": -row.get("rest_advantage_home", row.get("home_rest_days", 2) - row.get("away_rest_days", 2)),
            "cup_window": int(row.get("is_cup_window", 0)),
            "cup_night": int(row.get("is_cup_night", 0)),
            "is_played": is_played,
            "home_win": home_win,
            "team_win": away_team_win,
        }

        # Add optional fields if present in source data
        if "game_id" in row:
            home_entry["game_id"] = row["game_id"]
            away_entry["game_id"] = row["game_id"]

        if "is_post_cup_add_on" in row:
            home_entry["post_cup_add_on"] = int(row["is_post_cup_add_on"])
            away_entry["post_cup_add_on"] = int(row["is_post_cup_add_on"])

        # Add location if team_locations provided
        if team_locations is not None:
            home_entry["location"] = team_locations[h]
            away_entry["location"] = team_locations[h]  # Both games happen at home team's location

        logs[h].append(home_entry)
        logs[a].append(away_entry)

    for team in logs:
        logs[team].sort(key=lambda g: (g["date"], g.get("game_id", 0)))
    return logs
