"""Consultas PostGIS para el gemelo (MVT, bbox, features)."""

from __future__ import annotations

import json
from typing import Any

from atlas_geo.env import database_url

HIGHWAY_LOD: dict[int, tuple[str, ...]] = {
    0: ("motorway", "trunk", "primary", "secondary"),
    13: ("motorway", "trunk", "primary", "secondary", "tertiary"),
    15: (),  # todas
}


def highway_filter(zoom: int | None) -> tuple[str, ...] | None:
    if zoom is None:
        return None
    if zoom < 13:
        return HIGHWAY_LOD[0]
    if zoom < 15:
        return HIGHWAY_LOD[13]
    return None


def connect():
    import psycopg
    from psycopg.rows import dict_row

    dsn = database_url()
    if not dsn:
        raise RuntimeError("DATABASE_URL no configurado")
    return psycopg.connect(dsn, row_factory=dict_row)


def _feature(row: dict[str, Any], props: dict[str, Any]) -> dict[str, Any]:
    geom = row.get("geojson")
    if isinstance(geom, str):
        geom = json.loads(geom)
    return {"type": "Feature", "properties": props, "geometry": geom}


def _fc(features: list[dict[str, Any]]) -> dict[str, Any]:
    return {"type": "FeatureCollection", "features": features}


def roads_by_bbox(
    bbox: tuple[float, float, float, float],
    zoom: int | None = None,
    limit: int = 8000,
) -> dict[str, Any]:
    min_lon, min_lat, max_lon, max_lat = bbox
    hw = highway_filter(zoom)
    sql = """
        SELECT id, name, highway, lanes, maxspeed, oneway, length_m,
               ST_AsGeoJSON(geom)::json AS geojson
        FROM roads
        WHERE geom && ST_MakeEnvelope(%s, %s, %s, %s, 4326)
    """
    params: list[Any] = [min_lon, min_lat, max_lon, max_lat]
    if hw:
        sql += " AND highway = ANY(%s)"
        params.append(list(hw))
    sql += " LIMIT %s"
    params.append(limit)
    with connect() as conn:
        rows = conn.execute(sql, params).fetchall()
    return _fc(
        [
            _feature(
                r,
                {
                    "id": r["id"],
                    "name": r["name"],
                    "highway": r["highway"],
                    "lanes": r["lanes"],
                    "maxspeed": r["maxspeed"],
                    "oneway": r["oneway"],
                    "length_m": r["length_m"],
                },
            )
            for r in rows
        ]
    )


def road_by_id(road_id: str) -> dict[str, Any] | None:
    sql = """
        SELECT id, name, highway, lanes, maxspeed, oneway, length_m,
               ST_AsGeoJSON(geom)::json AS geojson
        FROM roads WHERE id = %s
    """
    with connect() as conn:
        row = conn.execute(sql, (road_id,)).fetchone()
    if not row:
        return None
    return _feature(
        row,
        {
            "id": row["id"],
            "name": row["name"],
            "highway": row["highway"],
            "lanes": row["lanes"],
            "maxspeed": row["maxspeed"],
            "oneway": row["oneway"],
            "length_m": row["length_m"],
        },
    )


def roads_by_ids(ids: list[str]) -> dict[str, Any]:
    if not ids:
        return _fc([])
    sql = """
        SELECT id, name, highway, lanes, ST_AsGeoJSON(geom)::json AS geojson
        FROM roads WHERE id = ANY(%s)
    """
    with connect() as conn:
        rows = conn.execute(sql, (ids,)).fetchall()
    return _fc(
        [
            _feature(
                r,
                {
                    "id": r["id"],
                    "name": r["name"],
                    "highway": r["highway"],
                    "lanes": r["lanes"],
                    "road_id": r["id"],
                },
            )
            for r in rows
        ]
    )


def buildings_by_bbox(
    bbox: tuple[float, float, float, float],
    zoom: int | None = None,
    limit: int = 4000,
) -> dict[str, Any]:
    if zoom is not None and zoom < 15:
        return _fc([])
    min_lon, min_lat, max_lon, max_lat = bbox
    sql = """
        SELECT id, name, height_m, levels,
               ST_AsGeoJSON(geom)::json AS geojson
        FROM buildings
        WHERE geom && ST_MakeEnvelope(%s, %s, %s, %s, 4326)
        LIMIT %s
    """
    with connect() as conn:
        rows = conn.execute(sql, (min_lon, min_lat, max_lon, max_lat, limit)).fetchall()
    return _fc(
        [
            _feature(
                r,
                {
                    "id": r["id"],
                    "name": r["name"],
                    "height_m": r["height_m"],
                    "levels": r["levels"],
                },
            )
            for r in rows
        ]
    )


