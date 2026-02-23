from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from .teams import TEAM_DATA


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    return repo_root() / "data"


def load_teams() -> list[dict]:
    path = data_dir() / "external" / "teams.csv"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["team_id", "team_name", "conference", "division", "lat", "lon"])
            for row in TEAM_DATA:
                writer.writerow(row)

    teams: list[dict] = []
    with path.open() as f:
        for row in csv.DictReader(f):
            row["lat"] = float(row["lat"])
            row["lon"] = float(row["lon"])
            teams.append(row)
    return teams


def load_arena_locations() -> dict[str, tuple[float, float]]:
    return {t["team_id"]: (t["lat"], t["lon"]) for t in load_teams()}


def load_conference_division_map() -> dict[str, tuple[str, str]]:
    return {t["team_id"]: (t["conference"], t["division"]) for t in load_teams()}


def load_previous_season_standings_buckets(
    season: str, team_records: dict[tuple[str, str], float] | None = None
) -> dict[str, str]:
    """
    Return coarse standings buckets per team for the prior season.
    Buckets: top, upper_mid, lower_mid, bottom.

    If records are unavailable, bucket alphabetically in conference as a deterministic fallback.
    """
    teams = load_teams()
    conf_map = defaultdict(list)

    if team_records:
        prev_start = int(season.split("-")[0]) - 1
        prev_season = f"{prev_start}-{str(prev_start + 1)[-2:]}"
        for t in teams:
            key = (prev_season, t["team_id"])
            conf_map[t["conference"]].append((t["team_id"], team_records.get(key, 0.5)))
        for conf in conf_map:
            conf_map[conf].sort(key=lambda x: x[1], reverse=True)
    else:
        for t in teams:
            conf_map[t["conference"]].append((t["team_id"], 0.0))
        for conf in conf_map:
            conf_map[conf].sort(key=lambda x: x[0])

    buckets = {}
    for conf, rows in conf_map.items():
        for idx, (team_id, _value) in enumerate(rows):
            if idx < 4:
                bucket = "top"
            elif idx < 8:
                bucket = "upper_mid"
            elif idx < 12:
                bucket = "lower_mid"
            else:
                bucket = "bottom"
            buckets[team_id] = bucket
    return buckets
