"""Tests API — Capa 1."""

from fastapi.testclient import TestClient

from atlas_api.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["city"] == "cartagena"


def test_list_roads():
    r = client.get("/api/roads")
    assert r.status_code == 200
    fc = r.json()
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) >= 1


def test_get_road_by_id():
    r = client.get("/api/roads/road_pedro_heredia_01")
    assert r.status_code == 200
    assert r.json()["properties"]["name"] == "Av. Pedro de Heredia"


def test_get_road_not_found():
    r = client.get("/api/roads/nonexistent")
    assert r.status_code == 404


def test_zones():
    r = client.get("/api/zones")
    assert r.status_code == 200
    assert len(r.json()["features"]) >= 1


def test_layers():
    r = client.get("/api/layers")
    assert r.status_code == 200
    assert len(r.json()["layers"]) == 4


def test_graph_stats():
    r = client.get("/api/graph/stats")
    assert r.status_code == 200
    stats = r.json()
    assert stats["nodes"] > 0
    assert stats["edges"] > 0


def test_vector_tiles_fallback_no_content():
    r = client.get("/api/tiles/14/4021/6234.pbf")
    assert r.status_code == 204

