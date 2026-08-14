"""Tests MobilityModule — M1."""

import pytest
from atlas_schemas.models import (
    CalibrationStatus,
    Duration,
    DurationUnit,
    ModuleSpec,
    ScenarioPlan,
    TemporalScope,
)
from atlas_simulation.mobility import MobilityState, close_road, compute_congestion, open_road
from atlas_simulation.orchestrator import run_scenario


def test_close_primary_road_raises_alternatives():
    state = MobilityState()
    close_road(state, "road_pedro_heredia_01")
    levels = compute_congestion(state)
    assert levels["road_pedro_heredia_01"] == 1.0
    alt_boost = [
        levels[rid]
        for rid in ("road_santander_01", "road_media_luna_01")
        if rid in levels
    ]
    assert any(v > 0.4 for v in alt_boost)


def test_open_road_restores():
    state = MobilityState()
    close_road(state, "road_pedro_heredia_01")
    open_road(state, "road_pedro_heredia_01")
    levels = compute_congestion(state)
    assert levels["road_pedro_heredia_01"] < 0.6


def test_orchestrator_impact_report_complete():
    plan = ScenarioPlan(
        id="test-close",
        temporal=TemporalScope(duration=Duration(value=2, unit=DurationUnit.HOURS)),
        modules=[
            ModuleSpec(module="mobility", action="close_road", params={"road_id": "road_pedro_heredia_01"})
        ],
        active_dimensions=["mobility"],
        calibration_status=CalibrationStatus.PARTIAL,
    )
    report = run_scenario(plan)
    assert report.metrics["congestion_delta"].confidence > 0
    assert report.metrics["congestion_delta"].range
    assert len(report.geojson_layers) == 1
    assert report.geojson_layers[0]["features"]
    ids = {f["properties"]["road_id"] for f in report.geojson_layers[0]["features"]}
    assert "road_pedro_heredia_01" in ids
    assert "road_bocagrande_01" not in ids


def test_reject_years_uncalibrated():
    with pytest.raises(ValueError, match="calibration_status=calibrated"):
        ScenarioPlan(
            id="bad",
            temporal=TemporalScope(duration=Duration(value=2, unit=DurationUnit.YEARS)),
            modules=[],
            active_dimensions=["mobility"],
            calibration_status=CalibrationStatus.UNCALIBRATED,
        )
