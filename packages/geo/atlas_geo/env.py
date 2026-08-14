"""Acceso a datos geoespaciales — seed GeoJSON o PostGIS/GraphML."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass

SEED_DIR = ROOT / "data" / "seed"
CACHE_DIR = ROOT / "data" / "cache"
GRAPHML_PATH = CACHE_DIR / "cartagena_drive.graphml"


def use_geojson_fallback() -> bool:
    raw = os.getenv("USE_GEOJSON_FALLBACK", "true").strip().lower()
    return raw in {"1", "true", "yes", "y", "on"}


def database_url() -> str:
    return os.getenv("DATABASE_URL", "").strip()
