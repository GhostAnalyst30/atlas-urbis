"""Modelos de dominio Atlas Urbis — alineados con PLAN_3 §4."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


class DurationUnit(StrEnum):
    HOURS = "hours"
    DAYS = "days"
    MONTHS = "months"
    YEARS = "years"


class Frequency(StrEnum):
    ONCE = "once"
    DAILY = "daily"
    WEEKLY = "weekly"
    SEASONAL = "seasonal"


class CalibrationStatus(StrEnum):
    UNCALIBRATED = "uncalibrated"
    PARTIAL = "partial"
    CALIBRATED = "calibrated"


class Provenance(StrEnum):
    OBSERVED = "observed"
    ESTIMATED = "estimated"
    LEARNED = "learned"
    ADMIN_VERIFIED = "admin_verified"


class MetricUnit(StrEnum):
    RATIO = "ratio"
    MINUTES = "minutes"
    COUNT = "count"
    DB = "db"
    INDEX = "index"


class Duration(BaseModel):
    value: float = Field(ge=0)
    unit: DurationUnit


class TemporalScope(BaseModel):
    """Obligatorio en todo ScenarioPlan desde M0."""

    duration: Duration
    frequency: Frequency = Frequency.ONCE
    start: datetime | None = None
    recurrence: str | None = None

    def is_long_horizon(self) -> bool:
        if self.duration.unit == DurationUnit.YEARS:
            return self.duration.value >= 1
        if self.duration.unit == DurationUnit.MONTHS:
            return self.duration.value >= 2
        return False


class ModuleSpec(BaseModel):
    module: str
    action: str
    params: dict[str, Any] = Field(default_factory=dict)


class ScenarioPlan(BaseModel):
    id: str
    temporal: TemporalScope
    modules: list[ModuleSpec]
    active_dimensions: list[str]
    calibration_status: CalibrationStatus = CalibrationStatus.UNCALIBRATED
    template_id: str | None = None

    @model_validator(mode="after")
    def reject_long_horizon_if_uncalibrated(self) -> ScenarioPlan:
        if self.temporal.is_long_horizon() and self.calibration_status != CalibrationStatus.CALIBRATED:
            raise ValueError(
                "Proyecciones ≥2 meses o multi-año requieren calibration_status=calibrated"
            )
        return self


class MetricValue(BaseModel):
    value: float
    unit: MetricUnit
    display: str
    confidence: float = Field(ge=0, le=1)
    range: tuple[float, float]
    provenance: Provenance
    dimension: str
    assumptions: list[str] = Field(default_factory=list)

    @field_validator("range")
    @classmethod
    def range_has_two_values(cls, v: tuple[float, float]) -> tuple[float, float]:
        if len(v) != 2:
            raise ValueError("range debe tener exactamente 2 valores")
        return v


class ImpactReport(BaseModel):
    scenario_instance_id: UUID
    calibration_status: CalibrationStatus
    temporal: TemporalScope
    metrics: dict[str, MetricValue]
    geojson_layers: list[dict[str, Any]]
    affected_zones: list[str]
    warnings: list[str] = Field(default_factory=list)
    narrative_context: dict[str, Any] = Field(default_factory=dict)
