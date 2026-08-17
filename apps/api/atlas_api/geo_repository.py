"""Repositorio de datos geoespaciales — delega en atlas_geo.store."""

from __future__ import annotations

from atlas_geo.store import (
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
)

__all__ = [
    "data_source_info",
    "get_buildings_collection",
    "get_cameras_collection",
    "get_intersections_collection",
    "get_pois_collection",
    "get_road_by_id",
    "get_roads_collection",
    "get_signals_collection",
    "get_zones_collection",
    "list_layers",
]


def render_tile(z: int, x: int, y: int) -> bytes | None:
    from atlas_geo.env import use_geojson_fallback

    if use_geojson_fallback():
        return None
    from atlas_geo.postgis import render_mvt

    return render_mvt(z, x, y)
