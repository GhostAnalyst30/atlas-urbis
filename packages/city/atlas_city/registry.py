"""Registro de ciudades — cero lógica específica de Cartagena en el motor."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

from atlas_city.models import CityConfig

ROOT = Path(__file__).resolve().parents[3]
CITIES_DIR = ROOT / "config" / "cities"


def _slug_from_env() -> str:
    return os.getenv("CITY_SLUG", "cartagena").strip() or "cartagena"


@lru_cache
def load_city(slug: str) -> CityConfig:
    path = CITIES_DIR / f"{slug}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Ciudad no configurada: {slug} ({path})")
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not raw.get("seed_dir"):
        raw["seed_dir"] = f"data/cities/{slug}"
    return CityConfig.model_validate(raw)


def active_city() -> CityConfig:
    return load_city(_slug_from_env())


def list_cities() -> list[CityConfig]:
    cities: list[CityConfig] = []
    if not CITIES_DIR.exists():
        return cities
    for path in sorted(CITIES_DIR.glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        try:
            cities.append(load_city(path.stem))
        except (FileNotFoundError, ValueError, KeyError):
            continue
    return cities


def city_public_dict(city: CityConfig) -> dict:
    return {
        "slug": city.slug,
        "name": city.name,
        "country": city.country,
        "status": city.status,
        "crs": city.crs,
        "center": city.center.model_dump(),
        "zoom": city.zoom,
        "pitch": city.pitch,
        "height": city.height,
        "bbox": city.bbox.model_dump(),
        "locale": city.locale,
        "active_dimensions": city.active_dimensions,
        "sira": {
            "synthetic_profile": city.sira.synthetic_profile,
            "cameras": [c.model_dump() for c in city.sira.cameras],
        },
    }
