"""Almacén en memoria de simulaciones (M1; Redis en M3+)."""

from __future__ import annotations

from atlas_schemas.models import ImpactReport

_store: dict[str, ImpactReport] = {}
LAST_NARRATIVE: dict | None = None


def save(report: ImpactReport) -> ImpactReport:
    global LAST_NARRATIVE
    _store[str(report.scenario_instance_id)] = report
    LAST_NARRATIVE = {
        "summary": (report.narrative_context or {}).get("summary"),
        "metrics": {k: v.display for k, v in report.metrics.items()},
        "zones": report.affected_zones,
        "scenario_instance_id": str(report.scenario_instance_id),
    }
    return report


def get(simulation_id: str) -> ImpactReport | None:
    return _store.get(simulation_id)
