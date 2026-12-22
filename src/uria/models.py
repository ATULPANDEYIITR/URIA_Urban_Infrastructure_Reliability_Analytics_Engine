"""Immutable domain models for urban infrastructure reliability analysis."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class AnalysisPeriod:
    """A half-open UTC observation interval: start inclusive, end exclusive."""

    start: datetime
    end: datetime

    @property
    def calendar_hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600.0


@dataclass(frozen=True, slots=True)
class Asset:
    """An infrastructure asset observed during an analysis period."""

    asset_id: str
    name: str
    asset_type: str
    location: str
    criticality: int
    commissioned_at: datetime
    retired_at: datetime | None
    annual_operating_hours: float

    @property
    def operating_fraction(self) -> float:
        return self.annual_operating_hours / 8760.0


@dataclass(frozen=True, slots=True)
class FailureEvent:
    """A failure. An unset restoration time means it remained open at period end."""

    event_id: str
    asset_id: str
    occurred_at: datetime
    restored_at: datetime | None
    severity: int
    cause: str


@dataclass(frozen=True, slots=True)
class Dataset:
    """Validated input data for one reliability analysis."""

    period: AnalysisPeriod
    reliability_horizon_hours: float
    assets: tuple[Asset, ...]
    failures: tuple[FailureEvent, ...]
