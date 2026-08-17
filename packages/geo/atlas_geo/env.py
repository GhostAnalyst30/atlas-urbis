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

CACHE_DIR = ROOT / "data" / "cache"


def seed_dir() -> Path:
    """Directorio seed de la ciudad activa, con fallback a data/seed."""
    slug = os.getenv("CITY_SLUG", "cartagena").strip() or "cartagena"
    try:
        from atlas_city.registry import active_city

        city = active_city()
        path = ROOT / (city.seed_dir or f"data/cities/{city.slug}")
        if path.exists():
            return path
    except (ImportError, FileNotFoundError, OSError, ValueError):
        pass
    city_path = ROOT / "data" / "cities" / slug
    if city_path.exists():
        return city_path
    return ROOT / "data" / "seed"


def graphml_path() -> Path:
    try:
        from atlas_city.registry import active_city

        city = active_city()
        if city.graphml_path:
            return ROOT / city.graphml_path
    except (ImportError, FileNotFoundError, OSError, ValueError):
        pass
    slug = os.getenv("CITY_SLUG", "cartagena").strip() or "cartagena"
    return CACHE_DIR / f"{slug}_drive.graphml"


# Compat: tests y código legado importan estas constantes.
SEED_DIR = seed_dir()
GRAPHML_PATH = graphml_path()


def use_geojson_fallback() -> bool:
    raw = os.getenv("USE_GEOJSON_FALLBACK", "true").strip().lower()
    return raw in {"1", "true", "yes", "y", "on"}


def database_url() -> str:
    return os.getenv("DATABASE_URL", "").strip()
