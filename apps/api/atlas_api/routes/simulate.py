"""Rutas de simulación — Capa 2 M1."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from atlas_api.simulation_store import get, save
from atlas_schemas.models import ImpactReport, ScenarioPlan
from atlas_simulation.orchestrator import run_scenario

router = APIRouter(prefix="/api/simulate", tags=["simulation"])


@router.post("", response_model=ImpactReport)
def create_simulation(plan: ScenarioPlan):
    try:
        report = run_scenario(plan)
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
