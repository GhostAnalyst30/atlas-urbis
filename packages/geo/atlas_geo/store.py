"""Colecciones GeoJSON — seed o PostGIS según USE_GEOJSON_FALLBACK."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from atlas_geo.env import seed_dir, use_geojson_fallback


@lru_cache
def _load_geojson(name: str) -> dict[str, Any]:
    from atlas_geo.env import ROOT

    path = seed_dir() / name
    if not path.exists():
        fallback = ROOT / "data" / "seed" / name
        path = fallback if fallback.exists() else path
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
    fc = _enrich_roads(_load_geojson("roads.geojson"))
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


def _road_class(highway: str) -> str:
    if highway in {"motorway", "trunk", "primary"}:
        return "principal"
    if highway == "secondary":
        return "secundaria"
    if highway == "tertiary":
        return "calle"
    return "calle"


def _enrich_roads(fc: dict[str, Any]) -> dict[str, Any]:
    for feat in fc.get("features", []):
        props = feat.setdefault("properties", {})
        hwy = str(props.get("highway") or "tertiary")
        props.setdefault("road_class", _road_class(hwy))
    return fc


def get_intersections_collection() -> dict[str, Any]:
    from atlas_geo.graph import load_road_graph

    G = load_road_graph()
    features = []
    for node, data in G.nodes(data=True):
        deg = int(G.degree(node))
        if deg < 2:
            continue
        lon = float(data.get("lon") or data.get("x") or 0)
        lat = float(data.get("lat") or data.get("y") or 0)
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "id": str(node),
                    "degree": deg,
                    "kind": "intersection" if deg >= 3 else "junction",
                },
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
            }
        )
    return {"type": "FeatureCollection", "features": features}


def get_signals_collection() -> dict[str, Any]:
    fc = get_intersections_collection()
    signals = []
    for feat in fc.get("features", []):
        if int(feat["properties"].get("degree") or 0) < 3:
            continue
        props = dict(feat["properties"])
        props["id"] = f"sig_{props['id']}"
        props["kind"] = "signal"
        signals.append({"type": "Feature", "properties": props, "geometry": feat["geometry"]})
    return {"type": "FeatureCollection", "features": signals}


def get_cameras_collection() -> dict[str, Any]:
    try:
        from atlas_city.registry import active_city

        cameras = active_city().sira.cameras
    except (ImportError, FileNotFoundError, OSError):
        cameras = []
    features = [
        {
            "type": "Feature",
            "properties": {
                "id": cam.id,
                "name": cam.name,
                "road_id": cam.road_id,
                "kind": "camera",
            },
            "geometry": {"type": "Point", "coordinates": [cam.lon, cam.lat]},
        }
        for cam in cameras
    ]
    return {"type": "FeatureCollection", "features": features}


def list_layers() -> list[dict[str, str]]:
    source = "seed" if use_geojson_fallback() else "postgis"
    return [
        {"id": "roads", "name": "Vías", "type": "line", "source": source},
        {"id": "buildings", "name": "Edificios", "type": "polygon", "source": source},
        {"id": "zones", "name": "Zonas", "type": "polygon", "source": source},
        {"id": "pois", "name": "POIs", "type": "point", "source": source},
        {"id": "intersections", "name": "Intersecciones", "type": "point", "source": "graph"},
        {"id": "signals", "name": "Semáforos", "type": "point", "source": "derived"},
        {"id": "cameras", "name": "Cámaras SIRA", "type": "point", "source": "city"},
    ]


def data_source_info() -> dict[str, Any]:
    from atlas_geo.env import use_geojson_fallback as fallback

    try:
        from atlas_city.registry import active_city

        city = active_city()
        crs = city.crs
        slug = city.slug
        lat, lon = city.center.lat, city.center.lon
        pitch = city.pitch
        zoom = city.zoom
        bbox = city.bbox.model_dump()
        name = city.name
    except (ImportError, FileNotFoundError, OSError, ValueError):
        crs, slug, lat, lon = os_city_crs(), os_city_slug(), os_city_lat(), os_city_lon()
        pitch, zoom, bbox, name = 52.0, 14.0, {}, slug

    return {
        "mode": "geojson_fallback" if fallback() else "postgis",
        "crs": crs,
        "city": slug,
        "city_name": name,
        "center": {"lat": lat, "lon": lon},
        "pitch": pitch,
        "zoom": zoom,
        "bbox": bbox,
        "tiles": not fallback(),
    }


def os_city_crs() -> str:
    import os

    try:
        from atlas_city.registry import active_city

        return active_city().crs
    except (ImportError, FileNotFoundError, OSError, ValueError):
        return os.getenv("CITY_CRS", "EPSG:9377")


def os_city_slug() -> str:
    import os

    return os.getenv("CITY_SLUG", "cartagena")


def os_city_lat() -> float:
    import os

    try:
        from atlas_city.registry import active_city

        return active_city().center.lat
    except (ImportError, FileNotFoundError, OSError, ValueError):
        return float(os.getenv("CITY_CENTER_LAT", "10.423"))


def os_city_lon() -> float:
    import os

    try:
        from atlas_city.registry import active_city

        return active_city().center.lon
    except (ImportError, FileNotFoundError, OSError, ValueError):
        return float(os.getenv("CITY_CENTER_LON", "-75.548"))
