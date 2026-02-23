# Repository Guidelines

## Project Structure & Module Organization
Core Python code lives in `src/nba_scheduler/` and is organized by concern (`metrics.py`, `constraints.py`, `optimizer.py`, `ingest.py`, `real_data.py`).  
Tests are in `tests/` and mirror module behavior with focused unit/smoke coverage (for example `tests/test_metrics.py`, `tests/test_optimizer_smoke.py`).  
Data is split by lifecycle:
- `data/external/`: static reference inputs (team metadata)
- `data/raw/`: season schedule extracts (`schedule_<season>.csv`)
- `data/processed/`: derived tables
- `artifacts/`: notebook outputs and analysis exports  
Research notebooks are in `notebooks/`; automation scripts are in `scripts/`.

## Build, Test, and Development Commands
- `python3 -m pytest -q`: run all tests (configured in `pyproject.toml`).
- `PYTHONPATH=src python3 scripts/fetch_real_data.py`: fetch/refresh raw schedule data.
- `python3 scripts/run_all_notebooks.py`: execute all notebooks in order.
- `python3 scripts/run_notebook.py notebooks/01_existing_schedule_fairness_audit.ipynb`: run one notebook.
- `python3 -m pip install -e .`: editable install for local development.

## Coding Style & Naming Conventions
Use Python 3.10+ with 4-space indentation, `snake_case` for functions/variables, and descriptive module names.  
Prefer explicit type hints (existing code uses `list[dict]`, `dict[str, ...]`) and small, testable functions.  
Keep dependencies minimal (project is designed around stdlib-first workflows).  
Name new tests as `test_<behavior>.py` and test functions as `test_<expected_result>()`.

## Testing Guidelines
Use `pytest` for all checks. Add tests for new logic in metrics, constraints, ingest, and optimizer paths.  
Prefer deterministic tests: set seeds and short runtime bounds for optimizer behavior (`runtime_seconds=1`, fixed `random_seed`).  
Before opening a PR, run `python3 -m pytest -q` and re-run affected notebook/script flows if data logic changed.

## Commit & Pull Request Guidelines
Git history is not available in this workspace snapshot (`.git` missing), so follow a clear imperative style:
- Commit subject: `component: concise action` (example: `optimizer: tighten swap feasibility checks`)
- Keep commits scoped and explain *why* in the body when behavior changes.

PRs should include:
- summary of functional changes,
- linked issue/task,
- validation steps and results (tests, notebook/script runs),
- sample artifact paths when outputs change (for example `artifacts/optimization_deltas.csv`).
