"""ScenarioOrchestrator — Capa 2 mínimo (M1)."""

from __future__ import annotations

from uuid import uuid4

from atlas_schemas.models import (
    CalibrationStatus,
    ImpactReport,
    MetricUnit,
    MetricValue,
    Provenance,
    ScenarioPlan,
)
from atlas_simulation.mobility import (
    MobilityState,
    affected_zones,
    close_road,
    compute_congestion,
    congestion_geojson_layer,
    open_road,
    primary_delta_metrics,
)


def run_scenario(plan: ScenarioPlan) -> ImpactReport:
    state = MobilityState()
    warnings: list[str] = []

    if plan.calibration_status != CalibrationStatus.CALIBRATED:
        warnings.append("Simulación no calibrada para este tipo de evento")

    hours = plan.temporal.duration.value
    if plan.temporal.duration.unit.value == "days":
        hours = plan.temporal.duration.value * 24
    elif plan.temporal.duration.unit.value not in ("hours",):
        warnings.append(
            f"Duración {plan.temporal.duration.value} {plan.temporal.duration.unit} "
            "usa modelo simplificado en M1"
        )

    for mod in plan.modules:
        if mod.module != "mobility":
            continue
        if mod.action == "close_road":
            road_id = mod.params.get("road_id")
            if not road_id:
                raise ValueError("close_road requiere params.road_id")
            close_road(state, str(road_id))
        elif mod.action == "open_road":
            road_id = mod.params.get("road_id")
            if not road_id:
                raise ValueError("open_road requiere params.road_id")
            open_road(state, str(road_id))
        else:
            raise ValueError(f"Acción mobility no soportada en M1: {mod.action}")

    if not state.closed_roads:
        raise ValueError("Escenario sin acciones de movilidad aplicables")

    congestion_delta, trip_delta = primary_delta_metrics(state, hours)
    congestion = compute_congestion(state)
    layer = congestion_geojson_layer(
        congestion,
        base=state.base_congestion,
        closed=state.closed_roads,
    )

    conf = 0.72 if plan.calibration_status == CalibrationStatus.PARTIAL else 0.55
    provenance = (
        Provenance.LEARNED
        if plan.calibration_status == CalibrationStatus.CALIBRATED
        else Provenance.ESTIMATED
    )

    metrics = {
        "congestion_delta": MetricValue(
            value=round(congestion_delta, 3),
            unit=MetricUnit.RATIO,
            display=f"+{congestion_delta * 100:.0f}%",
            confidence=conf,
            range=(round(congestion_delta * 0.7, 3), round(congestion_delta * 1.3, 3)),
            provenance=provenance,
            dimension="mobility",
            assumptions=[
                "demanda base hora pico",
                "sin cierres alternativos adicionales",
                "propagación determinista por grafo vial",
            ],
        ),
        "avg_trip_time_delta": MetricValue(
            value=round(trip_delta, 1),
            unit=MetricUnit.MINUTES,
            display=f"+{trip_delta:.0f} min",
            confidence=max(0.5, conf - 0.08),
            range=(round(trip_delta * 0.75, 1), round(trip_delta * 1.35, 1)),
            provenance=provenance,
            dimension="mobility",
            assumptions=["rutas alternativas por corredores adyacentes"],
        ),
    }

    closed_names = [
        str(state.closed_roads),
    ]

    return ImpactReport(
        scenario_instance_id=uuid4(),
        calibration_status=plan.calibration_status,
        temporal=plan.temporal,
        metrics=metrics,
        geojson_layers=[layer],
        affected_zones=affected_zones(state),
        warnings=warnings,
        narrative_context={
            "closed_roads": list(state.closed_roads),
            "peak_mode": "instant" if hours <= 2 else "accumulated_simple",
            "summary": f"Cierre vial {closed_names[0]} — congestión en alternativas del grafo",
        },
    )
