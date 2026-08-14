"""Almacén en memoria de simulaciones (M1; Redis en M3+)."""

from __future__ import annotations

from atlas_schemas.models import ImpactReport

_store: dict[str, ImpactReport] = {}


def save(report: ImpactReport) -> ImpactReport:
    _store[str(report.scenario_instance_id)] = report
    return report


def get(simulation_id: str) -> ImpactReport | None:
    return _store.get(simulation_id)
