#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path


def md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text}


def code(text: str) -> dict:
    return {
        "cell_type": "code",
        "metadata": {},
        "execution_count": None,
        "outputs": [],
        "source": text,
    }


def notebook(cells: list[dict]) -> dict:
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.10"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


EXEC_VALIDATION_CELL = r'''
from datetime import datetime, timezone
from pathlib import Path
import subprocess
from nba_scheduler.data import repo_root
from nba_scheduler.ingest import ensure_data_files
from nba_scheduler.constants import INCLUDED_SEASONS, EXCLUDED_SEASONS

commit = "unknown"
try:
    if (repo_root() / ".git").exists():
        commit = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
            cwd=repo_root(),
        ).strip()
except Exception:
    pass

ensure_data_files()

print("Execution Validation")
print("timestamp_utc=", datetime.now(timezone.utc).isoformat())
print("git_commit=", commit)
print("included_seasons=", INCLUDED_SEASONS)
print("excluded_seasons=", EXCLUDED_SEASONS)
for season in INCLUDED_SEASONS:
    path = repo_root() / "data" / "raw" / f"schedule_{season}.csv"
    if path.exists():
        print(f"rows_{season}=", sum(1 for _ in path.open()) - 1)
    else:
        print(f"rows_{season}=MISSING")
'''

NOTEBOOK_SETUP_CELL = r'''
from pathlib import Path
import os
import sys

def _find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for candidate in [cur] + list(cur.parents):
        if (candidate / "pyproject.toml").exists() and (candidate / "src").exists():
            return candidate
    return cur

_ROOT = _find_repo_root(Path.cwd())
os.chdir(_ROOT)
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

print("Notebook setup")
print("repo_root=", _ROOT)
print("cwd=", Path.cwd())
'''


