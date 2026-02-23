"""
Tests for performance.py

Note: The statistical functions (pearson_correlation, spearman_correlation,
run_controlled_regression) still accept list[dict] inputs for flexibility,
though they now use scipy/numpy internally for calculations.
"""

import pytest
from nba_scheduler.performance import (
    pearson_correlation,
    spearman_correlation,
    run_controlled_regression,
)


def test_pearson_correlation():
    """Test Pearson correlation with known inputs."""
    # Perfect positive correlation
    xs = [1.0, 2.0, 3.0, 4.0, 5.0]
    ys = [2.0, 4.0, 6.0, 8.0, 10.0]
    r = pearson_correlation(xs, ys)
    assert abs(r - 1.0) < 1e-6

    # Perfect negative correlation
    xs = [1.0, 2.0, 3.0, 4.0, 5.0]
    ys = [10.0, 8.0, 6.0, 4.0, 2.0]
    r = pearson_correlation(xs, ys)
    assert abs(r - (-1.0)) < 1e-6

    # No correlation
    xs = [1.0, 2.0, 3.0, 4.0, 5.0]
    ys = [5.0, 5.0, 5.0, 5.0, 5.0]
    r = pearson_correlation(xs, ys)
    assert r == 0.0

    # Edge case: mismatched lengths
    xs = [1.0, 2.0, 3.0]
    ys = [1.0, 2.0]
    r = pearson_correlation(xs, ys)
    assert r == 0.0

    # Edge case: too few points
    xs = [1.0]
    ys = [1.0]
    r = pearson_correlation(xs, ys)
    assert r == 0.0


def test_spearman_correlation():
    """Test Spearman correlation with known inputs."""
    # Perfect positive rank correlation
    xs = [1.0, 2.0, 3.0, 4.0, 5.0]
    ys = [2.0, 4.0, 6.0, 8.0, 10.0]
    r = spearman_correlation(xs, ys)
    assert abs(r - 1.0) < 1e-6

    # Perfect negative rank correlation
    xs = [1.0, 2.0, 3.0, 4.0, 5.0]
    ys = [10.0, 8.0, 6.0, 4.0, 2.0]
    r = spearman_correlation(xs, ys)
    assert abs(r - (-1.0)) < 1e-6

    # Monotonic but non-linear relationship
    xs = [1.0, 2.0, 3.0, 4.0, 5.0]
    ys = [1.0, 4.0, 9.0, 16.0, 25.0]
    r = spearman_correlation(xs, ys)
    assert abs(r - 1.0) < 1e-6

    # Edge case: mismatched lengths
    xs = [1.0, 2.0, 3.0]
    ys = [1.0, 2.0]
    r = spearman_correlation(xs, ys)
    assert r == 0.0


def test_run_controlled_regression():
    """Test regression with synthetic data and known relationship."""
    # Create synthetic data with 3 seasons for 6 teams (18 total rows)
    # More data points than parameters ensures invertible matrix
    team_metrics = []
    seasons = ["2021-22", "2022-23", "2023-24"]
    for season_idx, season_str in enumerate(seasons):
        for i in range(6):
            # Create varied data with some randomness-like pattern
            rest_adv = float(i % 3) - 1.0 + (season_idx * 0.4)
            b2b = 12.0 + (i % 4) * 1.2 + season_idx * 0.8
            miles = 45000.0 + (i % 5) * 2000.0 + season_idx * 1500.0
            # win_pct influenced by rest_adv
            win_pct = 0.48 + 0.015 * rest_adv + (i * 0.01)
            team_metrics.append(
                {
                    "team_id": f"TEAM{i}",
                    "season": season_str,
                    "win_pct": win_pct,
                    "rest_adv_per_game": rest_adv,
                    "b2b_count": b2b,
                    "total_miles": miles,
                    "games_played": 82,
                }
            )

    # Create conference map with mix of East and West teams
    conf_map = {f"TEAM{i}": (("West" if i < 3 else "East"), "Division") for i in range(6)}

    result = run_controlled_regression(team_metrics, conf_map)

    # Check structure of result
    assert "coefficients" in result
    assert "r2" in result
    assert "n_obs" in result
    assert "dof" in result

    # Verify coefficients list has expected terms
    assert len(result["coefficients"]) > 0
    coef_dict = {c["term"]: c for c in result["coefficients"]}
    assert "intercept" in coef_dict
    assert "rest_adv_per_game" in coef_dict
    assert "b2b_count" in coef_dict
    assert "total_miles_k" in coef_dict
    assert "prior_win_pct" in coef_dict
    assert "west_dummy" in coef_dict

    # Verify number of observations
    assert result["n_obs"] == 18

    # Check that R² is computed (should be reasonable for synthetic data)
    # Since we have a linear relationship with some noise from other variables,
    # R² should be between 0 and 1
    assert 0.0 <= result["r2"] <= 1.0

    # Check that coefficients have required fields
    for coef in result["coefficients"]:
        assert "term" in coef
        assert "coef" in coef
        assert "std_err" in coef
        assert "t_stat" in coef
        assert "p_value_approx" in coef
        # std_err should be non-negative
        assert coef["std_err"] >= 0.0
        # p_value should be between 0 and 1
        assert 0.0 <= coef["p_value_approx"] <= 1.0


def test_run_controlled_regression_multi_season():
    """Test regression with multiple seasons to verify season dummies."""
    # Create data for three seasons with enough teams
    team_metrics = []
    seasons = ["2021-22", "2022-23", "2023-24"]
    for season_idx, season_str in enumerate(seasons):
        for i in range(6):
            # Add variation across teams and seasons
            rest_adv = float(i % 3) - 1.0 + season_idx * 0.3
            b2b = 12.0 + (i % 4) * 1.0 + season_idx * 0.7
            miles = 46000.0 + (i % 5) * 1800.0 + season_idx * 1200.0
            win_pct = 0.49 + 0.012 * rest_adv + (i * 0.008)
            team_metrics.append(
                {
                    "team_id": f"TEAM{i}",
                    "season": season_str,
                    "win_pct": win_pct,
                    "rest_adv_per_game": rest_adv,
                    "b2b_count": b2b,
                    "total_miles": miles,
                    "games_played": 82,
                }
            )

    # Mix of East and West teams
    conf_map = {f"TEAM{i}": (("West" if i < 3 else "East"), "Division") for i in range(6)}

    result = run_controlled_regression(team_metrics, conf_map)

    # Verify season dummies are included (base season excluded)
    coef_dict = {c["term"]: c for c in result["coefficients"]}
    # Should have season dummies for all but the base season (2021-22)
    assert "season_2022-23" in coef_dict or "season_2023-24" in coef_dict

    # Verify we have data from all three seasons
    assert result["n_obs"] == 18
