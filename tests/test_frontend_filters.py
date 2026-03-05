from __future__ import annotations

import pandas as pd

from nba_scheduler.frontend.filters import (
    FilterState,
    filter_rest_performance_data,
    filter_team_metrics,
    metric_label,
    metric_options,
)


def _sample_team_metrics() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "season": "2023-24",
                "team_id": "ATL",
                "games_played": 82,
                "win_pct": 0.50,
                "rest_adv_per_game": 0.10,
                "rest_disadv_games": 18,
                "b2b_count": 12,
                "travel_heavy_b2b": 5,
                "total_miles": 42000,
            },
            {
                "season": "2023-24",
                "team_id": "BOS",
                "games_played": 80,
                "win_pct": 0.60,
                "rest_adv_per_game": 0.05,
                "rest_disadv_games": 16,
                "b2b_count": 11,
                "travel_heavy_b2b": 4,
                "total_miles": 39000,
            },
            {
                "season": "2024-25",
                "team_id": "ATL",
                "games_played": 82,
                "win_pct": 0.56,
                "rest_adv_per_game": 0.12,
                "rest_disadv_games": 17,
                "b2b_count": 10,
                "travel_heavy_b2b": 4,
                "total_miles": 41000,
            },
            {
                "season": "2024-25",
                "team_id": "LAL",
                "games_played": 82,
                "win_pct": 0.58,
                "rest_adv_per_game": -0.03,
                "rest_disadv_games": 20,
                "b2b_count": 13,
                "travel_heavy_b2b": 7,
                "total_miles": 46000,
            },
        ]
    )


def _sample_teams() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"team_id": "ATL", "team_name": "Atlanta Hawks", "conference": "East", "division": "Southeast"},
            {"team_id": "BOS", "team_name": "Boston Celtics", "conference": "East", "division": "Atlantic"},
            {"team_id": "LAL", "team_name": "Los Angeles Lakers", "conference": "West", "division": "Pacific"},
        ]
    )


def _state(**overrides) -> FilterState:
    base = {
        "seasons": ["2024-25"],
        "conference": "All",
        "teams": [],
        "metric": "rest_adv_per_game",
        "top_n": 10,
        "sort_mode": "Most Worsened",
        "show_trendline": True,
        "include_incomplete_seasons": False,
        "story_mode": "League Pulse",
    }
    base.update(overrides)
    return FilterState(**base)


def test_filter_team_metrics_by_season_conference_and_team() -> None:
    team_metrics = _sample_team_metrics()
    teams = _sample_teams()
    state = _state(seasons=["2024-25"], conference="East", teams=["ATL"])

    filtered = filter_team_metrics(team_metrics, teams, state)

    assert len(filtered) == 1
    assert filtered.iloc[0]["team_id"] == "ATL"
    assert filtered.iloc[0]["season"] == "2024-25"
    assert filtered.iloc[0]["conference"] == "East"


def test_metric_options_and_labels_include_expected_metrics() -> None:
    options = metric_options()
    assert "rest_adv_per_game" in options
    assert "rest_disadv_games" in options
    assert metric_label("rest_adv_per_game") == "Rest Advantage / Game"


def test_filter_team_metrics_empty_result_returns_empty_dataframe() -> None:
    team_metrics = _sample_team_metrics()
    teams = _sample_teams()
    state = _state(seasons=["2018-19"], conference="West", teams=["BOS"])

    filtered = filter_team_metrics(team_metrics, teams, state)

    assert filtered.empty


def test_filter_rest_performance_excludes_incomplete_seasons_by_default() -> None:
    team_metrics = _sample_team_metrics()
    teams = _sample_teams()

    strict_state = _state(seasons=["2023-24"], include_incomplete_seasons=False)
    strict_df = filter_rest_performance_data(team_metrics, teams, strict_state)
    assert sorted(strict_df["team_id"].tolist()) == ["ATL"]

    permissive_state = _state(seasons=["2023-24"], include_incomplete_seasons=True)
    permissive_df = filter_rest_performance_data(team_metrics, teams, permissive_state)
    assert sorted(permissive_df["team_id"].tolist()) == ["ATL", "BOS"]
