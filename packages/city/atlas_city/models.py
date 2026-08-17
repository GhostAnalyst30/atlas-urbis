"""Configuración de ciudad — plugin intercambiable."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CityCenter(BaseModel):
    lat: float
    lon: float


class CityBBox(BaseModel):
    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float


class CameraConfig(BaseModel):
    id: str
    name: str
    road_id: str | None = None
    intersection_id: str | None = None
    lon: float
    lat: float


class SiraCityConfig(BaseModel):
    synthetic_profile: str = "urban"
    cameras: list[CameraConfig] = Field(default_factory=list)


class CityConfig(BaseModel):
    slug: str
    name: str
    country: str = "CO"
    status: Literal["active", "coming_soon"] = "active"
    crs: str = "EPSG:4326"
    center: CityCenter
    zoom: float = 14
    pitch: float = 52
    height: float = 2200
    bbox: CityBBox
    locale: str = "es-CO"
    osm_place: str | None = None
    seed_dir: str = ""
    graphml_path: str | None = None
    active_dimensions: list[str] = Field(default_factory=lambda: ["mobility", "infrastructure"])
    sira: SiraCityConfig = Field(default_factory=SiraCityConfig)

    def seed_path(self, root) -> object:
        from pathlib import Path

        rel = self.seed_dir or f"data/cities/{self.slug}"
        return Path(root) / rel
