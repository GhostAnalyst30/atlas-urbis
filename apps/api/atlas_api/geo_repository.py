"""Repositorio de datos geoespaciales — GeoJSON fallback o PostGIS."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from atlas_api.config import settings

ROOT = Path(__file__).resolve().parents[3]
SEED_DIR = ROOT / "data" / "seed"


@lru_cache
def _load_geojson(name: str) -> dict[str, Any]:
    path = SEED_DIR / name
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    return json.loads(path.read_text(encoding="utf-8"))


def get_roads_collection(bbox: tuple[float, float, float, float] | None = None) -> dict[str, Any]:
    fc = _load_geojson("roads.geojson")
    if not bbox:
        return fc
    min_lon, min_lat, max_lon, max_lat = bbox
    filtered = []
    for feat in fc.get("features", []):
        coords = feat.get("geometry", {}).get("coordinates", [])
        if not coords:
            continue
        lon, lat = coords[0] if feat["geometry"]["type"] == "LineString" else coords[0]
        if min_lon <= lon <= max_lon and min_lat <= lat <= max_lat:
            filtered.append(feat)
    return {"type": "FeatureCollection", "features": filtered}


def get_road_by_id(road_id: str) -> dict[str, Any] | None:
    fc = _load_geojson("roads.geojson")
    for feat in fc.get("features", []):
        if feat.get("properties", {}).get("id") == road_id:
            return feat
    return None


def get_zones_collection() -> dict[str, Any]:
    return _load_geojson("zones.geojson")


def get_buildings_collection() -> dict[str, Any]:
    return _load_geojson("buildings.geojson")


def get_pois_collection() -> dict[str, Any]:
    return _load_geojson("pois.geojson")


def list_layers() -> list[dict[str, str]]:
    return [
        {"id": "roads", "name": "Vías", "type": "line", "source": "seed"},
        {"id": "buildings", "name": "Edificios", "type": "polygon", "source": "seed"},
        {"id": "zones", "name": "Zonas", "type": "polygon", "source": "seed"},
        {"id": "pois", "name": "POIs", "type": "point", "source": "seed"},
    ]


def data_source_info() -> dict[str, Any]:
    return {
        "mode": "geojson_fallback" if settings.use_geojson_fallback else "postgis",
        "crs": settings.city_crs,
        "city": settings.city_slug,
        "center": {"lat": settings.city_center_lat, "lon": settings.city_center_lon},
    }
