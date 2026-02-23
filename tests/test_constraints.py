import pandas as pd
from nba_scheduler.constants import INCLUDED_SEASONS
from nba_scheduler.constraints import validate_schedule
from nba_scheduler.ingest import load_schedule


def test_all_included_seasons_are_feasible():
    for season in INCLUDED_SEASONS:
        schedule = load_schedule(season)

        # Verify schedule is a DataFrame
        assert isinstance(schedule, pd.DataFrame)
        assert "date" in schedule.columns
        assert "home_team" in schedule.columns
        assert "away_team" in schedule.columns

        result = validate_schedule(schedule)
        assert result["ok"], f"{season} invalid: {result['errors'][:5]}"
        assert result["games"] == 1230
