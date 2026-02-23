import pandas as pd
from nba_scheduler.data import load_arena_locations
from nba_scheduler.ingest import load_schedule
from nba_scheduler.metrics import (
    compute_b2b_counts,
    compute_rest_equity_index,
    compute_team_metrics,
    compute_team_miles,
)


def test_metric_shapes_and_basic_ranges():
    schedule = load_schedule("2023-24")
    locations = load_arena_locations()

    # Test that schedule is a DataFrame
    assert isinstance(schedule, pd.DataFrame)
    assert schedule.shape[0] == 1230  # 30 teams * 82 games / 2
    assert "date" in schedule.columns
    assert "home_team" in schedule.columns
    assert "away_team" in schedule.columns

    # Test team_metrics returns DataFrame
    team_metrics = compute_team_metrics(schedule, locations)
    assert isinstance(team_metrics, pd.DataFrame)
    assert team_metrics.shape[0] == 30
    assert "team_id" in team_metrics.columns
    assert "games" in team_metrics.columns
    assert (team_metrics["games"] == 82).all()

    miles = compute_team_miles(schedule, locations)
    assert len(miles) == 30
    assert min(miles.values()) > 0

    b2b = compute_b2b_counts(schedule, locations)
    assert len(b2b) == 30
    assert all(v["b2b_count"] >= 0 for v in b2b.values())

    rest_index = compute_rest_equity_index(schedule, locations)
    assert rest_index["stddev_net_rest"] >= 0
    assert rest_index["max_gap"] >= 0