def build_00() -> dict:
    cells = [
        md(
            "# Objective\n"
            "Create a compact literature map for NBA/sports scheduling fairness, and tie methods to this project's design choices."
        ),
        md(
            "## Procedure\n"
            "- Use a curated set of peer-reviewed and official-source references on sports timetabling and NBA scheduling.\n"
            "- Classify each source by optimization method and fairness dimensions (rest, travel, density, equity).\n"
            "- Store the matrix in `artifacts/literature_matrix.csv` for traceable reuse in other notebooks."
        ),
        code(NOTEBOOK_SETUP_CELL),
        code(
            "from pathlib import Path\n"
            "import csv\n"
            "\n"
            "Path('artifacts').mkdir(exist_ok=True)\n"
            "literature = [\n"
            "    {\n"
            "        'id': 'sched-rr-2008',\n"
            "        'title': 'The Traveling Tournament Problem and Simulated Annealing',\n"
            "        'year': 2008,\n"
            "        'method': 'metaheuristic',\n"
            "        'fairness_metrics': 'travel, breaks, pattern equity',\n"
            "        'nba_relevance': 'high',\n"
            "        'url': 'https://www.sciencedirect.com/topics/computer-science/traveling-tournament-problem'\n"
            "    },\n"
            "    {\n"
            "        'id': 'sports-sched-survey-2016',\n"
            "        'title': 'A Survey of Sport Scheduling',\n"
            "        'year': 2016,\n"
            "        'method': 'survey',\n"
            "        'fairness_metrics': 'home/away balance, breaks, travel',\n"
            "        'nba_relevance': 'high',\n"
            "        'url': 'https://link.springer.com/chapter/10.1007/978-3-319-26024-2_6'\n"
            "    },\n"
            "    {\n"
            "        'id': 'nba-schedule-official-2023',\n"
            "        'title': 'How the NBA Schedule Is Made',\n"
            "        'year': 2023,\n"
            "        'method': 'official process description',\n"
            "        'fairness_metrics': 'rest, travel, national windows',\n"
            "        'nba_relevance': 'very high',\n"
            "        'url': 'https://www.nba.com/news/how-nba-schedule-is-made-2023-24'\n"
            "    },\n"
            "    {\n"
            "        'id': 'nba-cup-faq',\n"
            "        'title': 'NBA Cup / In-Season Tournament FAQ',\n"
            "        'year': 2024,\n"
            "        'method': 'official format documentation',\n"
            "        'fairness_metrics': '80+2 schedule mechanics, cup windows',\n"
            "        'nba_relevance': 'very high',\n"
            "        'url': 'https://www.nba.com/news/in-season-tournament-101'\n"
            "    },\n"
            "    {\n"
            "        'id': 'league-release-2023',\n"
            "        'title': 'NBA Regular Season Schedule Release Notes',\n"
            "        'year': 2023,\n"
            "        'method': 'official release',\n"
            "        'fairness_metrics': 'rest-disadvantage and back-to-back focus',\n"
            "        'nba_relevance': 'very high',\n"
            "        'url': 'https://pr.nba.com/nba-releases-2023-24-regular-season-schedule/'\n"
            "    },\n"
            "]\n"
            "\n"
            "path = Path('artifacts/literature_matrix.csv')\n"
            "with path.open('w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=list(literature[0].keys()))\n"
            "    w.writeheader()\n"
            "    w.writerows(literature)\n"
            "\n"
            "print('rows_written=', len(literature))\n"
            "by_method = {}\n"
            "for r in literature:\n"
            "    by_method[r['method']] = by_method.get(r['method'], 0) + 1\n"
            "print('method_counts=', by_method)\n"
            "print('artifact=', path)\n"
        ),
        md(
            "## Results\n"
            "- Literature matrix is exported to `artifacts/literature_matrix.csv`.\n"
            "- Coverage includes optimization literature + NBA official process documents.\n"
            "- Methods represented: metaheuristics, survey synthesis, and official operational rules."
        ),
        md(
            "## Interpretation\n"
            "The project will use heuristic/local-search optimization because literature shows strong practical performance under many real-world constraints.\n"
            "NBA official docs are used to ground fairness constraints and Cup-window logic."
        ),
        md("## Reproducibility"),
        code(EXEC_VALIDATION_CELL),
    ]
    return notebook(cells)


