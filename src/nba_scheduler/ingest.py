from __future__ import annotations

from pathlib import Path

import pandas as pd

from .constants import INCLUDED_SEASONS
from .data import repo_root
from .real_data import generate_all_real_data


def ensure_data_files() -> None:
    generate_all_real_data(force=False)


def schedule_path(season: str) -> Path:
    return repo_root() / "data" / "raw" / f"schedule_{season}.csv"


def load_schedule(season: str) -> pd.DataFrame:
    """
    Load a single season's schedule as a pandas DataFrame.

    Returns DataFrame with proper column types:
    - date: datetime64
    - integer columns: int64
    - text columns: object (str)
    """
    ensure_data_files()
    path = schedule_path(season)
    if not path.exists():
        raise FileNotFoundError(f"Schedule not found for season {season}: {path}")

    df = pd.read_csv(path)

    # Convert date column to datetime
    df["date"] = pd.to_datetime(df["date"])

    # Ensure integer columns are int (handle missing values)
    int_cols = [
        "is_cup_era",
        "is_cup_window",
        "is_cup_night",
        "is_post_cup_add_on",
        "home_rest_days",
        "away_rest_days",
        "is_played",
        "home_win",
    ]
    for col in int_cols:
        if col in df.columns:
            df[col] = df[col].fillna(1 if col == "is_played" else 0).astype(int)

    # Points columns can be nullable integers
    for col in ["home_points", "away_points"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    return df


def load_all_schedules(seasons: list[str] | None = None) -> pd.DataFrame:
    """
    Load multiple seasons' schedules as a single concatenated DataFrame.

    Args:
        seasons: List of season strings (e.g., ["2023-24", "2024-25"]).
                 If None, uses INCLUDED_SEASONS.

    Returns:
        DataFrame with all seasons concatenated, maintaining consistent types.
    """
    use = seasons or INCLUDED_SEASONS
    dfs = [load_schedule(season) for season in use]
    return pd.concat(dfs, ignore_index=True)


def df_to_records(df: pd.DataFrame) -> list[dict]:
    """
    Convert DataFrame to list[dict] for backward compatibility.

    Handles datetime conversion to ISO format strings.
    """
    records = df.to_dict("records")
    # Convert datetime objects to ISO format strings
    for record in records:
        if "date" in record and hasattr(record["date"], "strftime"):
            record["date"] = record["date"].strftime("%Y-%m-%d")
    return records
