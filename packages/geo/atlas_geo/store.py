"""Colecciones GeoJSON — seed o PostGIS según USE_GEOJSON_FALLBACK."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from atlas_geo.env import SEED_DIR, use_geojson_fallback


@lru_cache
def _load_geojson(name: str) -> dict[str, Any]:
    path = SEED_DIR / name
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _filter_bbox(fc: dict[str, Any], bbox: tuple[float, float, float, float]) -> dict[str, Any]:
    min_lon, min_lat, max_lon, max_lat = bbox
    filtered = []
    for feat in fc.get("features", []):
        geom = feat.get("geometry") or {}
        coords = geom.get("coordinates")
        if not coords:
            continue
        lon, lat = _first_point(geom["type"], coords)
        if lon is None:
            continue
        if min_lon <= lon <= max_lon and min_lat <= lat <= max_lat:
            filtered.append(feat)
    return {"type": "FeatureCollection", "features": filtered}


def _first_point(gtype: str, coords) -> tuple[float | None, float | None]:
    if gtype == "Point":
        return coords[0], coords[1]
    if gtype == "LineString":
        return coords[0][0], coords[0][1]
    if gtype in {"Polygon", "MultiLineString"}:
        ring = coords[0]
        return ring[0][0], ring[0][1]
    if gtype == "MultiPolygon":
        return coords[0][0][0][0], coords[0][0][0][1]
    return None, None


def get_roads_collection(
    bbox: tuple[float, float, float, float] | None = None,
    zoom: int | None = None,
) -> dict[str, Any]:
    if not use_geojson_fallback():
        from atlas_geo import postgis

        if bbox is None:
            raise ValueError("bbox requerido en modo PostGIS")
        return postgis.roads_by_bbox(bbox, zoom)
    fc = _load_geojson("roads.geojson")
    return _filter_bbox(fc, bbox) if bbox else fc


def get_road_by_id(road_id: str) -> dict[str, Any] | None:
    if not use_geojson_fallback():
        from atlas_geo import postgis

        return postgis.road_by_id(road_id)
    for feat in _load_geojson("roads.geojson").get("features", []):
        if feat.get("properties", {}).get("id") == road_id:
            return feat
    return None


def get_buildings_collection(
    bbox: tuple[float, float, float, float] | None = None,
    zoom: int | None = None,
    limit: int = 500,
) -> dict[str, Any]:
    if not use_geojson_fallback():
        from atlas_geo import postgis

        if bbox is None:
            raise ValueError("bbox requerido en modo PostGIS")
        return postgis.buildings_by_bbox(bbox, zoom, limit)
    fc = _load_geojson("buildings.geojson")
    features = fc.get("features", [])[:limit]
    out = {"type": "FeatureCollection", "features": features}
    return _filter_bbox(out, bbox) if bbox else out


def get_zones_collection() -> dict[str, Any]:
    if not use_geojson_fallback():
        from atlas_geo import postgis

        return postgis.zones_collection()
    return _load_geojson("zones.geojson")


def get_pois_collection(
    bbox: tuple[float, float, float, float] | None = None,
) -> dict[str, Any]:
    if not use_geojson_fallback():
        from atlas_geo import postgis

        return postgis.pois_by_bbox(bbox)
    fc = _load_geojson("pois.geojson")
    return _filter_bbox(fc, bbox) if bbox else fc


def list_layers() -> list[dict[str, str]]:
    source = "seed" if use_geojson_fallback() else "postgis"
    return [
        {"id": "roads", "name": "Vías", "type": "line", "source": source},
        {"id": "buildings", "name": "Edificios", "type": "polygon", "source": source},
        {"id": "zones", "name": "Zonas", "type": "polygon", "source": source},
        {"id": "pois", "name": "POIs", "type": "point", "source": source},
    ]


def data_source_info() -> dict[str, Any]:
    from atlas_geo.env import use_geojson_fallback as fallback

    return {
        "mode": "geojson_fallback" if fallback() else "postgis",
        "crs": os_city_crs(),
        "city": os_city_slug(),
        "center": {"lat": os_city_lat(), "lon": os_city_lon()},
        "tiles": not fallback(),
    }


def os_city_crs() -> str:
    import os

    return os.getenv("CITY_CRS", "EPSG:9377")


def os_city_slug() -> str:
    import os

    return os.getenv("CITY_SLUG", "cartagena")


def os_city_lat() -> float:
    import os

    return float(os.getenv("CITY_CENTER_LAT", "10.423"))


def os_city_lon() -> float:
    import os

    return float(os.getenv("CITY_CENTER_LON", "-75.548"))
