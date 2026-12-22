"""JSON dataset loading and validation."""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .errors import DataValidationError
from .models import AnalysisPeriod, Asset, Dataset, FailureEvent


def _mapping(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise DataValidationError(f"{field} must be a JSON object")
    return value


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DataValidationError(f"{field} must be a non-empty string")
    return value.strip()


def _number(value: Any, field: str, *, minimum: float, maximum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DataValidationError(f"{field} must be a number")
    try:
        number = float(value)
    except (OverflowError, ValueError) as exc:
        raise DataValidationError(f"{field} must be a finite number") from exc
    if not math.isfinite(number) or number < minimum or (maximum is not None and number > maximum):
        upper = f" and at most {maximum:g}" if maximum is not None else ""
        raise DataValidationError(f"{field} must be finite, at least {minimum:g}{upper}")
    return number


def _integer(value: Any, field: str, *, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise DataValidationError(f"{field} must be an integer from {minimum} to {maximum}")
    return value


def _datetime(value: Any, field: str, *, optional: bool = False) -> datetime | None:
    if optional and value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise DataValidationError(f"{field} must be an ISO 8601 timestamp with a timezone")
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise DataValidationError(f"{field} is not a valid ISO 8601 timestamp: {value!r}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise DataValidationError(f"{field} must include a timezone, such as Z or +05:30")
    return parsed.astimezone(UTC)


def dataset_from_dict(raw: Any) -> Dataset:
    """Validate and convert a decoded JSON value into immutable domain objects."""
    document = _mapping(raw, "dataset")
    schema_version = document.get("schema_version")
    if (
        isinstance(schema_version, bool)
        or schema_version != 1
        or not isinstance(schema_version, int)
    ):
        raise DataValidationError("schema_version must be 1")

    window = _mapping(document.get("analysis_period"), "analysis_period")
    start = _datetime(window.get("start"), "analysis_period.start")
    end = _datetime(window.get("end"), "analysis_period.end")
    assert start is not None and end is not None
    if start >= end:
        raise DataValidationError("analysis_period.start must be earlier than analysis_period.end")
    period = AnalysisPeriod(start=start, end=end)

    horizon = _number(
        document.get("reliability_horizon_hours", 720),
        "reliability_horizon_hours",
        minimum=0.000001,
        maximum=8760000,
    )

    raw_assets = document.get("assets")
    if not isinstance(raw_assets, list) or not raw_assets:
        raise DataValidationError("assets must be a non-empty JSON array")
    assets: list[Asset] = []
    asset_ids: set[str] = set()
    for index, item in enumerate(raw_assets):
        field = f"assets[{index}]"
        row = _mapping(item, field)
        asset_id = _string(row.get("asset_id"), f"{field}.asset_id")
        if asset_id in asset_ids:
            raise DataValidationError(f"duplicate asset_id: {asset_id}")
        asset_ids.add(asset_id)
        commissioned = _datetime(row.get("commissioned_at"), f"{field}.commissioned_at")
        retired = _datetime(row.get("retired_at"), f"{field}.retired_at", optional=True)
        assert commissioned is not None
        if retired is not None and retired <= commissioned:
            raise DataValidationError(f"{field}.retired_at must be later than commissioned_at")
        assets.append(
            Asset(
                asset_id=asset_id,
                name=_string(row.get("name"), f"{field}.name"),
                asset_type=_string(row.get("asset_type"), f"{field}.asset_type"),
                location=_string(row.get("location"), f"{field}.location"),
                criticality=_integer(
                    row.get("criticality"), f"{field}.criticality", minimum=1, maximum=5
                ),
                commissioned_at=commissioned,
                retired_at=retired,
                annual_operating_hours=_number(
                    row.get("annual_operating_hours", 8760),
                    f"{field}.annual_operating_hours",
                    minimum=0.000001,
                    maximum=8760,
                ),
            )
        )

    raw_failures = document.get("failures", [])
    if not isinstance(raw_failures, list):
        raise DataValidationError("failures must be a JSON array")
    failures: list[FailureEvent] = []
    event_ids: set[str] = set()
    assets_by_id = {asset.asset_id: asset for asset in assets}
    for index, item in enumerate(raw_failures):
        field = f"failures[{index}]"
        row = _mapping(item, field)
        event_id = _string(row.get("event_id"), f"{field}.event_id")
        if event_id in event_ids:
            raise DataValidationError(f"duplicate event_id: {event_id}")
        event_ids.add(event_id)
        asset_id = _string(row.get("asset_id"), f"{field}.asset_id")
        asset = assets_by_id.get(asset_id)
        if asset is None:
            raise DataValidationError(f"{field}.asset_id references unknown asset {asset_id!r}")
        occurred = _datetime(row.get("occurred_at"), f"{field}.occurred_at")
        restored = _datetime(row.get("restored_at"), f"{field}.restored_at", optional=True)
        assert occurred is not None
        if not period.start <= occurred < period.end:
            raise DataValidationError(
                f"{field}.occurred_at must fall within the analysis period [start, end)"
            )
        if occurred < asset.commissioned_at or (
            asset.retired_at is not None and occurred >= asset.retired_at
        ):
            raise DataValidationError(f"{field} occurred outside the asset's service life")
        if restored is not None and restored < occurred:
            raise DataValidationError(f"{field}.restored_at cannot be earlier than occurred_at")
        failures.append(
            FailureEvent(
                event_id=event_id,
                asset_id=asset_id,
                occurred_at=occurred,
                restored_at=restored,
                severity=_integer(row.get("severity"), f"{field}.severity", minimum=1, maximum=5),
                cause=_string(row.get("cause", "unspecified"), f"{field}.cause"),
            )
        )

    _validate_non_overlapping_failures(failures, assets_by_id, period)
    return Dataset(period, horizon, tuple(assets), tuple(failures))


def _validate_non_overlapping_failures(
    failures: list[FailureEvent], assets: dict[str, Asset], period: AnalysisPeriod
) -> None:
    by_asset: dict[str, list[FailureEvent]] = {}
    for event in failures:
        by_asset.setdefault(event.asset_id, []).append(event)
    for asset_id, events in by_asset.items():
        asset = assets[asset_id]
        ordered = sorted(events, key=lambda event: event.occurred_at)
        previous_end: datetime | None = None
        for event in ordered:
            event_end = min(event.restored_at or period.end, period.end)
            if asset.retired_at is not None:
                event_end = min(event_end, asset.retired_at)
            if previous_end is not None and event.occurred_at < previous_end:
                raise DataValidationError(
                    f"overlapping failure downtime intervals for asset {asset_id!r}"
                )
            previous_end = event_end


def load_dataset(path: str | Path) -> Dataset:
    """Read and validate a UTF-8 JSON dataset from disk."""
    source = Path(path)
    try:
        with source.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except OSError as exc:
        raise DataValidationError(f"cannot read input file {str(source)!r}: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise DataValidationError(f"input file {str(source)!r} is not valid UTF-8") from exc
    except json.JSONDecodeError as exc:
        raise DataValidationError(
            f"invalid JSON in {str(source)!r} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    return dataset_from_dict(raw)
