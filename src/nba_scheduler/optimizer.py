from __future__ import annotations

import random
import time
from collections import defaultdict

import pandas as pd

from .constraints import validate_schedule
from .metrics import compute_b2b_counts, compute_rest_equity_index, compute_team_miles


def _score(schedule: list[dict], team_locations: dict[str, tuple[float, float]]) -> tuple[float, float, float]:
    rest = compute_rest_equity_index(schedule, team_locations)
    miles = compute_team_miles(schedule, team_locations)
    b2b = compute_b2b_counts(schedule, team_locations)

    rest_score = rest["stddev_net_rest"] * 1000.0 + rest["max_gap"] * 100.0
    miles_score = sum(miles.values())
    b2b_score = float(sum(v["b2b_count"] for v in b2b.values()))

    return (rest_score, miles_score, b2b_score)


def _lex_better(a: tuple[float, float, float], b: tuple[float, float, float]) -> bool:
    return a < b


def generate_baseline_schedule(schedule: list[dict]) -> list[dict]:
    return [dict(r) for r in schedule]


def _build_team_dates(schedule: list[dict]) -> dict[str, set[str]]:
    d: dict[str, set[str]] = defaultdict(set)
    for row in schedule:
        d[row["home_team"]].add(row["date"])
        d[row["away_team"]].add(row["date"])
    return d


def _teams_of(row: dict) -> tuple[str, str]:
    return row["home_team"], row["away_team"]


def _can_swap(i: int, j: int, schedule: list[dict], team_dates: dict[str, set[str]]) -> bool:
    g1 = schedule[i]
    g2 = schedule[j]
    t1 = set(_teams_of(g1))
    t2 = set(_teams_of(g2))
    if t1 & t2:
        return False

    d1 = g1["date"]
    d2 = g2["date"]

    for team in t1:
        if d2 in team_dates[team]:
            return False
    for team in t2:
        if d1 in team_dates[team]:
            return False

    return True


def _apply_swap(i: int, j: int, schedule: list[dict], team_dates: dict[str, set[str]]) -> None:
    g1 = schedule[i]
    g2 = schedule[j]
    d1 = g1["date"]
    d2 = g2["date"]

    for team in _teams_of(g1):
        team_dates[team].remove(d1)
        team_dates[team].add(d2)
    for team in _teams_of(g2):
        team_dates[team].remove(d2)
        team_dates[team].add(d1)

    g1["date"], g2["date"] = d2, d1


def optimize_schedule_local_search(
    schedule: list[dict] | pd.DataFrame,
    team_locations: dict[str, tuple[float, float]],
    runtime_seconds: int = 20,
    random_seed: int = 42,
) -> dict:
    """
    Optimize schedule using local search (date swapping).

    Args:
        schedule: Schedule as list[dict] or DataFrame
        team_locations: Team ID -> (lat, lon) mapping
        runtime_seconds: How long to run optimization
        random_seed: Random seed for reproducibility

    Returns:
        Dict with best_schedule, baseline_score, best_score, attempted_swaps, etc.
    """
    rng = random.Random(random_seed)

    # Convert DataFrame to list[dict] if needed
    if isinstance(schedule, pd.DataFrame):
        working = schedule.to_dict("records")
        # Convert datetime to string
        for r in working:
            if "date" in r and hasattr(r["date"], "strftime"):
                r["date"] = r["date"].strftime("%Y-%m-%d")
    else:
        working = [dict(r) for r in schedule]

    team_dates = _build_team_dates(working)

    best = [dict(r) for r in working]
    baseline_score = _score(best, team_locations)
    best_score = baseline_score

    accepted = 0
    attempted = 0

    start = time.time()
    n = len(working)

    while time.time() - start < runtime_seconds:
        i = rng.randrange(n)
        j = rng.randrange(n)
        if i == j:
            continue
        attempted += 1

        if not _can_swap(i, j, working, team_dates):
            continue

        _apply_swap(i, j, working, team_dates)
        cur_score = _score(working, team_locations)

        if _lex_better(cur_score, best_score):
            best_score = cur_score
            best = [dict(r) for r in working]
            accepted += 1
        else:
            # revert
            _apply_swap(i, j, working, team_dates)

    assert validate_schedule(best)["ok"]
    return {
        "best_schedule": best,
        "baseline_score": baseline_score,
        "best_score": best_score,
        "attempted_swaps": attempted,
        "accepted_swaps": accepted,
        "elapsed_seconds": time.time() - start,
    }
