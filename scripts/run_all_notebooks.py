#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

from run_notebook import execute_notebook


NOTEBOOKS = [
    "notebooks/00_literature_review.ipynb",
    "notebooks/01_existing_schedule_fairness_audit.ipynb",
    "notebooks/02_cup_impact_analysis.ipynb",
    "notebooks/03_rest_equity_vs_performance.ipynb",
    "notebooks/04_schedule_improvement_model.ipynb",
]


def main() -> None:
    """
    Execute all notebooks in sequence.

    Each notebook is executed in isolation with its own fresh namespace,
    preventing variable/state leakage between notebooks.
    """
    for nb in NOTEBOOKS:
        path = Path(nb)
        execute_notebook(path)
        print(f"Executed: {nb}")


if __name__ == "__main__":
    main()