def build_01() -> dict:
    cells = [
        md("# Objective\nAudit existing season schedules with team-level fairness metrics and league-level distributions."),
        md(
            "## Procedure\n"
            "- Load all included non-COVID seasons.\n"
            "- Compute team-level fairness metrics (rest, travel, B2B, density).\n"
            "- Export season and league summaries for downstream Cup-impact and performance analysis."
        ),
        code(NOTEBOOK_SETUP_CELL),
        code(
            "from pathlib import Path\n"
            "import csv\n"
            "from collections import defaultdict\n"
            "\n"
            "from nba_scheduler.constants import INCLUDED_SEASONS\n"
            "from nba_scheduler.data import load_arena_locations\n"
            "from nba_scheduler.ingest import load_schedule\n"
            "from nba_scheduler.metrics import compute_team_metrics, compute_league_summary\n"
            "\n"
            "Path('artifacts').mkdir(exist_ok=True)\n"
            "Path('data/processed').mkdir(parents=True, exist_ok=True)\n"
            "\n"
            "team_locations = load_arena_locations()\n"
            "all_team_rows = []\n"
            "league_rows = []\n"
            "\n"
            "for season in INCLUDED_SEASONS:\n"
            "    schedule = load_schedule(season)\n"
            "    tm = compute_team_metrics(schedule, team_locations)\n"
            "    all_team_rows.extend(tm)\n"
            "    league_rows.append(compute_league_summary(tm))\n"
            "\n"
            "team_cols = list(all_team_rows[0].keys())\n"
            "with open('data/processed/team_metrics.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=team_cols)\n"
            "    w.writeheader()\n"
            "    w.writerows(all_team_rows)\n"
            "\n"
            "league_cols = list(league_rows[0].keys())\n"
            "with open('data/processed/league_summary.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=league_cols)\n"
            "    w.writeheader()\n"
            "    w.writerows(league_rows)\n"
            "\n"
            "print('team_metric_rows=', len(all_team_rows))\n"
            "print('league_rows=', len(league_rows))\n"
            "\n"
            "latest = [r for r in all_team_rows if r['season'] == INCLUDED_SEASONS[-1]]\n"
            "worst_rest = sorted(latest, key=lambda r: r['rest_adv_per_game'])[:5]\n"
            "best_rest = sorted(latest, key=lambda r: r['rest_adv_per_game'], reverse=True)[:5]\n"
            "print('latest_season=', INCLUDED_SEASONS[-1])\n"
            "print('worst_rest_5=', [(r['team_id'], round(r['rest_adv_per_game'], 3)) for r in worst_rest])\n"
            "print('best_rest_5=', [(r['team_id'], round(r['rest_adv_per_game'], 3)) for r in best_rest])\n"
            "\n"
            "by_season = defaultdict(list)\n"
            "for r in all_team_rows:\n"
            "    by_season[r['season']].append(r['rest_adv_per_game'])\n"
            "for season in INCLUDED_SEASONS:\n"
            "    vals = by_season[season]\n"
            "    avg = sum(vals)/len(vals)\n"
            "    spread = max(vals)-min(vals)\n"
            "    print(f'rest_spread_{season}=', round(spread, 4), 'avg=', round(avg, 4))\n"
        ),
        md(
            "## Results\n"
            "- `data/processed/team_metrics.csv` stores team-level fairness metrics per season.\n"
            "- `data/processed/league_summary.csv` stores league-level fairness summaries.\n"
            "- Output above reports best/worst rest-equity teams and season spread diagnostics."
        ),
        md("## Analysis"),
        code(
            "from collections import defaultdict\n"
            "\n"
            "avg_rest = defaultdict(list)\n"
            "avg_b2b = defaultdict(list)\n"
            "avg_miles = defaultdict(list)\n"
            "for row in all_team_rows:\n"
            "    avg_rest[row['team_id']].append(row['rest_adv_per_game'])\n"
            "    avg_b2b[row['team_id']].append(row['b2b_count'])\n"
            "    avg_miles[row['team_id']].append(row['total_miles'])\n"
            "\n"
            "team_rest_summary = sorted(\n"
            "    ((team, sum(vals) / len(vals)) for team, vals in avg_rest.items()),\n"
            "    key=lambda x: x[1],\n"
            ")\n"
            "team_b2b_summary = sorted(\n"
            "    ((team, sum(vals) / len(vals)) for team, vals in avg_b2b.items()),\n"
            "    key=lambda x: x[1],\n"
            "    reverse=True,\n"
            ")\n"
            "team_miles_summary = sorted(\n"
            "    ((team, sum(vals) / len(vals)) for team, vals in avg_miles.items()),\n"
            "    key=lambda x: x[1],\n"
            "    reverse=True,\n"
            ")\n"
            "\n"
            "print('Key findings from existing schedules:')\n"
            "print('- Most rest-disadvantaged teams (avg net rest per game):', [(t, round(v, 3)) for t, v in team_rest_summary[:5]])\n"
            "print('- Most rest-advantaged teams (avg net rest per game):', [(t, round(v, 3)) for t, v in team_rest_summary[-5:]])\n"
            "print('- Highest average back-to-back burden:', [(t, round(v, 2)) for t, v in team_b2b_summary[:5]])\n"
            "print('- Highest average travel miles:', [(t, round(v, 0)) for t, v in team_miles_summary[:5]])\n"
        ),
        md(
            "## Interpretation\n"
            "These metrics provide the baseline fairness profile for each team and season, enabling direct pre/post Cup comparisons and optimization benchmarking."
        ),
        md("## Reproducibility"),
        code(EXEC_VALIDATION_CELL),
    ]
    return notebook(cells)


