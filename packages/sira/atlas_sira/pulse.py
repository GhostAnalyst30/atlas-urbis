"""Agrega observaciones SIRA → pulso por vía + capa de tráfico."""

from __future__ import annotations

from datetime import UTC, datetime

from atlas_city.registry import active_city
from atlas_geo.graph import iter_edges, load_road_graph
from atlas_geo.zones import edge_coordinates
from atlas_schemas.models import Provenance

from atlas_sira.clock import parse_clock
from atlas_sira.models import RoadPulse, SiraPulse, TrafficObservation
from atlas_sira.sources.synthetic import generate_synthetic


def _totals(roads: list[RoadPulse], observations: list[TrafficObservation]) -> dict:
    counts = {"car": 0, "motorcycle": 0, "bus": 0, "truck": 0}
    for road in roads:
        for k, v in road.counts.items():
            counts[k] = counts.get(k, 0) + int(v)
    total = sum(counts.values())
    speeds = [r.mean_speed_kmh for r in roads if r.mean_speed_kmh]
    congs = [r.congestion for r in roads]
    return {
        "vehicles": total,
        "car": counts.get("car", 0),
        "motorcycle": counts.get("motorcycle", 0),
        "bus": counts.get("bus", 0),
        "truck": counts.get("truck", 0),
        "mean_speed_kmh": round(sum(speeds) / len(speeds), 1) if speeds else 0,
        "congestion": round(sum(congs) / len(congs), 3) if congs else 0,
        "density": "high"
        if (sum(congs) / max(len(congs), 1)) >= 0.62
        else "medium"
        if (sum(congs) / max(len(congs), 1)) >= 0.4
        else "low",
        "cameras_active": len({o.camera_id for o in observations if o.camera_id}),
        "videos_processed": 0,
        "analyses": 1,
    }


def _traffic_layer(roads: list[RoadPulse]) -> dict:
    G = load_road_graph()
    by_id = {r.road_id: r for r in roads}
    features = []
    seen: set[str] = set()
    for u, v, _k, data in iter_edges(G):
        rid = data.get("road_id")
        if not rid or rid in seen or rid not in by_id:
            continue
        seen.add(rid)
        coords = edge_coordinates(G, u, v, data)
        if len(coords) < 2:
            continue
        pulse = by_id[rid]
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "road_id": rid,
                    "name": pulse.name,
                    "congestion_index": pulse.congestion,
                    "density": pulse.density,
                    "mean_speed_kmh": pulse.mean_speed_kmh,
                },
                "geometry": {"type": "LineString", "coordinates": coords},
            }
        )
    return {"type": "FeatureCollection", "name": "traffic", "features": features}


def _hotspots(roads: list[RoadPulse], limit: int = 5) -> list[dict]:
    ranked = sorted(roads, key=lambda r: r.congestion, reverse=True)
    return [
        {
            "road_id": r.road_id,
            "name": r.name,
            "congestion": r.congestion,
            "density": r.density,
            "mean_speed_kmh": r.mean_speed_kmh,
        }
        for r in ranked[:limit]
    ]


def congestion_map(pulse: SiraPulse) -> dict[str, float]:
    return {r.road_id: r.congestion for r in pulse.roads}


def build_pulse(t: datetime | str | None = None, observations: list[TrafficObservation] | None = None) -> SiraPulse:
    city = active_city()
    clock = parse_clock(t)
    bundle = generate_synthetic(clock, city.slug)
    roads: list[RoadPulse] = bundle["roads"]
    obs: list[TrafficObservation] = observations if observations is not None else bundle["observations"]

    if observations:
        by_road: dict[str, list[TrafficObservation]] = {}
        for item in observations:
            if item.road_id:
                by_road.setdefault(item.road_id, []).append(item)
        merged: list[RoadPulse] = []
        for road in roads:
            extras = by_road.get(road.road_id)
            if not extras:
                merged.append(road)
                continue
            last = extras[-1]
            merged.append(
                RoadPulse(
                    road_id=road.road_id,
                    name=road.name,
                    congestion=last.congestion,
                    density=last.density,
                    mean_speed_kmh=last.mean_speed_kmh or road.mean_speed_kmh,
                    counts=last.counts or road.counts,
                    vehicles_per_minute=last.vehicles_per_minute,
                )
            )
        roads = merged

    provenance = Provenance.OBSERVED if observations else Provenance.ESTIMATED
    source = "csv" if observations else "synthetic"
    return SiraPulse(
        city_slug=city.slug,
        t=clock,
        source=source,
        observations=obs,
        roads=roads,
        vehicles=bundle["vehicles"],
        signals=bundle["signals"],
        totals=_totals(roads, obs),
        hotspots=_hotspots(roads),
        traffic_layer=_traffic_layer(roads),
        provenance=provenance,
    )


def series(hours: int = 12, road_id: str | None = None) -> dict:
    from datetime import datetime, timedelta

    city = active_city()
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    points = []
    for i in range(hours):
        t = now - timedelta(hours=hours - 1 - i)
        pulse = build_pulse(t)
        if road_id:
            road = next((r for r in pulse.roads if r.road_id == road_id), None)
            points.append(
                {
                    "t": t.isoformat(),
                    "congestion": road.congestion if road else None,
                    "vehicles_per_minute": road.vehicles_per_minute if road else None,
                    "mean_speed_kmh": road.mean_speed_kmh if road else None,
                }
            )
        else:
            points.append(
                {
                    "t": t.isoformat(),
                    "congestion": pulse.totals.get("congestion"),
                    "vehicles": pulse.totals.get("vehicles"),
                    "mean_speed_kmh": pulse.totals.get("mean_speed_kmh"),
                }
            )
    return {"city": city.slug, "road_id": road_id, "points": points}
