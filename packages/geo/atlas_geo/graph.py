"""Grafo vial NetworkX — materialización desde GeoJSON seed."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parents[3]
ROADS_PATH = ROOT / "data" / "seed" / "roads.geojson"


@lru_cache
def load_road_graph() -> nx.Graph:
    """Construye grafo simple: nodos = extremos de segmentos, aristas = vías."""
    G = nx.Graph()
    if not ROADS_PATH.exists():
        return G

    data = json.loads(ROADS_PATH.read_text(encoding="utf-8"))
    for feat in data.get("features", []):
        props = feat.get("properties", {})
        road_id = props.get("id", "unknown")
        coords = feat.get("geometry", {}).get("coordinates", [])
        if len(coords) < 2:
            continue
        for i in range(len(coords) - 1):
            a, b = coords[i], coords[i + 1]
            na, nb = f"n_{a[0]:.5f}_{a[1]:.5f}", f"n_{b[0]:.5f}_{b[1]:.5f}"
            G.add_node(na, lon=a[0], lat=a[1])
            G.add_node(nb, lon=b[0], lat=b[1])
            G.add_edge(na, nb, road_id=road_id, name=props.get("name"), lanes=props.get("lanes", 1))
    return G


def graph_stats() -> dict:
    G = load_road_graph()
    return {"nodes": G.number_of_nodes(), "edges": G.number_of_edges()}
