"""Fuente sintética — curvas horarias / semanales sobre el grafo vial."""

from __future__ import annotations

import math
from datetime import datetime
from itertools import pairwise

from atlas_city.registry import active_city
from atlas_geo.graph import iter_edges, load_road_graph
from atlas_geo.zones import edge_coordinates, get_road_feature
from atlas_schemas.models import Provenance

from atlas_sira.models import (
    RoadPulse,
    SignalState,
    TrafficObservation,
    VehicleAgent,
    VehicleClass,
)

HEADINGS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")


def hour_factor(dt: datetime, profile: str) -> float:
    h = dt.hour + dt.minute / 60
    wd = dt.weekday()
    commute = math.exp(-((h - 8) ** 2) / 4.5) + math.exp(-((h - 18) ** 2) / 3.2)
    base = 0.28 + 0.62 * commute
    if wd >= 5:
        base *= 0.78
        if profile == "coastal_tourism" and 11 <= h <= 20:
            base = max(base, 0.68)
    if wd == 0 and 17 <= h <= 19:
        base = min(1.0, base * 1.18)
    if 0 <= h < 5:
        base *= 0.35
    return min(1.0, max(0.08, base))


def _density(cong: float) -> str:
    if cong >= 0.62:
        return "high"
    if cong >= 0.4:
        return "medium"
    return "low"


def _point_on_line(coords: list[list[float]], t: float) -> tuple[float, float, float]:
    if len(coords) < 2:
        return 0.0, 0.0, 0.0
    t = t % 1.0
    segs = []
    total = 0.0
    for a, b in pairwise(coords):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1e-9
        segs.append((a, b, length, dx, dy))
        total += length
    target = t * total
    acc = 0.0
    for a, b, length, dx, dy in segs:
        if acc + length >= target:
            u = (target - acc) / length
            heading = math.degrees(math.atan2(dx, dy)) % 360
            return a[0] + dx * u, a[1] + dy * u, heading
        acc += length
    last = coords[-1]
    prev = coords[-2]
    heading = math.degrees(math.atan2(last[0] - prev[0], last[1] - prev[1])) % 360
    return last[0], last[1], heading


def _road_meta(G) -> dict[str, dict]:
    meta: dict[str, dict] = {}
    for u, v, _k, data in iter_edges(G):
        rid = data.get("road_id")
        if not rid or rid in meta:
            continue
        coords = edge_coordinates(G, u, v, data)
        meta[rid] = {
            "name": data.get("name"),
            "lanes": int(data.get("lanes") or 2),
            "highway": str(data.get("highway") or "tertiary"),
            "coords": coords,
        }
    return meta


def _class_mix(cong: float, highway: str) -> dict[str, int]:
    volume = int(8 + cong * 90)
    moto_share = 0.38 if highway in {"residential", "tertiary"} else 0.28
    bus_share = 0.08 if highway in {"primary", "secondary"} else 0.04
    truck_share = 0.06 if highway in {"primary", "trunk"} else 0.03
    moto = int(volume * moto_share)
    bus = max(1, int(volume * bus_share)) if volume > 20 else 0
    truck = max(0, int(volume * truck_share))
    car = max(0, volume - moto - bus - truck)
    return {
        VehicleClass.CAR: car,
        VehicleClass.MOTORCYCLE: moto,
        VehicleClass.BUS: bus,
        VehicleClass.TRUCK: truck,
    }


def _heading_label(deg: float) -> str:
    idx = int((deg + 22.5) // 45) % 8
    return HEADINGS[idx]


def generate_synthetic(t: datetime, city_slug: str | None = None) -> dict:
    city = active_city()
    slug = city_slug or city.slug
    factor = hour_factor(t, city.sira.synthetic_profile)
    G = load_road_graph()
    meta = _road_meta(G)

    roads: list[RoadPulse] = []
    observations: list[TrafficObservation] = []
    vehicles: list[VehicleAgent] = []
    epoch = t.timestamp()

    for rid, info in meta.items():
        hwy = info["highway"]
        if hwy in {"motorway", "trunk", "primary"}:
            base = 0.38
        elif hwy == "secondary":
            base = 0.32
        else:
            base = 0.22
        cong = min(0.95, base * (0.55 + factor) + (4 - min(info["lanes"], 4)) * 0.04)
        counts = _class_mix(cong, hwy)
        speed = max(8.0, 48.0 * (1.0 - cong * 0.72))
        vpm = sum(counts.values()) * (0.6 + factor)
        pulse = RoadPulse(
            road_id=rid,
            name=info["name"],
            congestion=round(cong, 3),
            density=_density(cong),
            mean_speed_kmh=round(speed, 1),
            counts={k.value: v for k, v in counts.items()},
            vehicles_per_minute=round(vpm, 1),
        )
        roads.append(pulse)

        n_agents = max(1, min(12, int(2 + cong * 10)))
        coords = info["coords"]
        if len(coords) >= 2:
            for i in range(n_agents):
                classes = list(VehicleClass)
                cls = classes[i % 4] if i % 7 == 0 else VehicleClass.CAR
                if i % 5 == 0:
                    cls = VehicleClass.MOTORCYCLE
                progress = (epoch / max(18.0, 40.0 - cong * 20) + i * 0.17) % 1.0
                lon, lat, heading = _point_on_line(coords, progress)
                vehicles.append(
                    VehicleAgent(
                        id=f"{rid}-{i}",
                        cls=cls,
                        road_id=rid,
                        lon=lon,
                        lat=lat,
                        heading=heading,
                        speed_kmh=speed,
                    )
                )

    for cam in city.sira.cameras:
        road_pulse = next((r for r in roads if r.road_id == cam.road_id), None)
        if not road_pulse:
            continue
        feat = get_road_feature(cam.road_id) if cam.road_id else None
        coords = (feat or {}).get("geometry", {}).get("coordinates") or [[cam.lon, cam.lat]]
        heading = 90.0
        if len(coords) >= 2:
            _, _, heading = _point_on_line(coords, 0.5)
        observations.append(
            TrafficObservation(
                city_slug=slug,
                camera_id=cam.id,
                road_id=cam.road_id,
                t=t,
                counts=road_pulse.counts,
                vehicles_per_minute=road_pulse.vehicles_per_minute,
                mean_speed_kmh=road_pulse.mean_speed_kmh,
                density=road_pulse.density,
                congestion=road_pulse.congestion,
                dominant_heading=_heading_label(heading),
                provenance=Provenance.ESTIMATED,
            )
        )

    signals: list[SignalState] = []
    from atlas_geo.store import get_signals_collection

    for feat in get_signals_collection().get("features", []):
        props = feat["properties"]
        lon, lat = feat["geometry"]["coordinates"]
        nid = str(props.get("id"))
        phase = int(epoch + hash(nid) % 60) % 60
        if phase < 28:
            state = "green"
        elif phase < 33:
            state = "yellow"
        else:
            state = "red"
        signals.append(
            SignalState(
                id=nid,
                intersection_id=str(props.get("id")).replace("sig_", ""),
                lon=lon,
                lat=lat,
                state=state,
            )
        )

    return {
        "roads": roads,
        "observations": observations,
        "vehicles": vehicles,
        "signals": signals,
        "factor": factor,
    }
