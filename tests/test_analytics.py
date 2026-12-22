import math

from uria.analytics import analyze
from uria.dataset import dataset_from_dict, load_dataset


def test_sample_report_has_expected_metrics(sample_path):
    report = analyze(load_dataset(sample_path))
    summary = report["summary"]
    assert summary["asset_count"] == 4
    assert summary["failure_count"] == 3
    assert summary["assets_with_failures"] == 3
    assert summary["total_exposure_hours"] == 840
    assert summary["total_downtime_hours"] == 50.5
    assert summary["operating_hours"] == 789.5
    assert summary["open_failure_count"] == 1
    assert summary["completed_failure_count"] == 2
    assert summary["availability"] == round(1 - 50.5 / 840, 6)
    assert summary["mtbf_hours"] == round(789.5 / 3, 6)
    assert summary["mttr_hours"] == 4.25


def test_open_failure_is_censored_at_analysis_end(sample_path):
    report = analyze(load_dataset(sample_path))
    drainage = next(item for item in report["assets"] if item["asset_id"] == "DRN-032")
    assert drainage["total_downtime_hours"] == 42
    assert drainage["open_failure_count"] == 1
    assert drainage["mttr_hours"] is None


def test_exposure_starts_at_commissioning():
    raw = {
        "schema_version": 1,
        "analysis_period": {"start": "2025-01-01T00:00:00Z", "end": "2025-01-11T00:00:00Z"},
        "assets": [{
            "asset_id": "A", "name": "Asset", "asset_type": "road", "location": "Zone",
            "criticality": 3, "commissioned_at": "2025-01-06T00:00:00Z"
        }],
        "failures": [],
    }
    metrics = analyze(dataset_from_dict(raw))["assets"][0]
    assert metrics["exposure_hours"] == 120
    assert metrics["availability"] == 1
    assert metrics["mtbf_hours"] is None


def test_annual_operating_hours_scale_exposure_and_downtime():
    raw = {
        "schema_version": 1,
        "analysis_period": {"start": "2025-01-01T00:00:00Z", "end": "2025-01-03T00:00:00Z"},
        "assets": [{
            "asset_id": "A", "name": "Asset", "asset_type": "signal", "location": "Zone",
            "criticality": 2, "commissioned_at": "2024-01-01T00:00:00Z",
            "annual_operating_hours": 4380
        }],
        "failures": [{
            "event_id": "E", "asset_id": "A", "occurred_at": "2025-01-01T06:00:00Z",
            "restored_at": "2025-01-01T10:00:00Z", "severity": 2
        }],
    }
    metrics = analyze(dataset_from_dict(raw))["assets"][0]
    assert metrics["exposure_hours"] == 24
    assert metrics["total_downtime_hours"] == 2
    assert metrics["availability"] == round(1 - 2 / 24, 6)


def test_zero_failures_has_full_modelled_reliability():
    raw = {
        "schema_version": 1,
        "analysis_period": {"start": "2025-01-01T00:00:00Z", "end": "2025-01-02T00:00:00Z"},
        "assets": [{
            "asset_id": "A", "name": "Asset", "asset_type": "road", "location": "Zone",
            "criticality": 2, "commissioned_at": "2024-01-01T00:00:00Z"
        }],
        "failures": [],
    }
    metrics = analyze(dataset_from_dict(raw))["assets"][0]
    assert metrics["reliability_at_horizon"] == 1
    assert metrics["failures_per_1000_hours"] == 0


def test_reliability_uses_exponential_failure_rate():
    raw = {
        "schema_version": 1,
        "analysis_period": {"start": "2025-01-01T00:00:00Z", "end": "2025-01-11T00:00:00Z"},
        "reliability_horizon_hours": 24,
        "assets": [{
            "asset_id": "A", "name": "Asset", "asset_type": "bridge", "location": "Zone",
            "criticality": 5, "commissioned_at": "2024-01-01T00:00:00Z"
        }],
        "failures": [{
            "event_id": "E", "asset_id": "A", "occurred_at": "2025-01-02T00:00:00Z",
            "restored_at": "2025-01-02T01:00:00Z", "severity": 5
        }],
    }
    metrics = analyze(dataset_from_dict(raw))["assets"][0]
    assert metrics["reliability_at_horizon"] == round(math.exp(-24 / 239), 6)


def test_report_is_deterministically_sorted(sample_path):
    report = analyze(load_dataset(sample_path))
    assert [item["asset_id"] for item in report["assets"]] == [
        "BRG-001", "DRN-032", "PMP-014", "SIG-208"
    ]