def build_02() -> dict:
    cells = [
        md("# Objective\nQuantify in-season tournament (Cup) impact on fairness at league and team levels."),
        md(
            "## Procedure\n"
            "- Load team-level fairness metrics generated in Notebook 01.\n"
            "- Compare pre-Cup non-COVID seasons to Cup-era seasons for key metrics.\n"
            "- Export league delta tables and team impact cards."
        ),
        code(NOTEBOOK_SETUP_CELL),
        code(
            "import csv\n"
            "from pathlib import Path\n"
            "\n"
            "from nba_scheduler.cup_impact import build_cup_impact_report, cup_window_summary\n"
            "\n"
            "Path('artifacts').mkdir(exist_ok=True)\n"
            "\n"
            "team_metrics = []\n"
            "with open('data/processed/team_metrics.csv') as f:\n"
            "    for row in csv.DictReader(f):\n"
            "        for k in list(row.keys()):\n"
            "            if k in ('season', 'team_id'):\n"
            "                continue\n"
            "            row[k] = float(row[k])\n"
            "        team_metrics.append(row)\n"
            "\n"
            "metrics = ['rest_adv_per_game', 'rest_disadv_games', 'b2b_count', 'total_miles', 'travel_heavy_b2b']\n"
            "league_rows, team_rows = build_cup_impact_report(team_metrics, metrics)\n"
            "window = cup_window_summary(team_metrics)\n"
            "\n"
            "with open('artifacts/cup_impact_league.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=list(league_rows[0].keys()))\n"
            "    w.writeheader()\n"
            "    w.writerows(league_rows)\n"
            "\n"
            "with open('artifacts/cup_impact_team.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=list(team_rows[0].keys()))\n"
            "    w.writeheader()\n"
            "    w.writerows(team_rows)\n"
            "\n"
            "with open('artifacts/cup_window_summary.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=list(window.keys()))\n"
            "    w.writeheader()\n"
            "    w.writerow(window)\n"
            "\n"
            "print('league_deltas=')\n"
            "for r in league_rows:\n"
            "    print(r['metric'], 'delta=', round(r['delta'], 4), 'effect=', round(r['effect_size'], 4))\n"
            "\n"
            "rest_team = [r for r in team_rows if r['metric']=='rest_disadv_games']\n"
            "worst = sorted(rest_team, key=lambda r: r['delta'], reverse=True)[:5]\n"
            "best = sorted(rest_team, key=lambda r: r['delta'])[:5]\n"
            "print('teams_worse_rest_disadv_5=', [(r['team_id'], round(r['delta'], 3)) for r in worst])\n"
            "print('teams_better_rest_disadv_5=', [(r['team_id'], round(r['delta'], 3)) for r in best])\n"
            "print('cup_window_summary=', {k: round(v, 4) for k, v in window.items()})\n"
        ),
        md(
            "## Results\n"
            "- League-level Cup impact table: `artifacts/cup_impact_league.csv`.\n"
            "- Team-level Cup impact table: `artifacts/cup_impact_team.csv`.\n"
            "- Cup-window burden summary: `artifacts/cup_window_summary.csv`."
        ),
        md("## Analysis"),
        code(
            "delta_by_metric = {r['metric']: r['delta'] for r in league_rows}\n"
            "effect_by_metric = {r['metric']: r['effect_size'] for r in league_rows}\n"
            "\n"
            "print('Cup-era impact highlights:')\n"
            "for metric in ['rest_disadv_games', 'b2b_count', 'travel_heavy_b2b', 'total_miles']:\n"
            "    if metric in delta_by_metric:\n"
            "        print(f\"- {metric}: delta={delta_by_metric[metric]:.3f}, effect_size={effect_by_metric[metric]:.3f}\")\n"
            "\n"
            "rest_delta = [r for r in team_rows if r['metric'] == 'rest_disadv_games']\n"
            "rest_delta_sorted = sorted(rest_delta, key=lambda r: r['delta'], reverse=True)\n"
            "print('- Teams with largest increase in rest disadvantage:', [(r['team_id'], round(r['delta'], 2)) for r in rest_delta_sorted[:5]])\n"
            "print('- Teams with largest decrease in rest disadvantage:', [(r['team_id'], round(r['delta'], 2)) for r in rest_delta_sorted[-5:]])\n"
        ),
        md(
            "## Interpretation\n"
            "League and team deltas quantify whether Cup-era mechanics shifted fairness burdens overall and how those shifts are distributed across franchises."
        ),
        md("## Reproducibility"),
        code(EXEC_VALIDATION_CELL),
    ]
    return notebook(cells)


