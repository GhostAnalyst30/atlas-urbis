"""Rutas de simulación — what-if sobre pulso SIRA."""

from __future__ import annotations

from atlas_schemas.models import ImpactReport, ScenarioPlan
from atlas_simulation.orchestrator import run_scenario
from atlas_sira.pulse import build_pulse, congestion_map
from fastapi import APIRouter, HTTPException, Query
from pydantic import ValidationError

from atlas_api.simulation_store import get, save

router = APIRouter(prefix="/api/simulate", tags=["simulation"])


@router.post("", response_model=ImpactReport)
def create_simulation(plan: ScenarioPlan, at: str | None = Query(default=None)):
    try:
        pulse = build_pulse(at)
        report = run_scenario(plan, congestion_map(pulse))
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return save(report)


@router.get("/{simulation_id}", response_model=ImpactReport)
def read_simulation(simulation_id: str):
    report = get(simulation_id)
    if not report:
        raise HTTPException(status_code=404, detail="Simulación no encontrada")
    return report
