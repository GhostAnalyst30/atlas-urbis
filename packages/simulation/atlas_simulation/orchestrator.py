"""ScenarioOrchestrator — what-if de movilidad sobre pulso SIRA."""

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


def _has_actions(state: MobilityState) -> bool:
    return bool(
        state.closed_roads
        or abs(state.demand_scale - 1.0) > 1e-6
        or state.capacity_overrides
        or state.extra_signals
    )


def _apply_modules(plan: ScenarioPlan, state: MobilityState) -> None:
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
        elif mod.action == "scale_demand":
            factor = float(mod.params.get("factor") or 1.2)
            state.demand_scale = max(0.1, min(3.0, factor))
        elif mod.action == "change_capacity":
            road_id = mod.params.get("road_id")
            lanes = mod.params.get("lanes")
            if not road_id or lanes is None:
                raise ValueError("change_capacity requiere params.road_id y params.lanes")
            state.capacity_overrides[str(road_id)] = max(1, int(lanes))
        elif mod.action == "add_signal":
            target = mod.params.get("road_id") or mod.params.get("intersection_id")
            if not target:
                raise ValueError("add_signal requiere params.road_id o intersection_id")
            state.extra_signals.add(str(target))
        elif mod.action == "add_transit_route":
            raise ValueError("add_transit_route no calibrado en este MVP")
        else:
            raise ValueError(f"Acción mobility no soportada: {mod.action}")


def _narrative(state: MobilityState, congestion_delta: float) -> str:
    bits = []
    if state.closed_roads:
        bits.append(f"cierre de {', '.join(sorted(state.closed_roads))}")
    if abs(state.demand_scale - 1.0) > 1e-6:
        pct = (state.demand_scale - 1.0) * 100
        bits.append(f"demanda {pct:+.0f}%")
    if state.capacity_overrides:
        bits.append("cambio de capacidad")
    if state.extra_signals:
        bits.append("semáforo añadido")
    action = "; ".join(bits) or "sin cambio"
    if congestion_delta >= 0:
        return (
            f"El {action} podría incrementar la congestión de las vías adyacentes "
            f"(Δ {congestion_delta * 100:.0f}%)."
        )
    return f"El {action} podría aliviar la red (Δ {congestion_delta * 100:.0f}%)."


def run_scenario(
    plan: ScenarioPlan,
    base_congestion: dict[str, float] | None = None,
) -> ImpactReport:
    state = MobilityState(base_congestion=dict(base_congestion or {}))
    warnings: list[str] = []

    if plan.calibration_status != CalibrationStatus.CALIBRATED:
        warnings.append("Simulación no calibrada para este tipo de evento")

    hours = plan.temporal.duration.value
    if plan.temporal.duration.unit.value == "days":
        hours = plan.temporal.duration.value * 24
    elif plan.temporal.duration.unit.value not in ("hours",):
        warnings.append(
            f"Duración {plan.temporal.duration.value} {plan.temporal.duration.unit} "
            "usa modelo simplificado"
        )

    _apply_modules(plan, state)
    if not _has_actions(state):
        raise ValueError("Escenario sin acciones de movilidad aplicables")

    congestion_delta, trip_delta = primary_delta_metrics(state, hours)
    congestion = compute_congestion(state)
    include_all = not bool(state.closed_roads) or abs(state.demand_scale - 1.0) > 1e-6
    layer = congestion_geojson_layer(
        congestion,
        base=state.base_congestion,
        closed=state.closed_roads,
        include_all=include_all,
    )

    conf = 0.72 if plan.calibration_status == CalibrationStatus.PARTIAL else 0.55
    provenance = (
        Provenance.LEARNED
        if plan.calibration_status == CalibrationStatus.CALIBRATED
        else Provenance.ESTIMATED
    )
    sign = "+" if congestion_delta >= 0 else ""
    trip_sign = "+" if trip_delta >= 0 else ""

    metrics = {
        "congestion_delta": MetricValue(
            value=round(congestion_delta, 3),
            unit=MetricUnit.RATIO,
            display=f"{sign}{congestion_delta * 100:.0f}%",
            confidence=conf,
            range=(round(congestion_delta * 0.7, 3), round(congestion_delta * 1.3, 3)),
            provenance=provenance,
            dimension="mobility",
            assumptions=[
                "pulso SIRA como demanda base" if base_congestion else "demanda base hora pico",
                "propagación determinista por grafo vial",
                "modelo de reglas (no microsimulación)",
            ],
        ),
        "avg_trip_time_delta": MetricValue(
            value=round(trip_delta, 1),
            unit=MetricUnit.MINUTES,
            display=f"{trip_sign}{trip_delta:.0f} min",
            confidence=max(0.5, conf - 0.08),
            range=(round(trip_delta * 0.75, 1), round(trip_delta * 1.35, 1)),
            provenance=provenance,
            dimension="mobility",
            assumptions=["rutas alternativas por corredores adyacentes"],
        ),
    }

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
            "demand_scale": state.demand_scale,
            "capacity_overrides": state.capacity_overrides,
            "extra_signals": list(state.extra_signals),
            "peak_mode": "instant" if hours <= 2 else "accumulated_simple",
            "summary": _narrative(state, congestion_delta),
        },
    )
