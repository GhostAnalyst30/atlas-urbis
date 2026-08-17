"""Tests city plugin + SIRA + what-if ampliado."""

from datetime import UTC, datetime
from pathlib import Path

from atlas_api.main import app
from atlas_city.registry import active_city, list_cities
from atlas_sira.pulse import build_pulse
from atlas_sira.sources.csv_source import parse_csv
from atlas_sira.sources.synthetic import hour_factor
from fastapi.testclient import TestClient

client = TestClient(app)


def test_active_city_cartagena():
    city = active_city()
    assert city.slug == "cartagena"
    assert city.status == "active"
    assert city.sira.cameras


def test_city_catalog_includes_coming_soon():
    slugs = {c.slug: c.status for c in list_cities()}
    assert slugs["cartagena"] == "active"
    assert slugs["barranquilla"] == "coming_soon"
    assert slugs["bogota"] == "coming_soon"


def test_api_city():
    r = client.get("/api/city")
    assert r.status_code == 200
    assert r.json()["slug"] == "cartagena"
    assert "bbox" in r.json()


def test_sira_pulse():
    r = client.get("/api/sira/pulse")
    assert r.status_code == 200
    data = r.json()
    assert data["city_slug"] == "cartagena"
    assert data["roads"]
    assert data["traffic_layer"]["features"]
    assert data["totals"]["vehicles"] > 0


def test_monday_evening_higher_than_night():
    monday_pm = datetime(2026, 8, 17, 18, 0, tzinfo=UTC)  # Monday
    tuesday_night = datetime(2026, 8, 18, 3, 0, tzinfo=UTC)
    assert hour_factor(monday_pm, "coastal_tourism") > hour_factor(tuesday_night, "coastal_tourism")


def test_sira_csv_ingest():
    sample = Path("data/cities/cartagena/sira/sample.csv").read_text(encoding="utf-8")
    rows = parse_csv(sample, "cartagena")
    assert len(rows) == 3
    r = client.post("/api/sira/csv", files={"file": ("sample.csv", sample, "text/csv")})
    assert r.status_code == 200
    assert r.json()["ingested"] == 3


def test_video_without_cv_is_501():
    r = client.post(
        "/api/sira/video",
        files={"file": ("clip.mp4", b"not-a-video", "video/mp4")},
    )
    # 501 if extra missing, 422 if installed but file invalid
    assert r.status_code in {501, 422}


def test_scale_demand_whatif():
    plan = {
        "id": "scale-20",
        "temporal": {"duration": {"value": 2, "unit": "hours"}, "frequency": "once"},
        "modules": [{"module": "mobility", "action": "scale_demand", "params": {"factor": 1.2}}],
        "active_dimensions": ["mobility"],
        "calibration_status": "partial",
    }
    r = client.post("/api/simulate", json=plan)
    assert r.status_code == 200
    assert "congestion_delta" in r.json()["metrics"]


def test_chat_grounded():
    r = client.post("/api/chat", json={"message": "¿Dónde está la mayor congestión?"})
    assert r.status_code == 200
    data = r.json()
    assert data["grounded"] is True
    assert data["reply"]
    assert data["tool"] == "get_hotspots"


def test_build_pulse_has_vehicles_and_signals():
    pulse = build_pulse("2026-08-17T18:00:00Z")
    assert pulse.vehicles
    assert pulse.signals
