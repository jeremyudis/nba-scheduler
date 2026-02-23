from __future__ import annotations

import datetime as dt
import math
import statistics

import numpy as np
import pandas as pd

from .features import team_game_log


def _haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate haversine distance between two points in miles.

    Scalar version for backward compatibility.
    """
    r = 3958.8
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(max(1e-12, 1 - a)))
    return r * c


def _haversine_miles_vectorized(
    lat1: np.ndarray, lon1: np.ndarray, lat2: np.ndarray, lon2: np.ndarray
) -> np.ndarray:
    """
    Vectorized haversine distance calculation in miles.

    All inputs should be numpy arrays of the same shape.
    """
    r = 3958.8
    p1 = np.radians(lat1)
    p2 = np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlambda = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlambda / 2) ** 2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(np.maximum(1e-12, 1 - a)))
    return r * c


def _build_team_logs(schedule: list[dict] | pd.DataFrame, team_locations: dict[str, tuple[float, float]]) -> dict[str, list[dict]]:
    """
    Build per-team game logs (delegates to features.team_game_log).

    Kept for backwards compatibility within this module.
    """
    return team_game_log(schedule, team_locations=team_locations)


def compute_team_miles(schedule: list[dict] | pd.DataFrame, team_locations: dict[str, tuple[float, float]]) -> dict[str, float]:
    logs = _build_team_logs(schedule, team_locations)
    miles: dict[str, float] = {}

    for team, games in logs.items():
        home_loc = team_locations[team]
        prev_loc = home_loc
        total = 0.0
        for g in games:
            loc = g["location"]
            total += _haversine_miles(prev_loc[0], prev_loc[1], loc[0], loc[1])
            prev_loc = loc
        # Return home at season end.
        total += _haversine_miles(prev_loc[0], prev_loc[1], home_loc[0], home_loc[1])
        miles[team] = total

    return miles


def compute_b2b_counts(schedule: list[dict] | pd.DataFrame, team_locations: dict[str, tuple[float, float]]) -> dict[str, dict[str, int]]:
    logs = _build_team_logs(schedule, team_locations)
    out: dict[str, dict[str, int]] = {}

    for team, games in logs.items():
        prev_loc = team_locations[team]
        b2b = 0
        travel_heavy = 0
        for g in games:
            loc = g["location"]
            leg = _haversine_miles(prev_loc[0], prev_loc[1], loc[0], loc[1])
            if g["rest_days"] == 0:
                b2b += 1
                if leg > 500:
                    travel_heavy += 1
            prev_loc = loc
        out[team] = {"b2b_count": b2b, "travel_heavy_b2b": travel_heavy}
    return out


def compute_rest_disadvantage(schedule: list[dict] | pd.DataFrame, team_locations: dict[str, tuple[float, float]]) -> dict[str, dict[str, float]]:
    logs = _build_team_logs(schedule, team_locations)
    out: dict[str, dict[str, float]] = {}
    for team, games in logs.items():
        rest_adv_total = sum(g["rest_adv"] for g in games)
        rest_disadv = sum(1 for g in games if g["rest_adv"] < 0)
        out[team] = {
            "rest_adv_total": rest_adv_total,
            "rest_adv_per_game": rest_adv_total / len(games),
            "rest_disadv_games": rest_disadv,
        }
    return out


def compute_rest_equity_index(schedule: list[dict] | pd.DataFrame, team_locations: dict[str, tuple[float, float]]) -> dict[str, float]:
    rest = compute_rest_disadvantage(schedule, team_locations)
    vals = [v["rest_adv_per_game"] for v in rest.values()]
    if not vals:
        return {"stddev_net_rest": 0.0, "max_gap": 0.0, "p90_p10_gap": 0.0}

    vals_array = np.array(vals)
    return {
        "stddev_net_rest": float(np.std(vals_array, ddof=1)),
        "max_gap": float(vals_array.max() - vals_array.min()),
        "p90_p10_gap": float(np.percentile(vals_array, 90) - np.percentile(vals_array, 10)),
    }


def _window_count(dates: list[dt.date], span_days: int, min_games: int) -> int:
    count = 0
    for i, start in enumerate(dates):
        end = start + dt.timedelta(days=span_days - 1)
        games = 1
        j = i + 1
        while j < len(dates) and dates[j] <= end:
            games += 1
            j += 1
        if games >= min_games:
            count += 1
    return count


def _longest_streak(values: list[int], target: int) -> int:
    best = 0
    cur = 0
    for v in values:
        if v == target:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def compute_team_metrics(schedule: list[dict] | pd.DataFrame, team_locations: dict[str, tuple[float, float]]) -> pd.DataFrame:
    logs = _build_team_logs(schedule, team_locations)
    miles = compute_team_miles(schedule, team_locations)
    b2b = compute_b2b_counts(schedule, team_locations)
    rest = compute_rest_disadvantage(schedule, team_locations)

    # Get season from DataFrame or list
    if isinstance(schedule, pd.DataFrame):
        season = schedule["season"].iloc[0] if not schedule.empty else "unknown"
    else:
        season = schedule[0]["season"] if schedule else "unknown"
    rows: list[dict] = []

    for team, games in sorted(logs.items()):
        dates = [g["date"] for g in games]
        played_games = [g for g in games if g["is_played"]]
        wins = sum(g["team_win"] for g in played_games)
        games_played = len(played_games)
        cup_window_games = sum(g["cup_window"] for g in games)
        cup_window_rest_adv = sum(g["rest_adv"] for g in games if g["cup_window"])
        post_cup_add_on_games = sum(g["post_cup_add_on"] for g in games)

        home_away_flags = [g["is_home"] for g in games]

        row = {
            "season": season,
            "team_id": team,
            "games": len(games),
            "games_played": games_played,
            "wins": wins,
            "losses": max(0, games_played - wins),
            "win_pct": (wins / games_played) if games_played else 0.0,
            "total_miles": miles[team],
            "miles_per_game": miles[team] / len(games),
            "b2b_count": b2b[team]["b2b_count"],
            "travel_heavy_b2b": b2b[team]["travel_heavy_b2b"],
            "rest_adv_total": rest[team]["rest_adv_total"],
            "rest_adv_per_game": rest[team]["rest_adv_per_game"],
            "rest_disadv_games": rest[team]["rest_disadv_games"],
            "three_in_four": _window_count(dates, 4, 3),
            "four_in_six": _window_count(dates, 6, 4),
            "longest_homestand": _longest_streak(home_away_flags, 1),
            "longest_road_trip": _longest_streak(home_away_flags, 0),
            "cup_window_games": cup_window_games,
            "cup_window_rest_adv": cup_window_rest_adv,
            "post_cup_add_on_games": post_cup_add_on_games,
        }
        rows.append(row)

    return pd.DataFrame(rows)


def compute_league_summary(team_metrics: pd.DataFrame | list[dict]) -> dict[str, float]:
    """
    Compute league-wide summary statistics from team metrics.

    Args:
        team_metrics: DataFrame or list[dict] with team-level metrics

    Returns:
        Dict with league-wide aggregations
    """
    # Convert list[dict] to DataFrame if needed
    if isinstance(team_metrics, list):
        if not team_metrics:
            return {}
        df = pd.DataFrame(team_metrics)
    else:
        if team_metrics.empty:
            return {}
        df = team_metrics

    return {
        "season": df["season"].iloc[0],
        "teams": len(df),
        "mean_miles": float(df["total_miles"].mean()),
        "mean_b2b": float(df["b2b_count"].mean()),
        "mean_travel_heavy_b2b": float(df["travel_heavy_b2b"].mean()),
        "mean_rest_disadv_games": float(df["rest_disadv_games"].mean()),
        "rest_stddev": float(df["rest_adv_per_game"].std(ddof=1)),
        "rest_max_gap": float(df["rest_adv_per_game"].max() - df["rest_adv_per_game"].min()),
    }
