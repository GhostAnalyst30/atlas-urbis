"""Utilidades geoespaciales — zonas y vías."""

from __future__ import annotations

from functools import lru_cache

from shapely import wkt as shapely_wkt
from shapely.geometry import LineString, Point, shape

from atlas_geo.graph import edge_data, iter_edges, load_road_graph
from atlas_geo.store import _load_geojson, get_road_by_id, get_zones_collection


@lru_cache
def load_roads_geojson() -> dict:
    """Compat: seed GeoJSON (tests / fallback). En PostGIS usa el grafo."""
    return _load_geojson("roads.geojson")


@lru_cache
def load_zones_geojson() -> dict:
    return get_zones_collection()


def get_road_feature(road_id: str) -> dict | None:
    feat = get_road_by_id(road_id)
    if feat:
        return feat
    G = load_road_graph()
    coords_acc: list[tuple[float, float]] = []
    props = None
    for u, v, _k, data in iter_edges(G):
        if data.get("road_id") != road_id:
            continue
        props = data
        wkt = data.get("wkt")
        if wkt:
            try:
                geom = shapely_wkt.loads(wkt)
            except (ValueError, TypeError):
                geom = None
            if geom is not None:
                coords_acc.extend(list(geom.coords))
                continue
        nu, nv = G.nodes[u], G.nodes[v]
        coords_acc.append((float(nu.get("x") or nu.get("lon")), float(nu.get("y") or nu.get("lat"))))
        coords_acc.append((float(nv.get("x") or nv.get("lon")), float(nv.get("y") or nv.get("lat"))))
    if not props or len(coords_acc) < 2:
        return None
    return {
        "type": "Feature",
        "properties": {
            "id": road_id,
            "name": props.get("name"),
            "highway": props.get("highway"),
            "lanes": props.get("lanes", 2),
        },
        "geometry": {"type": "LineString", "coordinates": [list(c) for c in coords_acc]},
    }


def road_midpoint(road_id: str) -> tuple[float, float] | None:
    feat = get_road_feature(road_id)
    if not feat:
        return None
    geom = feat.get("geometry") or {}
    coords = geom.get("coordinates") or []
    if geom.get("type") == "LineString" and len(coords) >= 2:
        line = LineString(coords)
        pt = line.interpolate(0.5, normalized=True)
        return pt.x, pt.y
    return None


def zones_for_point(lon: float, lat: float) -> list[str]:
    point = Point(lon, lat)
    hits = []
    for feat in load_zones_geojson().get("features", []):
        try:
            if shape(feat["geometry"]).contains(point):
                hits.append(feat["properties"]["id"])
        except (ValueError, TypeError, KeyError):
            continue
    return hits


def zones_for_road(road_id: str) -> list[str]:
    mid = road_midpoint(road_id)
    if not mid:
        return []
    return zones_for_point(mid[0], mid[1])


def edge_coordinates(G, u, v, data: dict | None = None) -> list[list[float]]:
    data = data or edge_data(G, u, v)
    wkt = data.get("wkt")
    if wkt:
        try:
            geom = shapely_wkt.loads(wkt)
        except (ValueError, TypeError):
            geom = None
        if geom is not None:
            return [list(c) for c in geom.coords]
    nu, nv = G.nodes[u], G.nodes[v]
    return [
        [float(nu.get("x") or nu.get("lon")), float(nu.get("y") or nu.get("lat"))],
        [float(nv.get("x") or nv.get("lon")), float(nv.get("y") or nv.get("lat"))],
    ]
