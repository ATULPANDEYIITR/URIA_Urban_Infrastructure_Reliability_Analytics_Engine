import copy

import pytest

from uria.dataset import dataset_from_dict, load_dataset
from uria.errors import DataValidationError


@pytest.fixture
def valid_document() -> dict:
    return {
        "schema_version": 1,
        "analysis_period": {
            "start": "2025-01-01T00:00:00Z",
            "end": "2025-01-11T00:00:00Z",
        },
        "assets": [
            {
                "asset_id": "A-1",
                "name": "Water pump",
                "asset_type": "water_pump",
                "location": "Zone 1",
                "criticality": 4,
                "commissioned_at": "2024-01-01T00:00:00Z",
            }
        ],
        "failures": [],
    }


def test_load_sample_dataset(sample_path):
    dataset = load_dataset(sample_path)
    assert len(dataset.assets) == 4
    assert len(dataset.failures) == 3
    assert dataset.period.calendar_hours == 240


def test_defaults_to_720_hour_horizon(valid_document):
    assert dataset_from_dict(valid_document).reliability_horizon_hours == 720


@pytest.mark.parametrize("version", [2, True, "1", None])
def test_rejects_unknown_schema_version(valid_document, version):
    valid_document["schema_version"] = version
    with pytest.raises(DataValidationError, match="schema_version"):
        dataset_from_dict(valid_document)


def test_rejects_empty_asset_list(valid_document):
    valid_document["assets"] = []
    with pytest.raises(DataValidationError, match="non-empty"):
        dataset_from_dict(valid_document)


def test_rejects_naive_datetime(valid_document):
    valid_document["analysis_period"]["start"] = "2025-01-01T00:00:00"
    with pytest.raises(DataValidationError, match="timezone"):
        dataset_from_dict(valid_document)


def test_rejects_reversed_analysis_period(valid_document):
    valid_document["analysis_period"]["end"] = "2024-12-31T00:00:00Z"
    with pytest.raises(DataValidationError, match="earlier"):
        dataset_from_dict(valid_document)


def test_rejects_duplicate_asset_ids(valid_document):
    valid_document["assets"].append(copy.deepcopy(valid_document["assets"][0]))
    with pytest.raises(DataValidationError, match="duplicate asset_id"):
        dataset_from_dict(valid_document)


@pytest.mark.parametrize("criticality", [0, 6, 2.5, True])
def test_rejects_invalid_criticality(valid_document, criticality):
    valid_document["assets"][0]["criticality"] = criticality
    with pytest.raises(DataValidationError, match="criticality"):
        dataset_from_dict(valid_document)


def test_rejects_unknown_asset_reference(valid_document):
    valid_document["failures"] = [{
        "event_id": "E-1", "asset_id": "missing", "occurred_at": "2025-01-02T00:00:00Z",
        "restored_at": None, "severity": 1,
    }]
    with pytest.raises(DataValidationError, match="unknown asset"):
        dataset_from_dict(valid_document)


def test_rejects_failure_outside_period(valid_document):
    valid_document["failures"] = [{
        "event_id": "E-1", "asset_id": "A-1", "occurred_at": "2024-12-31T23:00:00Z",
        "restored_at": None, "severity": 1,
    }]
    with pytest.raises(DataValidationError, match="within the analysis period"):
        dataset_from_dict(valid_document)


def test_rejects_restoration_before_failure(valid_document):
    valid_document["failures"] = [{
        "event_id": "E-1", "asset_id": "A-1", "occurred_at": "2025-01-02T03:00:00Z",
        "restored_at": "2025-01-02T02:00:00Z", "severity": 1,
    }]
    with pytest.raises(DataValidationError, match="earlier"):
        dataset_from_dict(valid_document)


def test_rejects_overlapping_failures_for_same_asset(valid_document):
    valid_document["failures"] = [
        {"event_id": "E-1", "asset_id": "A-1", "occurred_at": "2025-01-02T00:00:00Z",
         "restored_at": "2025-01-02T06:00:00Z", "severity": 1},
        {"event_id": "E-2", "asset_id": "A-1", "occurred_at": "2025-01-02T05:00:00Z",
         "restored_at": "2025-01-02T08:00:00Z", "severity": 2},
    ]
    with pytest.raises(DataValidationError, match="overlapping"):
        dataset_from_dict(valid_document)


def test_rejects_invalid_json_file(tmp_path):
    source = tmp_path / "broken.json"
    source.write_text("{not json", encoding="utf-8")
    with pytest.raises(DataValidationError, match="invalid JSON"):
        load_dataset(source)


def test_missing_input_has_actionable_error(tmp_path):
    with pytest.raises(DataValidationError, match="cannot read input file"):
        load_dataset(tmp_path / "missing.json")
