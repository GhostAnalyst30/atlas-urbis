"""Contrato SIRA — observaciones de movilidad independientes de la fuente."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal

from atlas_schemas.models import Provenance
from pydantic import BaseModel, Field


class VehicleClass(StrEnum):
    CAR = "car"
    MOTORCYCLE = "motorcycle"
    BUS = "bus"
    TRUCK = "truck"


class TrafficObservation(BaseModel):
    city_slug: str
    camera_id: str | None = None
    road_id: str | None = None
    intersection_id: str | None = None
    t: datetime
    counts: dict[str, int] = Field(default_factory=dict)
    vehicles_per_minute: float = 0.0
    mean_speed_kmh: float | None = None
    density: Literal["low", "medium", "high"] = "low"
    congestion: float = Field(ge=0, le=1, default=0.2)
    dominant_heading: str | None = None
    provenance: Provenance = Provenance.ESTIMATED

    @property
    def total_vehicles(self) -> int:
        return int(sum(self.counts.values()))


class VehicleAgent(BaseModel):
    id: str
    cls: VehicleClass
    road_id: str
    lon: float
    lat: float
    heading: float = 0.0
    speed_kmh: float = 30.0


class SignalState(BaseModel):
    id: str
    intersection_id: str
    lon: float
    lat: float
    state: Literal["red", "yellow", "green"] = "green"
    cycle_s: int = 60


class RoadPulse(BaseModel):
    road_id: str
    name: str | None = None
    congestion: float
    density: Literal["low", "medium", "high"]
    mean_speed_kmh: float
    counts: dict[str, int] = Field(default_factory=dict)
    vehicles_per_minute: float = 0.0


class SiraPulse(BaseModel):
    city_slug: str
    t: datetime
    source: str = "synthetic"
    observations: list[TrafficObservation] = Field(default_factory=list)
    roads: list[RoadPulse] = Field(default_factory=list)
    vehicles: list[VehicleAgent] = Field(default_factory=list)
    signals: list[SignalState] = Field(default_factory=list)
    totals: dict[str, float | int | str] = Field(default_factory=dict)
    hotspots: list[dict] = Field(default_factory=list)
    traffic_layer: dict = Field(default_factory=dict)
    provenance: Provenance = Provenance.ESTIMATED
