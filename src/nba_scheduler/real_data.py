from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import time
import urllib.request
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

from .constants import INCLUDED_SEASONS
from .data import load_teams, repo_root


_ESPN_SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
_REQUEST_PAUSE_SECONDS = 0.15
_NBA_SCHEDULE_TZ = ZoneInfo("America/New_York")


def _cup_era(season: str) -> bool:
    return int(season.split("-")[0]) >= 2023


def _cup_window(season: str) -> tuple[dt.date, dt.date]:
    year = int(season.split("-")[0])
    return dt.date(year, 11, 3), dt.date(year, 12, 8)


def _is_cup_night(d: dt.date, cup_start: dt.date, cup_end: dt.date) -> bool:
    return cup_start <= d <= cup_end and d.weekday() in (1, 4)


def _season_years(season: str) -> tuple[int, int]:
    start_year = int(season.split("-")[0])
    end_year = start_year + 1
    return start_year, end_year


def _http_cache_dir() -> Path:
    p = repo_root() / "data" / "raw" / ".http_cache"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _http_get_text(url: str) -> str:
    cache_key = hashlib.sha256(url.encode("utf-8")).hexdigest()
    cache_path = _http_cache_dir() / f"{cache_key}.txt"
    if cache_path.exists():
        return cache_path.read_text()

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; nba-scheduler/0.1)",
            "Accept": "application/json, text/plain, */*",
        },
    )

    last_error: Exception | None = None
    for attempt in range(4):
        if attempt > 0:
            time.sleep((2**attempt) * 0.5)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                txt = resp.read().decode("utf-8", "ignore")
                cache_path.write_text(txt)
                time.sleep(_REQUEST_PAUSE_SECONDS)
                return txt
        except Exception as exc:  # noqa: PERF203
            last_error = exc

    raise RuntimeError(f"Failed to fetch {url}: {last_error}") from last_error


def _http_get_json(url: str) -> dict:
    return json.loads(_http_get_text(url))


def _iter_date_ranges(start: dt.date, end: dt.date, span_days: int = 7) -> list[tuple[dt.date, dt.date]]:
    ranges = []
    cur = start
    while cur <= end:
        nxt = min(end, cur + dt.timedelta(days=span_days - 1))
        ranges.append((cur, nxt))
        cur = nxt + dt.timedelta(days=1)
    return ranges


def _to_int(value: str | int | None) -> int | None:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    value = str(value).strip()
    if value == "":
        return None
    return int(value)


def _team_resolver() -> tuple[dict[str, str], set[str]]:
    name_to_id: dict[str, str] = {}
    ids: set[str] = set()
    for row in load_teams():
        name_to_id[row["team_name"]] = row["team_id"]
        ids.add(row["team_id"])

    # Common naming variants from public APIs.
    name_to_id["Los Angeles Clippers"] = "LAC"
    name_to_id["LA Clippers"] = "LAC"
    name_to_id["New Jersey Nets"] = "BKN"
    name_to_id["Charlotte Bobcats"] = "CHA"

    return name_to_id, ids


def _resolve_team_id(team: dict, name_to_id: dict[str, str], ids: set[str]) -> str:
    abbr = str(team.get("abbreviation", "")).upper()
    if abbr in ids:
        return abbr

    for key in ("displayName", "shortDisplayName", "name"):
        val = team.get(key)
        if val and val in name_to_id:
            return name_to_id[val]

    raise KeyError(f"Unknown team mapping: {team}")


