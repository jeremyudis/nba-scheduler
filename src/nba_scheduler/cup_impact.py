from __future__ import annotations

import pandas as pd


def _season_start(season: str) -> int:
    return int(season.split("-")[0])


def is_cup_era(season: str) -> bool:
    return _season_start(season) >= 2023


def split_pre_and_cup(team_metrics: pd.DataFrame | list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split team metrics into pre-Cup and Cup era periods.

    Args:
        team_metrics: DataFrame or list[dict] with team metrics

    Returns:
        Tuple of (pre_cup_df, cup_df)
    """
    # Convert to DataFrame if needed
    if isinstance(team_metrics, list):
        df = pd.DataFrame(team_metrics)
    else:
        df = team_metrics

    # Add is_cup_era column
    df = df.copy()
    df["is_cup_era"] = df["season"].apply(is_cup_era)

    pre = df[~df["is_cup_era"]].drop(columns=["is_cup_era"])
    cup = df[df["is_cup_era"]].drop(columns=["is_cup_era"])

    return pre, cup


def compute_cup_impact(team_metrics: pd.DataFrame | list[dict], metric: str) -> dict:
    """
    Compute impact of Cup era on a specific metric.

    Args:
        team_metrics: DataFrame or list[dict] with team metrics
        metric: Name of metric column to analyze

    Returns:
        Dict with pre_mean, cup_mean, delta, effect_size, etc.
    """
    pre, cup = split_pre_and_cup(team_metrics)

    pre_mean = float(pre[metric].mean()) if len(pre) > 0 else 0.0
    cup_mean = float(cup[metric].mean()) if len(cup) > 0 else 0.0
    delta = cup_mean - pre_mean

    pre_std = float(pre[metric].std(ddof=1)) if len(pre) > 1 else 0.0
    cup_std = float(cup[metric].std(ddof=1)) if len(cup) > 1 else 0.0
    pooled = (pre_std + cup_std) / 2.0
    effect_size = delta / pooled if pooled else 0.0

    return {
        "metric": metric,
        "pre_mean": pre_mean,
        "cup_mean": cup_mean,
        "delta": delta,
        "effect_size": effect_size,
        "n_pre": len(pre),
        "n_cup": len(cup),
    }


def team_level_cup_delta(team_metrics: pd.DataFrame | list[dict], metric: str) -> pd.DataFrame:
    """
    Compute team-level Cup era deltas for a specific metric.

    Args:
        team_metrics: DataFrame or list[dict] with team metrics
        metric: Name of metric column to analyze

    Returns:
        DataFrame with columns: team_id, metric, pre_mean, cup_mean, delta
        Sorted by delta descending
    """
    pre, cup = split_pre_and_cup(team_metrics)

    # Compute means per team for each era
    pre_means = pre.groupby("team_id")[metric].mean().rename("pre_mean")
    cup_means = cup.groupby("team_id")[metric].mean().rename("cup_mean")

    # Merge and fill missing values with 0
    result = pd.DataFrame({"pre_mean": pre_means, "cup_mean": cup_means}).fillna(0.0)
    result["delta"] = result["cup_mean"] - result["pre_mean"]
    result["metric"] = metric
    result = result.reset_index()

    # Sort by delta descending
    result = result.sort_values("delta", ascending=False)

    return result[["team_id", "metric", "pre_mean", "cup_mean", "delta"]]


def build_cup_impact_report(
    team_metrics: pd.DataFrame | list[dict], metrics: list[str]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Build full Cup impact report with league and team-level analysis.

    Args:
        team_metrics: DataFrame or list[dict] with team metrics
        metrics: List of metric names to analyze

    Returns:
        Tuple of (league_df, team_df)
    """
    league_rows = [compute_cup_impact(team_metrics, m) for m in metrics]
    league_df = pd.DataFrame(league_rows)

    team_dfs = [team_level_cup_delta(team_metrics, m) for m in metrics]
    team_df = pd.concat(team_dfs, ignore_index=True)

    return league_df, team_df


def cup_window_summary(team_metrics: pd.DataFrame | list[dict]) -> dict:
    """
    Compute summary statistics for Cup window games and rest advantage.

    Args:
        team_metrics: DataFrame or list[dict] with team metrics

    Returns:
        Dict with pre/cup means and deltas for cup_window_games and cup_window_rest_adv
    """
    pre, cup = split_pre_and_cup(team_metrics)

    pre_games_mean = float(pre["cup_window_games"].mean()) if len(pre) > 0 else 0.0
    cup_games_mean = float(cup["cup_window_games"].mean()) if len(cup) > 0 else 0.0

    pre_rest_mean = float(pre["cup_window_rest_adv"].mean()) if len(pre) > 0 else 0.0
    cup_rest_mean = float(cup["cup_window_rest_adv"].mean()) if len(cup) > 0 else 0.0

    return {
        "pre_mean_cup_window_games": pre_games_mean,
        "cup_mean_cup_window_games": cup_games_mean,
        "delta_cup_window_games": cup_games_mean - pre_games_mean,
        "pre_mean_cup_window_rest_adv": pre_rest_mean,
        "cup_mean_cup_window_rest_adv": cup_rest_mean,
        "delta_cup_window_rest_adv": cup_rest_mean - pre_rest_mean,
    }
