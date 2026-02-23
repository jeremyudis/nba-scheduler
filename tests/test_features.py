"""Tests for features.py"""

from nba_scheduler.features import annotate_game_rest_advantage


def test_annotate_game_rest_advantage():
    """
    Test rest day calculation with a 3-game synthetic schedule.

    Note: annotate_game_rest_advantage still accepts list[dict] for compatibility.
    The unified team_game_log function in features.py handles both list[dict]
    and DataFrame inputs.
    """
    # Create a synthetic schedule with 3 games
    # Game 1: 2024-01-01, LAL vs BOS (both teams' first game, default 2 rest days)
    # Game 2: 2024-01-03, BOS vs MIA (BOS had 1 rest day, MIA first game gets 2)
    # Game 3: 2024-01-05, LAL vs BOS (LAL had 3 rest days, BOS had 1 rest day)
    schedule = [
        {
            "game_id": 1,
            "date": "2024-01-01",
            "home_team": "LAL",
            "away_team": "BOS",
        },
        {
            "game_id": 2,
            "date": "2024-01-03",
            "home_team": "BOS",
            "away_team": "MIA",
        },
        {
            "game_id": 3,
            "date": "2024-01-05",
            "home_team": "LAL",
            "away_team": "BOS",
        },
    ]

    result = annotate_game_rest_advantage(schedule)

    # Game 1: Both teams first game, default to 2 rest days
    assert result[0]["home_rest_days_calc"] == 2
    assert result[0]["away_rest_days_calc"] == 2
    assert result[0]["rest_advantage_home"] == 0

    # Game 2: BOS played on 2024-01-01, now playing on 2024-01-03
    # Days between: 2, minus 1 = 1 rest day
    # MIA first game, default to 2 rest days
    assert result[1]["home_rest_days_calc"] == 1
    assert result[1]["away_rest_days_calc"] == 2
    assert result[1]["rest_advantage_home"] == -1

    # Game 3: LAL last played on 2024-01-01, now playing on 2024-01-05
    # Days between: 4, minus 1 = 3 rest days
    # BOS last played on 2024-01-03, now playing on 2024-01-05
    # Days between: 2, minus 1 = 1 rest day
    assert result[2]["home_rest_days_calc"] == 3
    assert result[2]["away_rest_days_calc"] == 1
    assert result[2]["rest_advantage_home"] == 2

    # Verify original data is preserved
    assert result[0]["game_id"] == 1
    assert result[1]["game_id"] == 2
    assert result[2]["game_id"] == 3
