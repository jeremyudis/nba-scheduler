from __future__ import annotations

import csv
from pathlib import Path

from .metrics import compute_league_summary


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return

    cols = list(rows[0].keys())
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for row in rows:
            w.writerow(row)


def build_fairness_report(before_metrics: list[dict], after_metrics: list[dict]) -> dict:
    before = compute_league_summary(before_metrics)
    after = compute_league_summary(after_metrics)

    deltas = {}
    for k in (
        "mean_miles",
        "mean_b2b",
        "mean_travel_heavy_b2b",
        "mean_rest_disadv_games",
        "rest_stddev",
        "rest_max_gap",
    ):
        deltas[f"delta_{k}"] = after.get(k, 0.0) - before.get(k, 0.0)

    return {
        "before": before,
        "after": after,
        "deltas": deltas,
    }
