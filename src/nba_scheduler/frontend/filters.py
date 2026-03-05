from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


METRIC_LABELS: dict[str, str] = {
    "rest_adv_per_game": "Rest Advantage / Game",
    "rest_disadv_games": "Rest Disadvantage Games",
    "b2b_count": "Back-to-Back Games",
    "travel_heavy_b2b": "Travel-Heavy B2B",
    "total_miles": "Total Travel Miles",
}

SORT_MODES = ["Most Worsened", "Most Improved", "Absolute Impact"]
STORY_MODES = ["League Pulse", "Cup Pressure", "Optimization Lens"]


@dataclass(frozen=True)
class FilterState:
    seasons: list[str]
    conference: str
    teams: list[str]
    metric: str
    top_n: int
    sort_mode: str
    show_trendline: bool
    include_incomplete_seasons: bool
    story_mode: str


def metric_options() -> list[str]:
    return list(METRIC_LABELS.keys())


def metric_label(metric: str) -> str:
    return METRIC_LABELS.get(metric, metric)


def available_teams(
    team_metrics: pd.DataFrame,
    teams: pd.DataFrame,
    seasons: list[str] | None = None,
    conference: str = "All",
) -> list[str]:
    merged = team_metrics[["season", "team_id"]].merge(
        teams[["team_id", "conference"]],
        on="team_id",
        how="left",
    )
    if seasons:
        merged = merged[merged["season"].isin(seasons)]
    if conference != "All":
        merged = merged[merged["conference"] == conference]
    return sorted(merged["team_id"].dropna().unique().tolist())


def filter_team_metrics(team_metrics: pd.DataFrame, teams: pd.DataFrame, state: FilterState) -> pd.DataFrame:
    df = team_metrics.copy()
    if state.seasons:
        df = df[df["season"].isin(state.seasons)]

    df = df.merge(teams[["team_id", "team_name", "conference", "division"]], on="team_id", how="left")

    if state.conference != "All":
        df = df[df["conference"] == state.conference]
    if state.teams:
        df = df[df["team_id"].isin(state.teams)]

    return df


def filter_rest_performance_data(team_metrics: pd.DataFrame, teams: pd.DataFrame, state: FilterState) -> pd.DataFrame:
    df = filter_team_metrics(team_metrics, teams, state)
    if not state.include_incomplete_seasons and "games_played" in df.columns:
        df = df[df["games_played"] >= 82]
    return df


def sort_cup_deltas(cup_team: pd.DataFrame, sort_mode: str) -> pd.DataFrame:
    if sort_mode == "Most Improved":
        return cup_team.sort_values("delta", ascending=True)
    if sort_mode == "Absolute Impact":
        return cup_team.assign(abs_delta=cup_team["delta"].abs()).sort_values("abs_delta", ascending=False).drop(columns=["abs_delta"])
    return cup_team.sort_values("delta", ascending=False)
