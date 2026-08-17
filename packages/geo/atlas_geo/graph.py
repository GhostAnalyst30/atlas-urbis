"""Grafo vial NetworkX — seed GeoJSON, GraphML OSM o PostGIS."""

from __future__ import annotations

import json
from functools import lru_cache
from math import atan2, cos, radians, sin, sqrt

import networkx as nx

from atlas_geo.env import graphml_path, seed_dir, use_geojson_fallback


def _haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    radius = 6_371_000.0
    p1, p2 = radians(lat1), radians(lat2)
    dphi = radians(lat2 - lat1)
    dlmb = radians(lon2 - lon1)
    a = sin(dphi / 2) ** 2 + cos(p1) * cos(p2) * sin(dlmb / 2) ** 2
    return 2 * radius * atan2(sqrt(a), sqrt(1 - a))


def _coerce_edge_attrs(data: dict) -> dict:
    out = dict(data)
    if "lanes" in out:
        try:
            out["lanes"] = int(float(out["lanes"]))
        except (TypeError, ValueError):
            out["lanes"] = 2
    if "length" in out:
        try:
            out["length"] = float(out["length"])
        except (TypeError, ValueError):
            out["length"] = 1.0
    if "length_m" in out and "length" not in out:
        try:
            out["length"] = float(out["length_m"])
        except (TypeError, ValueError):
            pass
    return out


def _graph_from_seed() -> nx.Graph:
    G = nx.Graph()
    roads_path = seed_dir() / "roads.geojson"
    if not roads_path.exists():
        return G

    data = json.loads(roads_path.read_text(encoding="utf-8"))
    node_index: dict[str, str] = {}

    def resolve_node(lon: float, lat: float) -> str:
        key = f"{lon:.4f}_{lat:.4f}"
        for existing, nid in node_index.items():
            elon, elat = map(float, existing.split("_"))
            if abs(elon - lon) < 0.0006 and abs(elat - lat) < 0.0006:
                return nid
        nid = f"n_{lon:.5f}_{lat:.5f}"
        node_index[key] = nid
        G.add_node(nid, lon=lon, lat=lat, x=lon, y=lat)
        return nid

    for feat in data.get("features", []):
        props = feat.get("properties", {})
        road_id = props.get("id", "unknown")
        coords = feat.get("geometry", {}).get("coordinates", [])
        if len(coords) < 2:
            continue
        for i in range(len(coords) - 1):
            a, b = coords[i], coords[i + 1]
            na, nb = resolve_node(a[0], a[1]), resolve_node(b[0], b[1])
            length = _haversine_m(a[0], a[1], b[0], b[1])
            G.add_edge(
                na,
                nb,
                road_id=road_id,
                name=props.get("name"),
                lanes=props.get("lanes", 1),
                highway=props.get("highway", "tertiary"),
                length=length,
                wkt=f"LINESTRING ({a[0]} {a[1]}, {b[0]} {b[1]})",
            )
    return G


def _graph_from_graphml() -> nx.Graph:
    try:
        import osmnx as ox

        G = ox.load_graphml(str(graphml_path()))
    except (ImportError, OSError, ValueError, KeyError):
        G = nx.read_graphml(graphml_path())

    if G.is_multigraph():
        for u, v, k, data in list(G.edges(keys=True, data=True)):
            G.edges[u, v, k].update(_coerce_edge_attrs(data))
    else:
        for u, v, data in list(G.edges(data=True)):
            G.edges[u, v].update(_coerce_edge_attrs(data))
    return G


def _graph_from_postgis() -> nx.MultiDiGraph:
    from atlas_geo.postgis import load_edges_for_graph

    nodes, edges = load_edges_for_graph()
    G = nx.MultiDiGraph()
    for node in nodes:
        G.add_node(node["id"], x=node["x"], y=node["y"], lon=node["x"], lat=node["y"])
    for edge in edges:
        G.add_edge(
            edge["u"],
            edge["v"],
            key=int(edge["key"] or 0),
            road_id=edge["road_id"],
            name=edge["name"],
            highway=edge["highway"],
            lanes=int(edge["lanes"] or 2),
            length=float(edge["length_m"] or 1.0),
        )
    return G


@lru_cache
def load_road_graph() -> nx.Graph:
    """Grafo vial: seed (CI) o GraphML/PostGIS en modo ciudad."""
    if use_geojson_fallback():
        return _graph_from_seed()
    if graphml_path().exists():
        return _graph_from_graphml()
    return _graph_from_postgis()


def graph_stats() -> dict:
    G = load_road_graph()
    return {
        "nodes": G.number_of_nodes(),
        "edges": G.number_of_edges(),
        "directed": G.is_directed(),
        "multigraph": G.is_multigraph(),
    }


def iter_edges(G: nx.Graph):
    if G.is_multigraph():
        yield from G.edges(keys=True, data=True)
    else:
        for u, v, data in G.edges(data=True):
            yield u, v, 0, data


def edge_data(G: nx.Graph, u, v) -> dict:
    if G.is_multigraph():
        parallels = G[u][v]
        return min(parallels.values(), key=lambda a: float(a.get("length", 1.0)))
    return G[u][v]