def build_03() -> dict:
    cells = [
        md("# Objective\nMeasure association between rest equity and win percentage."),
        md(
            "## Procedure\n"
            "- Build a team-season panel from fairness metrics.\n"
            "- Compute Pearson and Spearman correlations for rest equity vs win%.\n"
            "- Run controlled OLS regression with prior win%, travel, B2B, conference dummy, and season fixed effects."
        ),
        code(NOTEBOOK_SETUP_CELL),
        code(
            "import csv\n"
            "from pathlib import Path\n"
            "\n"
            "from nba_scheduler.data import load_conference_division_map\n"
            "from nba_scheduler.performance import correlation_report, run_controlled_regression\n"
            "\n"
            "Path('artifacts').mkdir(exist_ok=True)\n"
            "\n"
            "team_metrics = []\n"
            "with open('data/processed/team_metrics.csv') as f:\n"
            "    for row in csv.DictReader(f):\n"
            "        for k in list(row.keys()):\n"
            "            if k in ('season', 'team_id'):\n"
            "                continue\n"
            "            row[k] = float(row[k])\n"
            "        team_metrics.append(row)\n"
            "\n"
            "corr = correlation_report(team_metrics)\n"
            "conf_map = load_conference_division_map()\n"
            "reg = run_controlled_regression(team_metrics, conf_map)\n"
            "\n"
            "with open('artifacts/rest_vs_win_correlation.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=list(corr.keys()))\n"
            "    w.writeheader()\n"
            "    w.writerow(corr)\n"
            "\n"
            "with open('artifacts/rest_vs_win_regression_coeffs.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=list(reg['coefficients'][0].keys()))\n"
            "    w.writeheader()\n"
            "    w.writerows(reg['coefficients'])\n"
            "\n"
            "with open('artifacts/rest_vs_win_regression_meta.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=['r2', 'n_obs', 'dof'])\n"
            "    w.writeheader()\n"
            "    w.writerow({'r2': reg['r2'], 'n_obs': reg['n_obs'], 'dof': reg['dof']})\n"
            "\n"
            "print('correlation=', {k: round(v, 4) if isinstance(v, float) else v for k, v in corr.items()})\n"
            "rest_term = [r for r in reg['coefficients'] if r['term']=='rest_adv_per_game'][0]\n"
            "print('rest_adv_coef=', round(rest_term['coef'], 5), 'p_approx=', round(rest_term['p_value_approx'], 5))\n"
            "print('model_r2=', round(reg['r2'], 4), 'n_obs=', reg['n_obs'])\n"
        ),
        md(
            "## Results\n"
            "- Correlations: `artifacts/rest_vs_win_correlation.csv`.\n"
            "- Controlled regression coefficients: `artifacts/rest_vs_win_regression_coeffs.csv`.\n"
            "- Regression diagnostics: `artifacts/rest_vs_win_regression_meta.csv`."
        ),
        md("## Analysis"),
        code(
            "rest_term = [r for r in reg['coefficients'] if r['term'] == 'rest_adv_per_game'][0]\n"
            "direction = 'positive' if rest_term['coef'] > 0 else 'negative'\n"
            "strength = abs(corr['pearson_rest_vs_win_pct'])\n"
            "if strength < 0.1:\n"
            "    corr_label = 'very weak'\n"
            "elif strength < 0.3:\n"
            "    corr_label = 'weak'\n"
            "elif strength < 0.5:\n"
            "    corr_label = 'moderate'\n"
            "else:\n"
            "    corr_label = 'strong'\n"
            "\n"
            "print('Rest equity vs performance analysis:')\n"
            "print(f\"- Pearson correlation: {corr['pearson_rest_vs_win_pct']:.4f} ({corr_label})\")\n"
            "print(f\"- Spearman correlation: {corr['spearman_rest_vs_win_pct']:.4f}\")\n"
            "print(f\"- Controlled rest coefficient: {rest_term['coef']:.5f} ({direction}), p≈{rest_term['p_value_approx']:.4f}\")\n"
            "print(f\"- Model fit (R^2): {reg['r2']:.4f} across {reg['n_obs']} complete team-seasons\")\n"
        ),
        md(
            "## Interpretation\n"
            "Correlation and regression results indicate whether teams with better rest profiles tend to post higher win percentages, conditional on controls."
        ),
        md("## Reproducibility"),
        code(EXEC_VALIDATION_CELL),
    ]
    return notebook(cells)


