"""Rutas REST — Capa 1 Gemelo Digital."""

from __future__ import annotations

from atlas_geo.env import use_geojson_fallback
from atlas_geo.graph import graph_stats
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from atlas_api.geo_repository import (
    data_source_info,
    get_buildings_collection,
    get_cameras_collection,
    get_intersections_collection,
    get_pois_collection,
    get_road_by_id,
    get_roads_collection,
    get_signals_collection,
    get_zones_collection,
    list_layers,
    render_tile,
)

router = APIRouter(prefix="/api", tags=["geo"])


def _bbox(
    min_lon: float | None,
    min_lat: float | None,
    max_lon: float | None,
    max_lat: float | None,
    required: bool,
) -> tuple[float, float, float, float] | None:
    values = (min_lon, min_lat, max_lon, max_lat)
    if all(v is not None for v in values):
        return values  # type: ignore[return-value]
    if required:
        raise HTTPException(
            status_code=400,
            detail="bbox requerido: min_lon, min_lat, max_lon, max_lat",
        )
    return None


@router.get("/roads")
def list_roads(
    min_lon: float | None = None,
    min_lat: float | None = None,
    max_lon: float | None = None,
    max_lat: float | None = None,
    z: int | None = Query(default=None, ge=0, le=22),
):
    bbox = _bbox(min_lon, min_lat, max_lon, max_lat, required=not use_geojson_fallback())
    try:
        return get_roads_collection(bbox, z)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/roads/{road_id}")
def get_road(road_id: str):
    from atlas_geo.zones import get_road_feature

    road = get_road_by_id(road_id) or get_road_feature(road_id)
    if not road:
        raise HTTPException(status_code=404, detail=f"Vía no encontrada: {road_id}")
    return road


@router.get("/zones")
def list_zones():
    return get_zones_collection()


@router.get("/buildings")
def list_buildings(
    limit: int = Query(default=500, le=5000),
    min_lon: float | None = None,
    min_lat: float | None = None,
    max_lon: float | None = None,
    max_lat: float | None = None,
    z: int | None = Query(default=None, ge=0, le=22),
):
    bbox = _bbox(min_lon, min_lat, max_lon, max_lat, required=not use_geojson_fallback())
    try:
        return get_buildings_collection(bbox, z, limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/pois")
def list_pois(
    min_lon: float | None = None,
    min_lat: float | None = None,
    max_lon: float | None = None,
    max_lat: float | None = None,
):
    bbox = _bbox(min_lon, min_lat, max_lon, max_lat, required=False)
    return get_pois_collection(bbox)


@router.get("/intersections")
def list_intersections():
    return get_intersections_collection()


@router.get("/signals")
def list_signals():
    return get_signals_collection()


@router.get("/cameras")
def list_cameras():
    return get_cameras_collection()


@router.get("/layers")
def get_layers():
    return {"layers": list_layers(), "meta": data_source_info()}


@router.get("/graph/stats")
def get_graph_stats():
    """Grafo vial materializado (NetworkX) — gate Capa 1."""
    return graph_stats()


@router.get("/tiles/{z}/{x}/{y}.pbf")
def vector_tile(z: int, x: int, y: int):
    data = render_tile(z, x, y)
    if data is None:
        return Response(status_code=204)
    return Response(
        content=data,
        media_type="application/vnd.mapbox-vector-tile",
        headers={"Cache-Control": "public, max-age=300"},
    )