def zones_collection() -> dict[str, Any]:
    sql = "SELECT id, name, source, ST_AsGeoJSON(geom)::json AS geojson FROM zones"
    with connect() as conn:
        rows = conn.execute(sql).fetchall()
    return _fc(
        [
            _feature(r, {"id": r["id"], "name": r["name"], "source": r["source"]})
            for r in rows
        ]
    )


def pois_by_bbox(
    bbox: tuple[float, float, float, float] | None = None,
    limit: int = 2000,
) -> dict[str, Any]:
    if bbox:
        min_lon, min_lat, max_lon, max_lat = bbox
        sql = """
            SELECT id, name, category, ST_AsGeoJSON(geom)::json AS geojson
            FROM pois
            WHERE geom && ST_MakeEnvelope(%s, %s, %s, %s, 4326)
            LIMIT %s
        """
        params: tuple[Any, ...] = (min_lon, min_lat, max_lon, max_lat, limit)
    else:
        sql = """
            SELECT id, name, category, ST_AsGeoJSON(geom)::json AS geojson
            FROM pois LIMIT %s
        """
        params = (limit,)
    with connect() as conn:
        rows = conn.execute(sql, params).fetchall()
    return _fc(
        [
            _feature(r, {"id": r["id"], "name": r["name"], "category": r["category"]})
            for r in rows
        ]
    )


def render_mvt(z: int, x: int, y: int) -> bytes:
    """Concatena capas MVT roads / buildings / zones / pois según LOD."""
    hw = highway_filter(z)
    blobs: list[bytes] = []
    with connect() as conn:
        roads_sql = """
            SELECT ST_AsMVT(q, 'roads', 4096, 'geom') FROM (
                SELECT id, name, highway, lanes,
                       ST_AsMVTGeom(
                           ST_Transform(geom, 3857),
                           ST_TileEnvelope(%s, %s, %s),
                           4096, 64, true
                       ) AS geom
                FROM roads
                WHERE geom && ST_Transform(ST_TileEnvelope(%s, %s, %s), 4326)
        """
        params: list[Any] = [z, x, y, z, x, y]
        if hw:
            roads_sql += " AND highway = ANY(%s)"
            params.append(list(hw))
        roads_sql += " ) q"
        blobs.append(bytes(conn.execute(roads_sql, params).fetchone()["st_asmvt"] or b""))

        if z >= 15:
            b_sql = """
                SELECT ST_AsMVT(q, 'buildings', 4096, 'geom') FROM (
                    SELECT id, name, height_m, levels,
                           ST_AsMVTGeom(
                               ST_Transform(geom, 3857),
                               ST_TileEnvelope(%s, %s, %s),
                               4096, 64, true
                           ) AS geom
                    FROM buildings
                    WHERE geom && ST_Transform(ST_TileEnvelope(%s, %s, %s), 4326)
                ) q
            """
            blobs.append(bytes(conn.execute(b_sql, (z, x, y, z, x, y)).fetchone()["st_asmvt"] or b""))

        z_sql = """
            SELECT ST_AsMVT(q, 'zones', 4096, 'geom') FROM (
                SELECT id, name,
                       ST_AsMVTGeom(
                           ST_Transform(geom, 3857),
                           ST_TileEnvelope(%s, %s, %s),
                           4096, 64, true
                       ) AS geom
                FROM zones
                WHERE geom && ST_Transform(ST_TileEnvelope(%s, %s, %s), 4326)
            ) q
        """
        blobs.append(bytes(conn.execute(z_sql, (z, x, y, z, x, y)).fetchone()["st_asmvt"] or b""))

        if z >= 14:
            p_sql = """
                SELECT ST_AsMVT(q, 'pois', 4096, 'geom') FROM (
                    SELECT id, name, category,
                           ST_AsMVTGeom(
                               ST_Transform(geom, 3857),
                               ST_TileEnvelope(%s, %s, %s),
                               4096, 64, true
                           ) AS geom
                    FROM pois
                    WHERE geom && ST_Transform(ST_TileEnvelope(%s, %s, %s), 4326)
                ) q
            """
            blobs.append(bytes(conn.execute(p_sql, (z, x, y, z, x, y)).fetchone()["st_asmvt"] or b""))

    return b"".join(blobs)


def load_edges_for_graph() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    with connect() as conn:
        nodes = conn.execute(
            "SELECT id, ST_X(geom) AS x, ST_Y(geom) AS y FROM road_nodes"
        ).fetchall()
        edges = conn.execute(
            """
            SELECT id, road_id, u, v, key, name, highway, lanes, length_m
            FROM road_edges
            """
        ).fetchall()
    return list(nodes), list(edges)
