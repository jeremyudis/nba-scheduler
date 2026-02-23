# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

NBA schedule fairness research toolkit. Analyzes rest equity, travel miles, back-to-backs, and In-Season Tournament (Cup) impact across NBA seasons. Includes a local-search optimizer that improves schedules by swapping game dates. Uses pandas for data processing, numpy for computations, and scipy for statistical analysis.

## Commands

```bash
# Run all tests
python3 -m pytest

# Run a single test file
python3 -m pytest tests/test_metrics.py

# Fetch/refresh real NBA schedule data from ESPN APIs
PYTHONPATH=src python3 scripts/fetch_real_data.py

# Run all notebooks in order
python3 scripts/run_all_notebooks.py

# Run a single notebook
python3 scripts/run_notebook.py notebooks/01_existing_schedule_fairness_audit.ipynb

# Editable install for local dev
python3 -m pip install -e .
```

pytest is configured in `pyproject.toml` with `pythonpath = ["src"]` and `addopts = "-q"`, so no PYTHONPATH prefix is needed for tests.

## Architecture

### Data Pipeline

`real_data.py` → `ingest.py` → `features.py` → `metrics.py` → analysis modules

1. **real_data.py**: Fetches game data from ESPN's public scoreboard API (`site.api.espn.com`). Handles deduplication to exactly 82 games per team, annotates Cup-era flags, rest days, and conference/division metadata. HTTP responses are cached in `data/raw/.http_cache/`.

2. **ingest.py**: Loads CSV schedules into pandas DataFrames. Calls `ensure_data_files()` which auto-generates missing schedule CSVs on first access — data fetching is lazy.

3. **features.py**: Annotates DataFrames with computed rest-day counts and rest advantage per game (`annotate_game_rest_advantage`). Also provides `team_game_log` for per-team game-by-game views as DataFrames.

4. **metrics.py**: Core fairness computations — travel miles (haversine), back-to-back counts, rest disadvantage, rest equity index (stddev/max-gap/p90-p10), dense-window counts (3-in-4, 4-in-6), and streak lengths. Uses pandas and numpy for efficient computation. `compute_team_metrics` is the main entry point that produces a DataFrame with one row per team.

5. **Analysis modules**:
   - `cup_impact.py`: Pre-Cup vs Cup-era comparison with effect sizes, uses pandas for group comparisons
   - `performance.py`: OLS regression using scipy.stats of win% against schedule fairness metrics, plus Pearson/Spearman correlations
   - `optimizer.py`: Local-search optimizer that swaps game dates to minimize a lexicographic objective (rest equity → total miles → B2B count)
   - `constraints.py`: Validates a schedule (82 games per team, no same-day duplicates)
   - `reporting.py`: CSV export and before/after fairness comparison using DataFrames

### Key Design Patterns

- All schedule data flows as pandas DataFrames for efficient data processing and analysis.
- Team locations come from `data.load_arena_locations()` which reads `teams.py` (hardcoded 30-team roster with lat/lon).
- Seasons `2019-20` and `2020-21` are excluded everywhere (COVID). The constant `INCLUDED_SEASONS` in `constants.py` is the canonical season list.
- Cup era starts `2023-24` per `CUP_ERA_START`.

### Notebooks

Executed via a custom lightweight runner (`scripts/run_notebook.py`) that uses `exec()` — no Jupyter kernel required. Notebooks are numbered `00`–`04` and must run in order (later notebooks depend on earlier cell state). Output artifacts go to `artifacts/`.

## Coding Conventions

- Python 3.10+, uses pandas/numpy/scipy for data processing and analysis, type hints using modern syntax
- `snake_case` throughout; test files: `test_<behavior>.py`, test functions: `test_<expected_result>()`
- DataFrames are the standard data structure for schedules and metrics throughout the codebase
- Optimizer tests use short runtimes (`runtime_seconds=1`) and fixed `random_seed` for determinism
- Commit style: `component: concise action` (e.g., `optimizer: tighten swap feasibility checks`)
