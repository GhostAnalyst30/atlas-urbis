"""Tests de validación de schemas — casos borde PLAN_3."""

import pytest
from atlas_schemas.models import (
    CalibrationStatus,
    Duration,
    DurationUnit,
    MetricUnit,
    MetricValue,
    Provenance,
    ScenarioPlan,
    TemporalScope,
)


def test_temporal_scope_required():
    ts = TemporalScope(duration=Duration(value=2, unit=DurationUnit.HOURS))
    assert ts.duration.unit == DurationUnit.HOURS


def test_scenario_rejects_years_if_uncalibrated():
    with pytest.raises(ValueError, match="calibration_status=calibrated"):
        ScenarioPlan(
            id="test-1",
            temporal=TemporalScope(duration=Duration(value=2, unit=DurationUnit.YEARS)),
            modules=[],
            active_dimensions=["mobility"],
            calibration_status=CalibrationStatus.UNCALIBRATED,
        )


def test_metric_value_complete():
    mv = MetricValue(
        value=0.18,
        unit=MetricUnit.RATIO,
        display="+18%",
        confidence=0.72,
        range=(0.12, 0.24),
        provenance=Provenance.ESTIMATED,
        dimension="mobility",
        assumptions=["demanda base hora pico"],
    )
    assert mv.display == "+18%"


def test_scenario_plan_valid_close_road():
    plan = ScenarioPlan(
        id="close-pedro-heredia",
        temporal=TemporalScope(duration=Duration(value=2, unit=DurationUnit.HOURS)),
        modules=[
            {
                "module": "mobility",
                "action": "close_road",
                "params": {"road_id": "road_pedro_heredia_01"},
            }
        ],
        active_dimensions=["mobility", "infrastructure"],
        calibration_status=CalibrationStatus.PARTIAL,
    )
    assert plan.modules[0].action == "close_road"
