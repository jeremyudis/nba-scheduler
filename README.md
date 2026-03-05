# NBA Scheduler Research

This repository contains a reproducible workflow for:
- auditing schedule fairness metrics,
- comparing pre-Cup vs Cup-era fairness,
- analyzing rest equity vs team performance,
- testing schedule improvements with a local-search optimizer.

## Installation

Install the package and its dependencies:

```bash
pip install -e .
```

Or install dependencies manually:

```bash
pip install pandas numpy scipy
```

## Key constraints
- Excludes COVID-skewed seasons: `2019-20`, `2020-21`.
- Pulls real NBA schedules from ESPN public scoreboard APIs.
- Notebooks are executable via a built-in runner.

## Fetch real schedule data

```bash
PYTHONPATH=src python3 scripts/fetch_real_data.py
```

## Run notebooks

```bash
python3 scripts/run_all_notebooks.py
```

## Run tests

```bash
python3 -m pytest
```

## Run frontend visual desk

Install web dependencies:

```bash
python3 -m pip install -e ".[web]"
```

Launch Streamlit app:

```bash
PYTHONPATH=src streamlit run src/nba_scheduler/frontend/app.py
```

## Data layout
- `data/external/teams.csv`: team metadata and coordinates.
- `data/raw/schedule_<season>.csv`: game-level schedules and outcomes.
- `data/processed/team_metrics.csv`: derived team-season fairness metrics.
- `artifacts/`: exported result tables from notebook runs.
