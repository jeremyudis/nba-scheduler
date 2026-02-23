from __future__ import annotations

import numpy as np
import scipy.stats as stats
from collections import defaultdict


def pearson_correlation(xs: list[float], ys: list[float]) -> float:
    """
    Compute Pearson correlation coefficient using scipy.

    Args:
        xs: First variable values
        ys: Second variable values

    Returns:
        Correlation coefficient between -1 and 1, or 0 if invalid input
    """
    if len(xs) != len(ys) or len(xs) < 2:
        return 0.0

    x_arr = np.array(xs)
    y_arr = np.array(ys)

    # Check for zero variance
    if np.std(x_arr) == 0 or np.std(y_arr) == 0:
        return 0.0

    r, _ = stats.pearsonr(x_arr, y_arr)
    return float(r)


def spearman_correlation(xs: list[float], ys: list[float]) -> float:
    """
    Compute Spearman rank correlation coefficient using scipy.

    Args:
        xs: First variable values
        ys: Second variable values

    Returns:
        Rank correlation coefficient between -1 and 1, or 0 if invalid input
    """
    if len(xs) != len(ys) or len(xs) < 2:
        return 0.0

    r, _ = stats.spearmanr(xs, ys)
    return float(r)


def _season_sort_key(season: str) -> int:
    return int(season.split("-")[0])


def build_performance_rows(team_metrics: list[dict]) -> list[dict]:
    by_team: dict[str, list[dict]] = defaultdict(list)
    for row in team_metrics:
        if float(row.get("games_played", row.get("games", 0))) < 82:
            # Exclude in-progress seasons from win% modeling.
            continue
        by_team[row["team_id"]].append(row)

    out: list[dict] = []
    for team, rows in by_team.items():
        rows.sort(key=lambda r: _season_sort_key(r["season"]))
        prev_win = 0.5
        for r in rows:
            out.append(
                {
                    "team_id": team,
                    "season": r["season"],
                    "win_pct": float(r["win_pct"]),
                    "rest_adv_per_game": float(r["rest_adv_per_game"]),
                    "b2b_count": float(r["b2b_count"]),
                    "total_miles": float(r["total_miles"]),
                    "prior_win_pct": prev_win,
                }
            )
            prev_win = float(r["win_pct"])
    out.sort(key=lambda r: (r["season"], r["team_id"]))
    return out


def run_controlled_regression(team_metrics: list[dict], conf_map: dict[str, tuple[str, str]]) -> dict:
    """
    Run OLS regression to model win percentage using scipy.

    Returns regression results with same structure as before, but using
    proper t-distribution for p-values instead of normal approximation.
    """
    rows = build_performance_rows(team_metrics)
    seasons = sorted({r["season"] for r in rows}, key=_season_sort_key)
    base_season = seasons[0]
    season_dummies = [s for s in seasons if s != base_season]

    col_names = [
        "intercept",
        "rest_adv_per_game",
        "b2b_count",
        "total_miles_k",
        "prior_win_pct",
        "west_dummy",
    ] + [f"season_{s}" for s in season_dummies]

    # Build design matrix X and response vector y
    x_list = []
    y_list = []
    for r in rows:
        west = 1.0 if conf_map[r["team_id"]][0] == "West" else 0.0
        row = [
            1.0,
            r["rest_adv_per_game"],
            r["b2b_count"],
            r["total_miles"] / 1000.0,
            r["prior_win_pct"],
            west,
        ]
        for s in season_dummies:
            row.append(1.0 if r["season"] == s else 0.0)
        x_list.append(row)
        y_list.append(r["win_pct"])

    # Convert to numpy arrays
    X = np.array(x_list)
    y = np.array(y_list)

    # Compute OLS estimates using numpy
    # beta = (X'X)^-1 X'y
    XtX = X.T @ X
    Xty = X.T @ y
    beta = np.linalg.solve(XtX, Xty)

    # Compute fitted values and residuals
    yhat = X @ beta
    resid = y - yhat
    n = len(y)
    k = len(beta)
    dof = max(1, n - k)

    # Compute standard errors
    sigma2 = np.sum(resid ** 2) / dof
    XtX_inv = np.linalg.inv(XtX)
    stderr = np.sqrt(np.maximum(0.0, sigma2 * np.diag(XtX_inv)))

    # Compute t-statistics and p-values using proper t-distribution
    tstats = np.where(stderr > 0, beta / stderr, 0.0)
    pvals = 2 * (1 - stats.t.cdf(np.abs(tstats), dof))

    # Compute R-squared
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    ss_res = np.sum(resid ** 2)
    r2 = 1.0 - (ss_res / ss_tot if ss_tot > 0 else 0.0)

    # Format results
    coeff_rows = []
    for i, name in enumerate(col_names):
        coeff_rows.append(
            {
                "term": name,
                "coef": float(beta[i]),
                "std_err": float(stderr[i]),
                "t_stat": float(tstats[i]),
                "p_value_approx": float(pvals[i]),
            }
        )

    return {
        "coefficients": coeff_rows,
        "r2": float(r2),
        "n_obs": n,
        "dof": dof,
    }


def correlation_report(team_metrics: list[dict]) -> dict:
    """
    Compute correlation between rest advantage and win percentage using scipy.

    Uses scipy.stats for proper correlation calculations with p-values.
    """
    rows = build_performance_rows(team_metrics)
    x = np.array([r["rest_adv_per_game"] for r in rows])
    y = np.array([r["win_pct"] for r in rows])

    # Use scipy for correlation calculations
    if len(x) < 2:
        return {
            "pearson_rest_vs_win_pct": 0.0,
            "spearman_rest_vs_win_pct": 0.0,
            "n_obs": len(rows),
        }

    pearson_r, _ = stats.pearsonr(x, y)
    spearman_r, _ = stats.spearmanr(x, y)

    return {
        "pearson_rest_vs_win_pct": float(pearson_r),
        "spearman_rest_vs_win_pct": float(spearman_r),
        "n_obs": len(rows),
    }
