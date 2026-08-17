"""MobilityModule — cierre/reapertura vial determinista (Capa 2 M1)."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import islice, pairwise

import networkx as nx
from atlas_geo.graph import edge_data, iter_edges, load_road_graph
from atlas_geo.zones import edge_coordinates, get_road_feature, zones_for_road

CONGESTION_LAYER_CAP = 500
DELTA_THRESHOLD = 0.02
K_ALTERNATIVES = 3


@dataclass
class MobilityState:
    closed_roads: set[str] = field(default_factory=set)
    base_congestion: dict[str, float] = field(default_factory=dict)
    demand_scale: float = 1.0
    capacity_overrides: dict[str, int] = field(default_factory=dict)
    extra_signals: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not self.base_congestion:
            self.base_congestion = _default_base_congestion()


def _iter_edge_payloads(G: nx.Graph):
    for u, v, _k, data in iter_edges(G):
        yield u, v, data


def _default_base_congestion() -> dict[str, float]:
    G = load_road_graph()
    levels: dict[str, float] = {}
    for _u, _v, data in _iter_edge_payloads(G):
        road_id = data.get("road_id")
        if not road_id or road_id in levels:
            continue
        lanes = int(data.get("lanes") or 2)
        highway = str(data.get("highway") or "tertiary")
        if highway in {"motorway", "trunk", "primary"}:
            base = 0.35
        elif highway == "secondary":
            base = 0.28
        else:
            base = 0.22
        levels[road_id] = min(0.55, base + (4 - min(lanes, 4)) * 0.03)
    return levels


def _edges_for_road(G: nx.Graph, road_id: str) -> list[tuple]:
    found = []
    if G.is_multigraph():
        for u, v, k, data in G.edges(keys=True, data=True):
            if data.get("road_id") == road_id:
                found.append((u, v, k))
    else:
        for u, v, data in G.edges(data=True):
            if data.get("road_id") == road_id:
                found.append((u, v))
    return found


def _neighbor_road_ids(G: nx.Graph, road_id: str, hops: int = 2) -> set[str]:
    edges = _edges_for_road(G, road_id)
    if not edges:
        return set()
    nodes = {n for pair in edges for n in pair[:2]}
    visited: set[str] = set()
    frontier = set(nodes)
    for _ in range(hops):
        next_frontier: set[str] = set()
        for node in frontier:
            for _u, nb, data in G.edges(node, data=True) if not G.is_multigraph() else (
                (node, v, d) for v, d in _adj_data(G, node)
            ):
                rid = data.get("road_id")
                if rid and rid != road_id:
                    visited.add(rid)
                next_frontier.add(nb)
        frontier = next_frontier
    return visited


def _adj_data(G: nx.Graph, node):
    if G.is_multigraph():
        for nb, keys in G[node].items():
            data = min(keys.values(), key=lambda a: float(a.get("length", 1.0)))
            yield nb, data
    else:
        for nb, data in G[node].items():
            yield nb, data


def _road_endpoints(G: nx.Graph, road_id: str):
    edges = _edges_for_road(G, road_id)
    if not edges:
        return None, None
    degree: dict = {}
    for edge in edges:
        u, v = edge[0], edge[1]
        degree[u] = degree.get(u, 0) + 1
        degree[v] = degree.get(v, 0) + 1
    ends = [n for n, d in degree.items() if d == 1]
    if len(ends) >= 2:
        return ends[0], ends[1]
    nodes = list(degree)
    if len(nodes) >= 2:
        return nodes[0], nodes[-1]
    return None, None


def _path_weight(G: nx.Graph, u, v, d) -> float:
    if G.is_multigraph():
        return min(float(attrs.get("length", 1.0)) for attrs in d.values())
    return float(d.get("length", 1.0))


def _k_shortest_road_ids(G: nx.Graph, source, target, k: int = K_ALTERNATIVES) -> dict[str, float]:
    """road_id → peso relativo (inverso de longitud) en las k alternativas."""
    try:
        paths = list(islice(nx.shortest_simple_paths(G, source, target, weight=_path_weight), k))
    except (nx.NetworkXNoPath, nx.NodeNotFound, nx.NetworkXError):
        return {}
    if not paths:
        return {}
    lengths = []
    road_sets: list[set[str]] = []
    for path in paths:
        length = 0.0
        rids: set[str] = set()
        for a, b in pairwise(path):
            data = edge_data(G, a, b)
            length += float(data.get("length", 1.0))
            rid = data.get("road_id")
            if rid:
                rids.add(rid)
        lengths.append(max(length, 1.0))
        road_sets.append(rids)
    inv = [1.0 / ln for ln in lengths]
    total = sum(inv) or 1.0
    shares: dict[str, float] = {}
    for rids, weight in zip(road_sets, inv):
        share = weight / total
        for rid in rids:
            shares[rid] = shares.get(rid, 0.0) + share / max(len(rids), 1)
    return shares


def close_road(state: MobilityState, road_id: str) -> MobilityState:
    if not get_road_feature(road_id):
        raise ValueError(f"Vía no encontrada: {road_id}")
    state.closed_roads.add(road_id)
    return state


def open_road(state: MobilityState, road_id: str) -> MobilityState:
    state.closed_roads.discard(road_id)
    return state


def _feature_lanes(road_id: str, default: int = 2) -> int:
    feat = get_road_feature(road_id)
    return int((feat or {}).get("properties", {}).get("lanes", default) or default)


def _lanes_for(state: MobilityState, road_id: str, default: int = 2) -> int:
    if road_id in state.capacity_overrides:
        return max(1, int(state.capacity_overrides[road_id]))
    return _feature_lanes(road_id, default)


def compute_congestion(state: MobilityState) -> dict[str, float]:
    """Congestión relativa 0–1 por road_id tras acciones de movilidad."""
    G = load_road_graph()
    levels = {rid: min(0.95, val * state.demand_scale) for rid, val in state.base_congestion.items()}

    for rid in state.extra_signals:
        if rid in levels:
            levels[rid] = max(0.08, levels[rid] - 0.08)

    for rid, lanes in state.capacity_overrides.items():
        if rid in levels:
            base_lanes = _feature_lanes(rid)
            ratio = base_lanes / max(int(lanes), 1)
            if ratio > 1:
                levels[rid] = min(0.95, levels[rid] * (0.85 + 0.2 * ratio))
            else:
                levels[rid] = max(0.08, levels[rid] * 0.82)

    for closed_id in state.closed_roads:
        levels[closed_id] = 1.0
        closed_lanes = _lanes_for(state, closed_id)
        diversion_factor = min(0.35, 0.08 * int(closed_lanes))

        G_open = G.copy()
        for edge in _edges_for_road(G_open, closed_id):
            if G_open.is_multigraph() and len(edge) == 3:
                if G_open.has_edge(*edge):
                    G_open.remove_edge(*edge)
            elif G_open.has_edge(edge[0], edge[1]):
                G_open.remove_edge(edge[0], edge[1])

        src, tgt = _road_endpoints(G, closed_id)
        shares = _k_shortest_road_ids(G_open, src, tgt) if src is not None else {}

        if not shares:
            for alt_id in _neighbor_road_ids(G, closed_id, hops=2):
                if alt_id in state.closed_roads:
                    continue
                alt_lanes = _lanes_for(state, alt_id)
                lane_pressure = diversion_factor * (int(closed_lanes) / max(int(alt_lanes), 1))
                levels[alt_id] = min(0.95, levels.get(alt_id, 0.3) + lane_pressure)
            continue

        for alt_id, share in shares.items():
            if alt_id in state.closed_roads:
                continue
            alt_lanes = _lanes_for(state, alt_id)
            lane_pressure = diversion_factor * share * (int(closed_lanes) / max(int(alt_lanes), 1))
            levels[alt_id] = min(0.95, levels.get(alt_id, 0.3) + lane_pressure)

    return levels


def congestion_geojson_layer(
    congestion: dict[str, float],
    base: dict[str, float] | None = None,
    closed: set[str] | None = None,
    include_all: bool = False,
) -> dict:
    G = load_road_graph()
    base = base or _default_base_congestion()
    closed = closed or set()
    features = []
    seen: set[str] = set()

    for u, v, _k, data in iter_edges(G):
        rid = data.get("road_id")
        if not rid or rid in seen:
            continue
        idx = congestion.get(rid)
        if idx is None:
            continue
        base_idx = base.get(rid, 0.2)
        if (
            not include_all
            and rid not in closed
            and abs(idx - base_idx) <= DELTA_THRESHOLD
            and idx < 0.85
        ):
            continue
        seen.add(rid)
        coords = edge_coordinates(G, u, v, data)
        if len(coords) < 2:
            continue
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "road_id": rid,
                    "congestion_index": round(float(idx), 3),
                    "name": data.get("name"),
                },
                "geometry": {"type": "LineString", "coordinates": coords},
            }
        )
        if len(features) >= CONGESTION_LAYER_CAP:
            break

    return {
        "type": "FeatureCollection",
        "name": "congestion",
        "features": features,
    }


def affected_zones(state: MobilityState) -> list[str]:
    zones: set[str] = set()
    for closed_id in state.closed_roads:
        zones.update(zones_for_road(closed_id))
    congestion = compute_congestion(state)
    for rid, level in congestion.items():
        if level > 0.5 and rid not in state.closed_roads:
            zones.update(zones_for_road(rid))
    return sorted(zones)


def primary_delta_metrics(
    state: MobilityState,
    temporal_hours: float,
) -> tuple[float, float]:
    """Retorna (congestion_delta, trip_time_delta_minutes) agregados."""
    congestion = compute_congestion(state)
    deltas = []
    for rid, level in congestion.items():
        base_r = state.base_congestion.get(rid, 0.3)
        if rid in state.closed_roads:
            deltas.append(1.0 - base_r)
        elif abs(level - base_r) > 0.02:
            deltas.append(level - base_r)
    congestion_delta = sum(deltas) / len(deltas) if deltas else 0.0
    if state.closed_roads:
        closed_id = next(iter(state.closed_roads))
        base = state.base_congestion.get(closed_id, 0.35)
        congestion_delta = max(1.0 - base * 0.4, congestion_delta)

    peak = 1.0 if temporal_hours <= 2 else min(1.5, 1.0 + temporal_hours / 24)
    if state.extra_signals:
        congestion_delta -= 0.04
    trip_delta = congestion_delta * 18 * peak
    if state.extra_signals:
        trip_delta += 1.8 * len(state.extra_signals)
    return congestion_delta, trip_delta
