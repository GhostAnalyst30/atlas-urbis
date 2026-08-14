"""Tests API simulación — M1."""

from fastapi.testclient import TestClient

from atlas_api.main import app

client = TestClient(app)

CLOSE_PLAN = {
    "id": "api-close-pedro",
    "temporal": {"duration": {"value": 2, "unit": "hours"}, "frequency": "once"},
    "modules": [
        {
            "module": "mobility",
            "action": "close_road",
            "params": {"road_id": "road_pedro_heredia_01"},
        }
    ],
    "active_dimensions": ["mobility"],
    "calibration_status": "partial",
}


def test_post_simulate():
    r = client.post("/api/simulate", json=CLOSE_PLAN)
    assert r.status_code == 200
    data = r.json()
    assert "scenario_instance_id" in data
    assert data["metrics"]["congestion_delta"]["confidence"] > 0
    assert len(data["geojson_layers"]) >= 1


def test_get_simulate():
    created = client.post("/api/simulate", json=CLOSE_PLAN).json()
    sim_id = created["scenario_instance_id"]
    r = client.get(f"/api/simulate/{sim_id}")
    assert r.status_code == 200
    assert r.json()["scenario_instance_id"] == sim_id


def test_reject_years_via_api():
    bad = {
        **CLOSE_PLAN,
        "temporal": {"duration": {"value": 2, "unit": "years"}, "frequency": "once"},
        "calibration_status": "uncalibrated",
    }
    r = client.post("/api/simulate", json=bad)
    assert r.status_code == 422