def _fetch_espn_regular_games(season: str) -> list[dict]:
    start_year, end_year = _season_years(season)
    start = dt.date(start_year, 10, 1)
    end = dt.date(end_year, 4, 30)

    name_to_id, ids = _team_resolver()
    seen = set()
    games: list[dict] = []

    for s, e in _iter_date_ranges(start, end, span_days=7):
        date_param = f"{s.strftime('%Y%m%d')}-{e.strftime('%Y%m%d')}"
        url = f"{_ESPN_SCOREBOARD}?dates={date_param}"
        payload = _http_get_json(url)

        for event in payload.get("events", []):
            event_season = event.get("season", {})
            if int(event_season.get("year", 0)) != end_year:
                continue
            if int(event_season.get("type", 0)) != 2:
                # Regular season only.
                continue

            comps = event.get("competitions", [])
            if not comps:
                continue
            comp = comps[0]
            if comp.get("type", {}).get("abbreviation") != "STD":
                # Exclude cup championship/all-star/non-standard events.
                continue

            competitors = comp.get("competitors", [])
            home = next((c for c in competitors if c.get("homeAway") == "home"), None)
            away = next((c for c in competitors if c.get("homeAway") == "away"), None)
            if not home or not away:
                continue

            try:
                home_id = _resolve_team_id(home.get("team", {}), name_to_id, ids)
                away_id = _resolve_team_id(away.get("team", {}), name_to_id, ids)
            except KeyError:
                # Ignore non-franchise events (e.g., All-Star game rows in feed).
                continue

            date_text = comp.get("date") or event.get("date")
            if not date_text:
                continue
            date_utc = dt.datetime.fromisoformat(date_text.replace("Z", "+00:00"))
            date_game = date_utc.astimezone(_NBA_SCHEDULE_TZ).date()

            key = (date_game.isoformat(), away_id, home_id)
            if key in seen:
                continue
            seen.add(key)

            completed = bool(comp.get("status", {}).get("type", {}).get("completed", False))
            home_points = _to_int(home.get("score"))
            away_points = _to_int(away.get("score"))

            # For unplayed games, treat points as unknown.
            if not completed:
                home_points = None
                away_points = None

            notes = comp.get("notes") or []
            note_text = " ".join(str(n.get("headline", "")) for n in notes).lower()
            is_makeup = "makeup from" in note_text

            games.append(
                {
                    "season": season,
                    "date": date_game,
                    "away_team": away_id,
                    "home_team": home_id,
                    "away_points": away_points,
                    "home_points": home_points,
                    "is_makeup": 1 if is_makeup else 0,
                }
            )

    return games


def _dedupe_and_filter_regular(season: str, games: list[dict]) -> list[dict]:
    """
    Ensure exactly 82 games per team.
    ESPN occasionally includes non-counting outlier rows in STD feeds; when that happens,
    remove games where both teams are above 82 (prioritizing makeup-tagged rows).
    """
    games = sorted(games, key=lambda g: (g["date"], g["away_team"], g["home_team"]))
    counts: dict[str, int] = defaultdict(int)
    for g in games:
        counts[g["home_team"]] += 1
        counts[g["away_team"]] += 1

    if len(counts) != 30:
        raise ValueError(f"Expected 30 teams for {season}, got {len(counts)}")

    # Remove surplus rows while preserving 82 for every team.
    while True:
        surplus = {team: n - 82 for team, n in counts.items() if n > 82}
        if not surplus:
            break

        candidate_idx = None
        candidate_key = None

        for idx, g in enumerate(games):
            h = g["home_team"]
            a = g["away_team"]
            if surplus.get(h, 0) <= 0 or surplus.get(a, 0) <= 0:
                continue
            is_unplayed = 1 if (g.get("home_points") is None or g.get("away_points") is None) else 0
            key = (
                -is_unplayed,
                -int(g.get("is_makeup", 0)),
                -(surplus[h] + surplus[a]),
                g["date"],
                idx,
            )
            if candidate_key is None or key < candidate_key:
                candidate_key = key
                candidate_idx = idx

        if candidate_idx is None:
            break

        removed = games.pop(candidate_idx)
        counts[removed["home_team"]] -= 1
        counts[removed["away_team"]] -= 1

    bad = {team: n for team, n in counts.items() if n != 82}
    if bad:
        raise ValueError(f"Regular season extraction failed for {season}: {bad}")

    return games


