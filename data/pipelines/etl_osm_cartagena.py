#!/usr/bin/env python3
"""ETL OSM Cartagena → PostGIS + GraphML (Capa 1).

Requiere: pip install -e ".[etl]"
Uso: make seed-cartagena
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = ROOT / "data" / "seed"
CACHE = ROOT / "data" / "cache"
OSM_CACHE = ROOT / "data" / "pipelines" / "cache"
GRAPHML_PATH = CACHE / "cartagena_drive.graphml"
CURATED_ZONES = SEED / "zones_barrios.geojson"

PLACE = "Cartagena, Bolívar, Colombia"
# Recorte urbano (evita islas rurales del municipio en edificios/POI)
URBAN_BBOX = (10.50, 10.32, -75.44, -75.60)  # north, south, east, west

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass


def _die(msg: str, code: int = 1) -> None:
    print(msg, file=sys.stderr)
    sys.exit(code)


def _as_str(val, default: str = "") -> str:
    if val is None:
        return default
    try:
        import pandas as pd

        if isinstance(val, float) and pd.isna(val):
            return default
    except ImportError:
        pass
    if isinstance(val, list):
        return str(val[0]) if val else default
    text = str(val).strip()
    return text if text and text.lower() != "nan" else default


def _parse_lanes(val) -> int:
    raw = _as_str(val, "2")
    match = re.search(r"\d+", raw)
    if not match:
        return 2
    return max(1, min(8, int(match.group())))


def _parse_maxspeed(val) -> int | None:
    raw = _as_str(val)
    if not raw:
        return None
    match = re.search(r"\d+", raw)
    return int(match.group()) if match else None


def _parse_oneway(val) -> bool:
    raw = _as_str(val).lower()
    return raw in {"true", "yes", "1", "true"}


def _building_height(props: dict) -> tuple[float, int | None]:
    raw_h = props.get("height")
    if raw_h is not None:
        try:
            return float(str(raw_h).replace("m", "").split(";")[0].strip()), None
        except ValueError:
            pass
    levels_raw = props.get("building:levels") or props.get("levels")
    if levels_raw is not None:
        try:
            levels = int(float(str(levels_raw).split(";")[0].strip()))
            return max(3.2, levels * 3.2), levels
        except ValueError:
            pass
    return 9.0, 3


def _slug(name: str, fallback: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return slug or fallback


def _configure_osmnx(ox) -> None:
    OSM_CACHE.mkdir(parents=True, exist_ok=True)
    try:
        ox.settings.use_cache = True
        ox.settings.cache_folder = str(OSM_CACHE)
        ox.settings.log_console = True
    except Exception:
        pass


def _graph_from_place(ox, place: str):
    if hasattr(ox, "graph_from_place"):
        return ox.graph_from_place(place, network_type="drive", simplify=True)
    return ox.graph.graph_from_place(place, network_type="drive", simplify=True)


def _features(ox, tags: dict):
    north, south, east, west = URBAN_BBOX
    if hasattr(ox, "features_from_bbox"):
        bbox = (west, south, east, north)
        try:
            return ox.features_from_bbox(bbox, tags=tags)
        except TypeError:
            return ox.features_from_bbox(north, south, east, west, tags=tags)
    if hasattr(ox, "geometries_from_bbox"):
        return ox.geometries_from_bbox(north, south, east, west, tags=tags)
    if hasattr(ox, "features_from_place"):
        return ox.features_from_place(PLACE, tags=tags)
    return ox.features.features_from_place(PLACE, tags=tags)


def _save_graphml(ox, G, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(ox, "save_graphml"):
        ox.save_graphml(G, str(path))
    else:
        ox.io.save_graphml(G, str(path))


def _geom_wkt(geom) -> str | None:
    if geom is None:
        return None
    try:
        if geom.is_empty:
            return None
        return geom.wkt
    except Exception:
        return None


def _connect(dsn: str):
    import psycopg

    return psycopg.connect(dsn, autocommit=False)


def _truncate(cur) -> None:
    cur.execute(
        "TRUNCATE road_edges, road_nodes, roads, buildings, zones, pois RESTART IDENTITY CASCADE"
    )


def _insert_roads(cur, G) -> int:
    from shapely.geometry import LineString

    n = 0
    for node_id, data in G.nodes(data=True):
        x, y = data.get("x"), data.get("y")
        if x is None or y is None:
            continue
        osm_id = data.get("osmid")
        try:
            osm_id = int(osm_id) if osm_id is not None else None
        except (TypeError, ValueError):
            osm_id = None
        cur.execute(
            """
            INSERT INTO road_nodes (id, osm_id, geom, geom_9377)
            VALUES (%s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326),
                    ST_Transform(ST_SetSRID(ST_MakePoint(%s, %s), 4326), 9377))
            ON CONFLICT (id) DO NOTHING
            """,
            (str(node_id), osm_id, x, y, x, y),
        )

    edges_iter = (
        G.edges(keys=True, data=True) if G.is_multigraph() else ((u, v, 0, d) for u, v, d in G.edges(data=True))
    )
    for u, v, key, data in edges_iter:
        osmid = data.get("osmid")
        if isinstance(osmid, list):
            osmid = osmid[0] if osmid else None
        try:
            osm_id = int(osmid) if osmid is not None else None
        except (TypeError, ValueError):
            osm_id = None
        road_id = f"road_{osm_id or 'x'}_{u}_{v}_{key}"
        data["road_id"] = road_id
        name = _as_str(data.get("name"), "Sin nombre")
        highway = _as_str(data.get("highway"), "unclassified")
        lanes = _parse_lanes(data.get("lanes"))
        maxspeed = _parse_maxspeed(data.get("maxspeed"))
        oneway = _parse_oneway(data.get("oneway"))
        length_m = data.get("length")
        try:
            length_m = float(length_m) if length_m is not None else None
        except (TypeError, ValueError):
            length_m = None
        geom = data.get("geometry")
        if geom is None:
            u_data, v_data = G.nodes[u], G.nodes[v]
            geom = LineString([(u_data["x"], u_data["y"]), (v_data["x"], v_data["y"])])
        wkt = _geom_wkt(geom)
        if not wkt:
            continue
        data["wkt"] = wkt
        data["lanes"] = lanes
        data["highway"] = highway
        data["name"] = name
        data["length"] = length_m or 1.0
        params = (
            road_id,
            osm_id,
            name,
            highway,
            lanes,
            maxspeed,
            oneway,
            length_m,
            str(u),
            str(v),
            wkt,
        )
        cur.execute(
            """
            INSERT INTO roads (
                id, osm_id, name, highway, lanes, maxspeed, oneway, length_m, u, v, geom, geom_9377
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                ST_SetSRID(ST_GeomFromText(%s), 4326),
                ST_Transform(ST_SetSRID(ST_GeomFromText(%s), 4326), 9377)
            )
            ON CONFLICT (id) DO NOTHING
            """,
            params + (wkt,),
        )
        cur.execute(
            """
            INSERT INTO road_edges (
                id, road_id, u, v, key, name, highway, lanes, maxspeed, oneway, length_m, geom, geom_9377
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                ST_SetSRID(ST_GeomFromText(%s), 4326),
                ST_Transform(ST_SetSRID(ST_GeomFromText(%s), 4326), 9377)
            )
            ON CONFLICT (id) DO NOTHING
            """,
            (
                road_id,
                road_id,
                str(u),
                str(v),
                int(key),
                name,
                highway,
                lanes,
                maxspeed,
                oneway,
                length_m,
                wkt,
                wkt,
            ),
        )
        n += 1
    return n


def _insert_buildings(cur, gdf) -> int:
    n = 0
    if gdf is None or gdf.empty:
        return 0
    gdf = gdf[gdf.geometry.notna()]
    gdf = gdf[gdf.geometry.type.isin(["Polygon", "MultiPolygon"])]
    for idx, row in gdf.iterrows():
        geom = row.geometry
        if geom is None or geom.is_empty:
            continue
        if geom.geom_type == "MultiPolygon":
            geom = max(geom.geoms, key=lambda g: g.area)
        wkt = _geom_wkt(geom)
        if not wkt:
            continue
        props = row.to_dict()
        height_m, levels = _building_height(props)
        name = _as_str(props.get("name"), "Edificio")
        osm_id = None
        if hasattr(idx, "__iter__") and not isinstance(idx, str):
            try:
                osm_id = int(idx[1]) if len(idx) > 1 else None
            except (TypeError, ValueError, IndexError):
                osm_id = None
        else:
            try:
                osm_id = int(idx)
            except (TypeError, ValueError):
                osm_id = None
        bid = f"bld_{osm_id or n}"
        cur.execute(
            """
            INSERT INTO buildings (id, name, height_m, levels, osm_id, geom, geom_9377)
            VALUES (
                %s, %s, %s, %s, %s,
                ST_SetSRID(ST_GeomFromText(%s), 4326),
                ST_Transform(ST_SetSRID(ST_GeomFromText(%s), 4326), 9377)
            )
            ON CONFLICT (id) DO NOTHING
            """,
            (bid, name, height_m, levels, osm_id, wkt, wkt),
        )
        n += 1
        if n % 2000 == 0:
            print(f"  edificios {n}…")
    return n


def _insert_pois(cur, gdf) -> int:
    n = 0
    if gdf is None or gdf.empty:
        return 0
    gdf = gdf[gdf.geometry.notna()]
    for idx, row in gdf.iterrows():
        geom = row.geometry
        if geom is None or geom.is_empty:
            continue
        if geom.geom_type not in {"Point", "MultiPoint"}:
            geom = geom.centroid
        if geom.geom_type == "MultiPoint":
            geom = geom.geoms[0]
        wkt = _geom_wkt(geom)
        if not wkt:
            continue
        props = row.to_dict()
        name = _as_str(props.get("name"), "POI")
        category = _as_str(
            props.get("amenity")
            or props.get("tourism")
            or props.get("aeroway")
            or props.get("harbour")
            or props.get("leisure"),
            "other",
        )
        try:
            osm_id = int(idx[1]) if isinstance(idx, tuple) and len(idx) > 1 else int(idx)
        except (TypeError, ValueError, IndexError):
            osm_id = n
        pid = f"poi_{osm_id}"
        cur.execute(
            """
            INSERT INTO pois (id, name, category, osm_id, geom, geom_9377)
            VALUES (
                %s, %s, %s, %s,
                ST_SetSRID(ST_GeomFromText(%s), 4326),
                ST_Transform(ST_SetSRID(ST_GeomFromText(%s), 4326), 9377)
            )
            ON CONFLICT (id) DO NOTHING
            """,
            (pid, name, category, osm_id, wkt, wkt),
        )
        n += 1
    return n


def _insert_zones(cur, osm_gdf) -> int:
    curated = json.loads(CURATED_ZONES.read_text(encoding="utf-8"))
    n = 0
    seen_names: set[str] = set()
    for feat in curated["features"]:
        props = feat["properties"]
        from shapely.geometry import shape

        geom = shape(feat["geometry"])
        wkt = _geom_wkt(geom)
        cur.execute(
            """
            INSERT INTO zones (id, name, source, geom, geom_9377)
            VALUES (
                %s, %s, %s,
                ST_SetSRID(ST_GeomFromText(%s), 4326),
                ST_Transform(ST_SetSRID(ST_GeomFromText(%s), 4326), 9377)
            )
            ON CONFLICT (id) DO NOTHING
            """,
            (props["id"], props["name"], "curated", wkt, wkt),
        )
        seen_names.add(props["name"].lower())
        n += 1

    if osm_gdf is None or osm_gdf.empty:
        return n
    osm_gdf = osm_gdf[osm_gdf.geometry.notna()]
    osm_gdf = osm_gdf[osm_gdf.geometry.type.isin(["Polygon", "MultiPolygon"])]
    for idx, row in osm_gdf.iterrows():
        name = _as_str(row.get("name"))
        if not name or name.lower() in seen_names:
            continue
        geom = row.geometry
        if geom.geom_type == "MultiPolygon":
            geom = max(geom.geoms, key=lambda g: g.area)
        wkt = _geom_wkt(geom)
        if not wkt:
            continue
        zid = f"zone_{_slug(name, str(n))}"
        cur.execute(
            """
            INSERT INTO zones (id, name, source, geom, geom_9377)
            VALUES (
                %s, %s, %s,
                ST_SetSRID(ST_GeomFromText(%s), 4326),
                ST_Transform(ST_SetSRID(ST_GeomFromText(%s), 4326), 9377)
            )
            ON CONFLICT (id) DO NOTHING
            """,
            (zid, name, "osm", wkt, wkt),
        )
        seen_names.add(name.lower())
        n += 1
    return n


def _strip_unserializable(G) -> None:
    """GraphML no serializa geometrías Shapely."""
    for _, _, _, data in (
        G.edges(keys=True, data=True) if G.is_multigraph() else ((u, v, 0, d) for u, v, d in G.edges(data=True))
    ):
        geom = data.pop("geometry", None)
        if geom is not None and "wkt" not in data:
            data["wkt"] = _geom_wkt(geom)
        for key in list(data):
            val = data[key]
            if val is not None and not isinstance(val, (str, int, float, bool)):
                data[key] = str(val)


def main() -> None:
    dsn = os.getenv("DATABASE_URL", "").strip()
    if not dsn:
        _die("ERROR: DATABASE_URL no configurado en .env")

    try:
        import osmnx as ox
    except ImportError:
        _die("ERROR: instala extras ETL → pip install -e '.[etl]'")

    _configure_osmnx(ox)
    CACHE.mkdir(parents=True, exist_ok=True)

    print(f"Descargando red vial OSM: {PLACE}")
    G = _graph_from_place(ox, PLACE)
    print(f"  nodos={G.number_of_nodes()} aristas={G.number_of_edges()}")

    print("Descargando edificios / POIs / barrios (bbox urbano)…")
    buildings = _features(ox, {"building": True})
    print(f"  edificios OSM: {len(buildings)}")
    pois = _features(
        ox,
        {"amenity": True, "tourism": True, "aeroway": True, "harbour": True, "leisure": True},
    )
    print(f"  POIs OSM: {len(pois)}")
    try:
        zones_osm = _features(ox, {"place": ["suburb", "neighbourhood", "quarter"]})
        print(f"  zonas OSM: {len(zones_osm)}")
    except Exception as exc:
        print(f"  zonas OSM omitidas: {exc}")
        zones_osm = None

    print("Escribiendo PostGIS…")
    conn = _connect(dsn)
    try:
        with conn.cursor() as cur:
            _truncate(cur)
            n_roads = _insert_roads(cur, G)
            print(f"  roads/edges: {n_roads}")
            n_b = _insert_buildings(cur, buildings)
            print(f"  buildings: {n_b}")
            n_p = _insert_pois(cur, pois)
            print(f"  pois: {n_p}")
            n_z = _insert_zones(cur, zones_osm)
            print(f"  zones: {n_z}")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    print(f"Guardando GraphML {GRAPHML_PATH}")
    _strip_unserializable(G)
    _save_graphml(ox, G, GRAPHML_PATH)
    print("ETL Cartagena OK. Pon USE_GEOJSON_FALLBACK=false y reinicia la API.")


if __name__ == "__main__":
    main()
