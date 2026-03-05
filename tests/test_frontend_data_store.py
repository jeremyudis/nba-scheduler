from __future__ import annotations

import csv

import pytest

from nba_scheduler.frontend.data_store import DATASET_SPECS, FrontendDataError, load_all_frontend_data


_ID_VALUES = {
    "season": "2025-26",
    "team_id": "ATL",
    "metric": "rest_adv_per_game",
    "term": "intercept",
    "conference": "East",
    "division": "Southeast",
    "team_name": "Atlanta Hawks",
}


def _sample_value(column: str) -> str | float:
    if column in _ID_VALUES:
        return _ID_VALUES[column]
    return 1.0


def _write_minimal_dataset(root, *, bad_key: str | None = None, dropped_column: str | None = None) -> None:
    for spec in DATASET_SPECS:
        path = root / spec.rel_path
        path.parent.mkdir(parents=True, exist_ok=True)

        columns = list(spec.required_columns)
        if spec.key == bad_key and dropped_column in columns:
            columns.remove(dropped_column)

        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            writer.writerow({col: _sample_value(col) for col in columns})


def test_load_all_frontend_data_expected_datasets() -> None:
    data = load_all_frontend_data()
    expected_keys = {spec.key for spec in DATASET_SPECS}
    assert set(data.keys()) == expected_keys
    assert not data["team_metrics"].empty
    assert not data["teams"].empty


def test_load_all_frontend_data_missing_file_message(tmp_path) -> None:
    with pytest.raises(FrontendDataError, match="Missing required data file"):
        load_all_frontend_data(root=tmp_path)


def test_load_all_frontend_data_missing_required_column_message(tmp_path) -> None:
    _write_minimal_dataset(tmp_path, bad_key="team_metrics", dropped_column="team_id")

    with pytest.raises(FrontendDataError, match="missing required columns: team_id"):
        load_all_frontend_data(root=tmp_path)
