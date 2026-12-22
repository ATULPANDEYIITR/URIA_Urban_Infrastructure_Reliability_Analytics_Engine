"""Transparent reliability calculations for validated infrastructure datasets."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from .models import Asset, Dataset, FailureEvent


def _round(value: float | None) -> float | None:
    return None if value is None else round(value, 6)


def _asset_exposure_hours(asset: Asset, dataset: Dataset) -> float:
    start = max(dataset.period.start, asset.commissioned_at)
    end = min(dataset.period.end, asset.retired_at or dataset.period.end)
    if end <= start:
        return 0.0
    calendar_hours = (end - start).total_seconds() / 3600.0
    return calendar_hours * asset.operating_fraction


def _event_downtime_hours(event: FailureEvent, asset: Asset, dataset: Dataset) -> float:
    end = min(event.restored_at or dataset.period.end, dataset.period.end)
    if asset.retired_at is not None:
        end = min(end, asset.retired_at)
    elapsed_hours = max(0.0, (end - event.occurred_at).total_seconds() / 3600.0)
    return elapsed_hours * asset.operating_fraction


def _metrics(asset: Asset, failures: list[FailureEvent], dataset: Dataset) -> dict[str, Any]:
    exposure = _asset_exposure_hours(asset, dataset)
    downtime = sum(_event_downtime_hours(event, asset, dataset) for event in failures)
    count = len(failures)
    failure_rate = count / exposure if exposure > 0 else None
    availability = max(0.0, 1.0 - downtime / exposure) if exposure > 0 else None
    mtbf = exposure / count if exposure > 0 and count else None
    mttr = downtime / count if count else None
    reliability = (
        math.exp(-failure_rate * dataset.reliability_horizon_hours)
        if failure_rate is not None
        else None
    )
    return {
        "asset_id": asset.asset_id,
        "name": asset.name,
        "asset_type": asset.asset_type,
        "location": asset.location,
        "criticality": asset.criticality,
        "exposure_hours": _round(exposure),
        "failure_count": count,
        "total_downtime_hours": _round(downtime),
        "availability": _round(availability),
        "mtbf_hours": _round(mtbf),
        "mttr_hours": _round(mttr),
        "failures_per_1000_hours": _round(
            failure_rate * 1000.0 if failure_rate is not None else None
        ),
        "reliability_at_horizon": _round(reliability),
    }


def analyze(dataset: Dataset) -> dict[str, Any]:
    """Return a JSON-serializable report for the supplied validated dataset."""
    events_by_asset: dict[str, list[FailureEvent]] = {
        asset.asset_id: [] for asset in dataset.assets
    }
    for event in dataset.failures:
        events_by_asset[event.asset_id].append(event)

    asset_metrics = [
        _metrics(asset, events_by_asset[asset.asset_id], dataset)
        for asset in sorted(dataset.assets, key=lambda item: item.asset_id)
    ]
    exposure = sum(item["exposure_hours"] or 0.0 for item in asset_metrics)
    failures = sum(item["failure_count"] for item in asset_metrics)
    downtime = sum(item["total_downtime_hours"] or 0.0 for item in asset_metrics)
    rate = failures / exposure if exposure > 0 else None
    summary = {
        "asset_count": len(asset_metrics),
        "assets_with_failures": sum(1 for item in asset_metrics if item["failure_count"] > 0),
        "total_exposure_hours": _round(exposure),
        "failure_count": failures,
        "total_downtime_hours": _round(downtime),
        "availability": _round(max(0.0, 1.0 - downtime / exposure) if exposure > 0 else None),
        "mtbf_hours": _round(exposure / failures if exposure > 0 and failures else None),
        "mttr_hours": _round(downtime / failures if failures else None),
        "failures_per_1000_hours": _round(rate * 1000.0 if rate is not None else None),
        "reliability_at_horizon": _round(
            math.exp(-rate * dataset.reliability_horizon_hours) if rate is not None else None
        ),
    }
    return {
        "schema_version": 1,
        "analysis_period": {
            "start": _format_datetime(dataset.period.start),
            "end": _format_datetime(dataset.period.end),
            "calendar_hours": _round(dataset.period.calendar_hours),
        },
        "reliability_horizon_hours": dataset.reliability_horizon_hours,
        "summary": summary,
        "assets": asset_metrics,
        "methodology": {
            "availability": "1 - observed downtime hours / exposure hours",
            "mtbf_hours": "exposure hours / number of recorded failures",
            "mttr_hours": "observed downtime hours / number of recorded failures",
            "failures_per_1000_hours": "number of recorded failures / exposure hours * 1000",
            "reliability_at_horizon": "exp(-failure rate per operating hour * horizon hours)",
            "reliability_model": (
                "constant-rate exponential model; an estimate, "
                "not a forecast guarantee"
            ),
            "operating_hours_assumption": (
                "exposure and event downtime are scaled by annual_operating_hours / 8760; "
                "the default is continuous 24/7 operation"
            ),
            "time_window": (
                "start inclusive, end exclusive; open failures "
                "are censored at period end"
            ),
        },
    }


def _format_datetime(value: datetime) -> str:
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")