def _annotate_flags_and_rest(season: str, games: list[dict], conf_div: dict[str, tuple[str, str]]) -> list[dict]:
    games.sort(key=lambda g: (g["date"], g["away_team"], g["home_team"]))
    cup_start, cup_end = _cup_window(season)

    # Approximate 80+2 annotation in Cup era: first two games per team after Dec 15.
    add_on_counts: dict[str, int] = defaultdict(int)
    for g in games:
        g["is_post_cup_add_on"] = 0

    if _cup_era(season):
        cutoff = dt.date(int(season.split("-")[0]), 12, 15)
        for g in games:
            if g["date"] <= cutoff:
                continue
            marked = False
            for team in (g["home_team"], g["away_team"]):
                if add_on_counts[team] < 2:
                    add_on_counts[team] += 1
                    marked = True
            if marked:
                g["is_post_cup_add_on"] = 1

    last_game_date: dict[str, dt.date] = {}

    for idx, g in enumerate(games, start=1):
        h = g["home_team"]
        a = g["away_team"]
        d = g["date"]

        prev_h = last_game_date.get(h)
        prev_a = last_game_date.get(a)
        g["home_rest_days"] = (d - prev_h).days - 1 if prev_h else 2
        g["away_rest_days"] = (d - prev_a).days - 1 if prev_a else 2
        last_game_date[h] = d
        last_game_date[a] = d

        h_pts = g["home_points"]
        a_pts = g["away_points"]
        g["is_played"] = 1 if (h_pts is not None and a_pts is not None) else 0
        g["home_win"] = 1 if g["is_played"] and h_pts > a_pts else (0 if g["is_played"] else -1)

        h_conf, h_div = conf_div[h]
        a_conf, a_div = conf_div[a]
        g["home_conf"] = h_conf
        g["away_conf"] = a_conf
        g["home_div"] = h_div
        g["away_div"] = a_div
        g["is_cup_era"] = 1 if _cup_era(season) else 0
        g["is_cup_window"] = 1 if (_cup_era(season) and cup_start <= d <= cup_end) else 0
        g["is_cup_night"] = 1 if (_cup_era(season) and _is_cup_night(d, cup_start, cup_end)) else 0
        g["game_id"] = f"{season.replace('-', '')}_{idx:04d}"

    return games


def fetch_real_schedule_for_season(season: str) -> list[dict]:
    conf_div = {t["team_id"]: (t["conference"], t["division"]) for t in load_teams()}
    games = _fetch_espn_regular_games(season)
    games = _dedupe_and_filter_regular(season, games)
    games = _annotate_flags_and_rest(season, games, conf_div)
    return games


def _write_schedule(path: Path, games: list[dict]) -> None:
    fields = [
        "game_id",
        "season",
        "date",
        "home_team",
        "away_team",
        "home_conf",
        "away_conf",
        "home_div",
        "away_div",
        "is_cup_era",
        "is_cup_window",
        "is_cup_night",
        "is_post_cup_add_on",
        "home_rest_days",
        "away_rest_days",
        "is_played",
        "home_win",
        "home_points",
        "away_points",
    ]

    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for g in games:
            row = dict(g)
            row["date"] = row["date"].isoformat()
            row["home_points"] = row["home_points"] if row["home_points"] is not None else ""
            row["away_points"] = row["away_points"] if row["away_points"] is not None else ""
            w.writerow({k: row[k] for k in fields})


def generate_all_real_data(force: bool = False, seasons: list[str] | None = None) -> None:
    raw_dir = repo_root() / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    use = seasons or INCLUDED_SEASONS
    for season in use:
        path = raw_dir / f"schedule_{season}.csv"
        if path.exists() and not force:
            continue
        games = fetch_real_schedule_for_season(season)
        _write_schedule(path, games)
