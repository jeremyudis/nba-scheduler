import pandas as pd
from nba_scheduler.constraints import validate_schedule
from nba_scheduler.data import load_arena_locations
from nba_scheduler.ingest import load_schedule
from nba_scheduler.optimizer import optimize_schedule_local_search


def test_optimizer_non_regression_on_objective():
    schedule = load_schedule("2025-26")
    locations = load_arena_locations()

    # Verify schedule is a DataFrame
    assert isinstance(schedule, pd.DataFrame)
    assert schedule.shape[0] == 1230

    result = optimize_schedule_local_search(
        schedule,
        locations,
        runtime_seconds=1,
        random_seed=123,
    )

    # Note: optimizer returns list[dict] for performance (works internally with mutable dicts)
    # even when given a DataFrame input
    assert isinstance(result["best_schedule"], list)
    assert len(result["best_schedule"]) == 1230
    assert all(isinstance(g, dict) for g in result["best_schedule"])
    assert validate_schedule(result["best_schedule"])["ok"]
    assert result["best_score"] <= result["baseline_score"]
    assert result["elapsed_seconds"] >= 0
