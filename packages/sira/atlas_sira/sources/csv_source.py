"""CSV → TrafficObservation (mismo contrato que sintético y YOLO)."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime

from atlas_schemas.models import Provenance

from atlas_sira.clock import parse_clock
from atlas_sira.models import TrafficObservation

CLASS_COLS = ("car", "motorcycle", "bus", "truck")


def parse_csv(text: str, city_slug: str) -> list[TrafficObservation]:
    reader = csv.DictReader(io.StringIO(text))
    rows: list[TrafficObservation] = []
    for raw in reader:
        counts = {k: int(float(raw.get(k) or 0)) for k in CLASS_COLS}
        total = sum(counts.values())
        cong = float(raw.get("congestion") or 0)
        if not cong and total:
            cong = min(0.95, total / 140)
        density = "high" if cong >= 0.62 else "medium" if cong >= 0.4 else "low"
        t_raw = raw.get("t") or raw.get("timestamp")
        t = parse_clock(t_raw) if t_raw else datetime.now(UTC)
        speed = raw.get("mean_speed_kmh") or raw.get("speed")
        rows.append(
            TrafficObservation(
                city_slug=city_slug,
                camera_id=raw.get("camera_id") or None,
                road_id=raw.get("road_id") or None,
                intersection_id=raw.get("intersection_id") or None,
                t=t,
                counts=counts,
                vehicles_per_minute=float(raw.get("vehicles_per_minute") or total),
                mean_speed_kmh=float(speed) if speed else None,
                density=density,  # type: ignore[arg-type]
                congestion=min(1.0, max(0.0, cong)),
                dominant_heading=raw.get("dominant_heading") or None,
                provenance=Provenance.ESTIMATED,
            )
        )
    return rows
