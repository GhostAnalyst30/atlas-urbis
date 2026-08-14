#!/usr/bin/env python3
"""Genera GeoJSON seed de Cartagena (M0) — reproducible sin OSM."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "seed"
SEED.mkdir(parents=True, exist_ok=True)

# Coordenadas aproximadas — centro histórico y corredores reales
ROADS = [
    {
        "id": "road_pedro_heredia_01",
        "name": "Av. Pedro de Heredia",
        "highway": "primary",
        "lanes": 4,
        "coords": [
            [-75.5420, 10.4235],
            [-75.5380, 10.4180],
            [-75.5340, 10.4120],
            [-75.5380, 10.4150],
        ],
    },
    {
        "id": "road_santander_01",
        "name": "Av. Santander",
        "highway": "primary",
        "lanes": 3,
        "coords": [
            [-75.5510, 10.4250],
            [-75.5450, 10.4200],
            [-75.5380, 10.4150],
        ],
    },
    {
        "id": "road_bocagrande_01",
        "name": "Av. San Martín (Bocagrande)",
        "highway": "secondary",
        "lanes": 2,
        "coords": [
            [-75.5570, 10.4010],
            [-75.5530, 10.3980],
            [-75.5490, 10.3950],
        ],
    },
    {
        "id": "road_malecon_01",
        "name": "Malecón de Bocagrande",
        "highway": "tertiary",
        "lanes": 2,
        "coords": [
            [-75.5590, 10.4025],
            [-75.5550, 10.3995],
            [-75.5510, 10.3965],
        ],
    },
    {
        "id": "road_media_luna_01",
        "name": "Media Luna (Centro)",
        "highway": "tertiary",
        "lanes": 2,
        "coords": [
            [-75.5495, 10.4230],
            [-75.5470, 10.4210],
            [-75.5445, 10.4190],
        ],
    },
    {
        "id": "road_espiritu_santo_01",
        "name": "Calle del Espíritu Santo",
        "highway": "residential",
        "lanes": 1,
        "coords": [
            [-75.5480, 10.4245],
            [-75.5465, 10.4225],
            [-75.5450, 10.4205],
        ],
    },
]

ZONES = [
    {
        "id": "zone_centro_historico",
        "name": "Centro Histórico",
        "polygon": [
            [-75.555, 10.428],
            [-75.540, 10.428],
            [-75.540, 10.415],
            [-75.555, 10.415],
            [-75.555, 10.428],
        ],
    },
    {
        "id": "zone_bocagrande",
        "name": "Bocagrande",
        "polygon": [
            [-75.562, 10.405],
            [-75.548, 10.405],
            [-75.548, 10.392],
            [-75.562, 10.392],
            [-75.562, 10.405],
        ],
    },
    {
        "id": "zone_getsemani",
        "name": "Getsemaní",
        "polygon": [
            [-75.552, 10.422],
            [-75.544, 10.422],
            [-75.544, 10.416],
            [-75.552, 10.416],
            [-75.552, 10.422],
        ],
    },
]

def _square(lon: float, lat: float, d: float = 0.00018) -> list[list[list[float]]]:
    return [[
        [lon - d, lat - d],
        [lon + d, lat - d],
        [lon + d, lat + d],
        [lon - d, lat + d],
        [lon - d, lat - d],
    ]]


BUILDINGS = [
    {"id": "bld_torre_bocagrande", "name": "Torre Bocagrande", "height_m": 45, "polygon": _square(-75.554, 10.399)},
    {"id": "bld_convention", "name": "Centro de Convenciones", "height_m": 28, "polygon": _square(-75.552, 10.401, 0.00025)},
    {"id": "bld_clock_tower", "name": "Torre del Reloj", "height_m": 12, "polygon": _square(-75.549, 10.422, 0.00012)},
]

POIS = [
    {"id": "poi_port", "name": "Puerto de Cartagena", "category": "port", "point": [-75.538, 10.408]},
    {"id": "poi_airport", "name": "Aeropuerto R. Núñez", "category": "transport", "point": [-75.513, 10.442]},
    {"id": "poi_plaza_bolivar", "name": "Plaza de Bolívar", "category": "landmark", "point": [-75.551, 10.422]},
]


def roads_fc() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "id": r["id"],
                    "name": r["name"],
                    "highway": r["highway"],
                    "lanes": r["lanes"],
                },
                "geometry": {"type": "LineString", "coordinates": r["coords"]},
            }
            for r in ROADS
        ],
    }


def zones_fc() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"id": z["id"], "name": z["name"]},
                "geometry": {"type": "Polygon", "coordinates": [z["polygon"]]},
            }
            for z in ZONES
        ],
    }


def buildings_fc() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "id": b["id"],
                    "name": b["name"],
                    "height_m": b["height_m"],
                },
                "geometry": {"type": "Polygon", "coordinates": b["polygon"]},
            }
            for b in BUILDINGS
        ],
    }


def pois_fc() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "id": p["id"],
                    "name": p["name"],
                    "category": p["category"],
                },
                "geometry": {"type": "Point", "coordinates": p["point"]},
            }
            for p in POIS
        ],
    }


def main() -> None:
    for name, data in [
        ("roads.geojson", roads_fc()),
        ("zones.geojson", zones_fc()),
        ("buildings.geojson", buildings_fc()),
        ("pois.geojson", pois_fc()),
    ]:
        path = SEED / name
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