def build_04() -> dict:
    cells = [
        md("# Objective\nOptimize a season schedule for improved fairness using local search."),
        md(
            "## Procedure\n"
            "- Load the 2025-26 schedule as baseline.\n"
            "- Compute baseline fairness metrics.\n"
            "- Run feasibility-preserving local-search swaps with rest-equity-first objective.\n"
            "- Compare before/after league metrics and export deltas."
        ),
        code(NOTEBOOK_SETUP_CELL),
        code(
            "import csv\n"
            "from pathlib import Path\n"
            "\n"
            "from nba_scheduler.constraints import validate_schedule\n"
            "from nba_scheduler.data import load_arena_locations\n"
            "from nba_scheduler.ingest import load_schedule\n"
            "from nba_scheduler.metrics import compute_team_metrics\n"
            "from nba_scheduler.optimizer import generate_baseline_schedule, optimize_schedule_local_search\n"
            "from nba_scheduler.reporting import build_fairness_report\n"
            "\n"
            "Path('artifacts').mkdir(exist_ok=True)\n"
            "season = '2025-26'\n"
            "locations = load_arena_locations()\n"
            "observed = load_schedule(season)\n"
            "baseline = generate_baseline_schedule(observed)\n"
            "\n"
            "valid_before = validate_schedule(baseline)\n"
            "if not valid_before['ok']:\n"
            "    raise RuntimeError(f'Baseline invalid: {valid_before[\"errors\"][:3]}')\n"
            "\n"
            "before_metrics = compute_team_metrics(baseline, locations)\n"
            "result = optimize_schedule_local_search(\n"
            "    baseline,\n"
            "    locations,\n"
            "    runtime_seconds=10,\n"
            "    random_seed=2026,\n"
            ")\n"
            "optimized = result['best_schedule']\n"
            "\n"
            "valid_after = validate_schedule(optimized)\n"
            "if not valid_after['ok']:\n"
            "    raise RuntimeError(f'Optimized invalid: {valid_after[\"errors\"][:3]}')\n"
            "\n"
            "after_metrics = compute_team_metrics(optimized, locations)\n"
            "report = build_fairness_report(before_metrics, after_metrics)\n"
            "\n"
            "with open('artifacts/optimization_before_metrics.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=list(before_metrics[0].keys()))\n"
            "    w.writeheader()\n"
            "    w.writerows(before_metrics)\n"
            "\n"
            "with open('artifacts/optimization_after_metrics.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=list(after_metrics[0].keys()))\n"
            "    w.writeheader()\n"
            "    w.writerows(after_metrics)\n"
            "\n"
            "delta_row = dict(report['deltas'])\n"
            "delta_row['attempted_swaps'] = result['attempted_swaps']\n"
            "delta_row['accepted_swaps'] = result['accepted_swaps']\n"
            "delta_row['elapsed_seconds'] = result['elapsed_seconds']\n"
            "with open('artifacts/optimization_deltas.csv', 'w', newline='') as f:\n"
            "    w = csv.DictWriter(f, fieldnames=list(delta_row.keys()))\n"
            "    w.writeheader()\n"
            "    w.writerow(delta_row)\n"
            "\n"
            "print('best_score=', result['best_score'])\n"
            "print('attempted_swaps=', result['attempted_swaps'], 'accepted_swaps=', result['accepted_swaps'])\n"
            "print('delta_metrics=', {k: round(v, 4) for k, v in report['deltas'].items()})\n"
            "if report['deltas']['delta_rest_stddev'] <= 0:\n"
            "    print('rest_equity_improved_or_equal=1')\n"
            "else:\n"
            "    print('rest_equity_improved_or_equal=0')\n"
        ),
        md(
            "## Results\n"
            "- Team-level before/after metrics exported to `artifacts/optimization_before_metrics.csv` and `artifacts/optimization_after_metrics.csv`.\n"
            "- Optimization run summary and fairness deltas exported to `artifacts/optimization_deltas.csv`."
        ),
        md("## Analysis"),
        code(
            "d = report['deltas']\n"
            "print('Optimization trade-off analysis:')\n"
            "print(f\"- Rest dispersion delta (stddev): {d['delta_rest_stddev']:.4f} (negative is better)\")\n"
            "print(f\"- Rest max-gap delta: {d['delta_rest_max_gap']:.4f} (negative is better)\")\n"
            "print(f\"- Mean travel miles delta: {d['delta_mean_miles']:.2f}\")\n"
            "print(f\"- Mean B2B delta: {d['delta_mean_b2b']:.2f}\")\n"
            "print(f\"- Mean travel-heavy B2B delta: {d['delta_mean_travel_heavy_b2b']:.2f}\")\n"
            "print(f\"- Swap acceptance: {result['accepted_swaps']}/{result['attempted_swaps']} in {result['elapsed_seconds']:.2f}s\")\n"
            "if d['delta_rest_stddev'] < 0 and d['delta_mean_b2b'] > 0:\n"
            "    print('- Interpretation: current objective improved rest equity but increased compression; add stronger B2B penalties next.')\n"
            "elif d['delta_rest_stddev'] < 0:\n"
            "    print('- Interpretation: rest equity improved without worsening B2B burden materially.')\n"
            "else:\n"
            "    print('- Interpretation: objective did not improve rest equity; search parameters/weights need retuning.')\n"
        ),
        md(
            "## Interpretation\n"
            "The deltas quantify how much fairness improved under a rest-equity-first objective while preserving hard schedule feasibility constraints."
        ),
        md("## Reproducibility"),
        code(EXEC_VALIDATION_CELL),
    ]
    return notebook(cells)


def main() -> None:
    out_dir = Path("notebooks")
    out_dir.mkdir(parents=True, exist_ok=True)

    notebooks = {
        "00_literature_review.ipynb": build_00(),
        "01_existing_schedule_fairness_audit.ipynb": build_01(),
        "02_cup_impact_analysis.ipynb": build_02(),
        "03_rest_equity_vs_performance.ipynb": build_03(),
        "04_schedule_improvement_model.ipynb": build_04(),
    }

    for name, nb in notebooks.items():
        (out_dir / name).write_text(json.dumps(nb, indent=1))
        print(f"wrote {out_dir / name}")


if __name__ == "__main__":
    main()
