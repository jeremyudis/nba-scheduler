from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from nba_scheduler.data import repo_root


class FrontendDataError(RuntimeError):
    """Raised when frontend data files are missing or malformed."""


@dataclass(frozen=True)
class DatasetSpec:
    key: str
    rel_path: str
    required_columns: tuple[str, ...]


DATASET_SPECS: tuple[DatasetSpec, ...] = (
    DatasetSpec(
        key="team_metrics",
        rel_path="data/processed/team_metrics.csv",
        required_columns=(
            "season",
            "team_id",
            "games",
            "games_played",
            "win_pct",
            "total_miles",
            "b2b_count",
            "travel_heavy_b2b",
            "rest_adv_per_game",
            "rest_disadv_games",
        ),
    ),
    DatasetSpec(
        key="league_summary",
        rel_path="data/processed/league_summary.csv",
        required_columns=(
            "season",
            "teams",
            "mean_miles",
            "mean_b2b",
            "mean_travel_heavy_b2b",
            "mean_rest_disadv_games",
            "rest_stddev",
            "rest_max_gap",
        ),
    ),
    DatasetSpec(
        key="cup_impact_league",
        rel_path="artifacts/cup_impact_league.csv",
        required_columns=("metric", "pre_mean", "cup_mean", "delta", "effect_size", "n_pre", "n_cup"),
    ),
    DatasetSpec(
        key="cup_impact_team",
        rel_path="artifacts/cup_impact_team.csv",
        required_columns=("team_id", "metric", "pre_mean", "cup_mean", "delta"),
    ),
    DatasetSpec(
        key="cup_window_summary",
        rel_path="artifacts/cup_window_summary.csv",
        required_columns=(
            "pre_mean_cup_window_games",
            "cup_mean_cup_window_games",
            "delta_cup_window_games",
            "pre_mean_cup_window_rest_adv",
            "cup_mean_cup_window_rest_adv",
            "delta_cup_window_rest_adv",
        ),
    ),
    DatasetSpec(
        key="rest_vs_win_correlation",
        rel_path="artifacts/rest_vs_win_correlation.csv",
        required_columns=("pearson_rest_vs_win_pct", "spearman_rest_vs_win_pct", "n_obs"),
    ),
    DatasetSpec(
        key="rest_vs_win_regression_coeffs",
        rel_path="artifacts/rest_vs_win_regression_coeffs.csv",
        required_columns=("term", "coef", "std_err", "t_stat", "p_value_approx"),
    ),
    DatasetSpec(
        key="rest_vs_win_regression_meta",
        rel_path="artifacts/rest_vs_win_regression_meta.csv",
        required_columns=("r2", "n_obs", "dof"),
    ),
    DatasetSpec(
        key="optimization_before_metrics",
        rel_path="artifacts/optimization_before_metrics.csv",
        required_columns=("season", "team_id", "total_miles", "b2b_count", "rest_adv_per_game", "rest_disadv_games"),
    ),
    DatasetSpec(
        key="optimization_after_metrics",
        rel_path="artifacts/optimization_after_metrics.csv",
        required_columns=("season", "team_id", "total_miles", "b2b_count", "rest_adv_per_game", "rest_disadv_games"),
    ),
    DatasetSpec(
        key="optimization_deltas",
        rel_path="artifacts/optimization_deltas.csv",
        required_columns=(
            "delta_mean_miles",
            "delta_mean_b2b",
            "delta_mean_travel_heavy_b2b",
            "delta_mean_rest_disadv_games",
            "delta_rest_stddev",
            "delta_rest_max_gap",
            "attempted_swaps",
            "accepted_swaps",
            "elapsed_seconds",
        ),
    ),
    DatasetSpec(
        key="teams",
        rel_path="data/external/teams.csv",
        required_columns=("team_id", "team_name", "conference", "division", "lat", "lon"),
    ),
)


NUMERIC_COLUMNS: dict[str, tuple[str, ...]] = {
    "team_metrics": (
        "games",
        "games_played",
        "wins",
        "losses",
        "win_pct",
        "total_miles",
        "miles_per_game",
        "b2b_count",
        "travel_heavy_b2b",
        "rest_adv_total",
        "rest_adv_per_game",
        "rest_disadv_games",
        "three_in_four",
        "four_in_six",
        "longest_homestand",
        "longest_road_trip",
        "cup_window_games",
        "cup_window_rest_adv",
        "post_cup_add_on_games",
    ),
    "league_summary": (
        "teams",
        "mean_miles",
        "mean_b2b",
        "mean_travel_heavy_b2b",
        "mean_rest_disadv_games",
        "rest_stddev",
        "rest_max_gap",
    ),
    "cup_impact_league": ("pre_mean", "cup_mean", "delta", "effect_size", "n_pre", "n_cup"),
    "cup_impact_team": ("pre_mean", "cup_mean", "delta"),
    "cup_window_summary": (
        "pre_mean_cup_window_games",
        "cup_mean_cup_window_games",
        "delta_cup_window_games",
        "pre_mean_cup_window_rest_adv",
        "cup_mean_cup_window_rest_adv",
        "delta_cup_window_rest_adv",
    ),
    "rest_vs_win_correlation": ("pearson_rest_vs_win_pct", "spearman_rest_vs_win_pct", "n_obs"),
    "rest_vs_win_regression_coeffs": ("coef", "std_err", "t_stat", "p_value_approx"),
    "rest_vs_win_regression_meta": ("r2", "n_obs", "dof"),
    "optimization_before_metrics": (
        "games",
        "games_played",
        "wins",
        "losses",
        "win_pct",
        "total_miles",
        "b2b_count",
        "travel_heavy_b2b",
        "rest_adv_per_game",
        "rest_disadv_games",
    ),
    "optimization_after_metrics": (
        "games",
        "games_played",
        "wins",
        "losses",
        "win_pct",
        "total_miles",
        "b2b_count",
        "travel_heavy_b2b",
        "rest_adv_per_game",
        "rest_disadv_games",
    ),
    "optimization_deltas": (
        "delta_mean_miles",
        "delta_mean_b2b",
        "delta_mean_travel_heavy_b2b",
        "delta_mean_rest_disadv_games",
        "delta_rest_stddev",
        "delta_rest_max_gap",
        "attempted_swaps",
        "accepted_swaps",
        "elapsed_seconds",
    ),
    "teams": ("lat", "lon"),
}


def _load_csv(root: Path, spec: DatasetSpec) -> pd.DataFrame:
    path = root / spec.rel_path
    if not path.exists():
        raise FrontendDataError(
            f"Missing required data file: {path}. "
            "Run `python3 scripts/run_all_notebooks.py` to regenerate processed frontend inputs."
        )

    df = pd.read_csv(path)
    missing = sorted(set(spec.required_columns) - set(df.columns))
    if missing:
        missing_str = ", ".join(missing)
        raise FrontendDataError(f"Data file {path} is missing required columns: {missing_str}")

    for col in NUMERIC_COLUMNS.get(spec.key, ()):  # Parse numerics eagerly for charting.
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def load_all_frontend_data(root: Path | None = None) -> dict[str, pd.DataFrame]:
    """
    Load and validate all frontend datasets.

    Args:
        root: Optional repository root override (mainly for tests).

    Returns:
        Dict keyed by dataset name with validated DataFrames.
    """
    base = root or repo_root()
    return {spec.key: _load_csv(base, spec) for spec in DATASET_SPECS}
