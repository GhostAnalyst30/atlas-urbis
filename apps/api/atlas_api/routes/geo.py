"""Rutas REST — Capa 1 Gemelo Digital."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from atlas_api.geo_repository import (
    data_source_info,
    get_buildings_collection,
    get_pois_collection,
    get_road_by_id,
    get_roads_collection,
    get_zones_collection,
    list_layers,
)
from atlas_geo.graph import graph_stats

router = APIRouter(prefix="/api", tags=["geo"])


@router.get("/roads")
def list_roads(
    min_lon: float | None = None,
    min_lat: float | None = None,
    max_lon: float | None = None,
    max_lat: float | None = None,
):
    bbox = None
    if all(v is not None for v in (min_lon, min_lat, max_lon, max_lat)):
        bbox = (min_lon, min_lat, max_lon, max_lat)
    return get_roads_collection(bbox)


@router.get("/roads/{road_id}")
def get_road(road_id: str):
    road = get_road_by_id(road_id)
    if not road:
        raise HTTPException(status_code=404, detail=f"Vía no encontrada: {road_id}")
    return road


@router.get("/zones")
def list_zones():
    return get_zones_collection()


@router.get("/buildings")
def list_buildings(limit: int = Query(default=500, le=5000)):
    fc = get_buildings_collection()
    features = fc.get("features", [])[:limit]
    return {"type": "FeatureCollection", "features": features}


@router.get("/pois")
def list_pois():
    return get_pois_collection()


@router.get("/layers")
def get_layers():
    return {"layers": list_layers(), "meta": data_source_info()}


@router.get("/graph/stats")
def get_graph_stats():
    """Grafo vial materializado (NetworkX) — gate Capa 1."""
    return graph_stats()
