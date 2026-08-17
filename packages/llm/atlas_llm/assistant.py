"""Atlas AI — tools sobre pulso SIRA e ImpactReport. LLM opcional."""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from typing import Any

from atlas_schemas.models import (
    CalibrationStatus,
    Duration,
    DurationUnit,
    ModuleSpec,
    ScenarioPlan,
    TemporalScope,
)
from atlas_simulation.orchestrator import run_scenario
from atlas_sira.pulse import build_pulse


def _pulse_snapshot(t: str | None = None) -> dict:
    pulse = build_pulse(t)
    return {
        "t": pulse.t.isoformat(),
        "totals": pulse.totals,
        "hotspots": pulse.hotspots,
        "source": pulse.source,
        "provenance": pulse.provenance.value,
    }


def _hotspots() -> dict:
    pulse = build_pulse()
    return {"hotspots": pulse.hotspots, "intersections_hint": pulse.hotspots[:3]}


def _run_close(road_id: str | None) -> dict:
    if not road_id:
        return {"error": "no hay vía seleccionada"}
    from atlas_sira.pulse import congestion_map

    plan = ScenarioPlan(
        id=f"ai-close-{road_id}",
        temporal=TemporalScope(duration=Duration(value=2, unit=DurationUnit.HOURS)),
        modules=[ModuleSpec(module="mobility", action="close_road", params={"road_id": road_id})],
        active_dimensions=["mobility"],
        calibration_status=CalibrationStatus.PARTIAL,
    )
    report = run_scenario(plan, congestion_map(build_pulse()))
    return {
        "summary": report.narrative_context.get("summary"),
        "metrics": {k: v.display for k, v in report.metrics.items()},
        "zones": report.affected_zones,
        "scenario_instance_id": str(report.scenario_instance_id),
    }


TOOLS: dict[str, Callable[..., dict]] = {
    "get_pulse": lambda **kw: _pulse_snapshot(kw.get("t")),
    "get_hotspots": lambda **kw: _hotspots(),
    "run_scenario": lambda **kw: _run_close(kw.get("road_id")),
}


def _rule_route(message: str) -> str:
    text = message.lower()
    if re.search(r"cerrar|cierre|pasaría si|que pasa si|qué pasaría", text):
        return "run_scenario"
    if re.search(r"intersec|flujo|hotspot|mayor congest|dónde|donde está", text):
        return "get_hotspots"
    if re.search(r"estudiar|mejorar|zona", text):
        return "get_hotspots"
    return "get_pulse"


def _format(tool: str, data: dict, last_impact: dict | None) -> str:
    if tool == "run_scenario":
        if data.get("error"):
            return "No hay observación de vía seleccionada para simular un cierre. Selecciona una carretera en el mapa."
        return (
            f"{data.get('summary')} "
            f"Métricas: {data.get('metrics')}. Zonas: {', '.join(data.get('zones') or ['—'])}."
        )
    if tool == "get_hotspots":
        spots = data.get("hotspots") or []
        if not spots:
            return "No hay observación de hotspots en el pulso actual."
        lines = [
            f"- {s.get('name') or s.get('road_id')}: {round(float(s.get('congestion', 0)) * 100)}% congestión"
            for s in spots[:5]
        ]
        return "Corredores con mayor congestión ahora:\n" + "\n".join(lines)
    totals = data.get("totals") or {}
    impact_note = ""
    if last_impact:
        impact_note = f" Último escenario: {last_impact.get('summary', '')}"
    return (
        f"Pulso SIRA ({data.get('provenance')}): "
        f"{totals.get('vehicles', 0)} vehículos, "
        f"velocidad media {totals.get('mean_speed_kmh', '—')} km/h, "
        f"congestión {round(float(totals.get('congestion') or 0) * 100)}%.{impact_note}"
    )


def _try_llm(message: str, tool_payload: dict) -> str | None:
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not key:
        return None
    try:
        import httpx
    except ImportError:
        return None
    try:
        system = (
            "Eres Atlas AI. Solo usa los datos JSON del usuario. "
            "Si falta un dato, di que no hay observación. No inventes sensores ni ciudades."
        )
        resp = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json={
                "model": os.getenv("LLM_MODEL", "openai/gpt-4o-mini"),
                "messages": [
                    {"role": "system", "content": system},
                    {
                        "role": "user",
                        "content": f"Pregunta: {message}\nDatos: {tool_payload}",
                    },
                ],
                "max_tokens": 280,
            },
            timeout=20.0,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, OSError, ValueError):
        return None


def answer(
    message: str,
    *,
    road_id: str | None = None,
    last_impact: dict | None = None,
) -> dict[str, Any]:
    text = (message or "").strip()
    if not text:
        return {"reply": "Escribe una pregunta sobre el pulso o un escenario.", "tool": None, "data": {}}
    tool = _rule_route(text)
    payload = TOOLS[tool](road_id=road_id, t=None)
    if tool == "run_scenario" and last_impact and not road_id:
        payload = {"summary": last_impact.get("summary"), "metrics": last_impact.get("metrics"), "zones": last_impact.get("zones")}
        formatted = (
            f"Último impacto disponible: {last_impact.get('summary')} "
            f"No hay una nueva vía seleccionada."
            if last_impact.get("summary")
            else _format(tool, payload, last_impact)
        )
    else:
        formatted = _format(tool, payload, last_impact)
    llm = _try_llm(text, payload)
    return {
        "reply": llm or formatted,
        "tool": tool,
        "data": payload,
        "grounded": True,
        "llm": bool(llm),
    }
