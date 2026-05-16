from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from apps.fleet.constants import VehicleStatus


class FleetStateOut(BaseModel):
    counts: dict[str, int]
    total: int


class ZoneCountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    zone_id: str
    name: str
    entry_count: int


class ZoneCountsResponse(BaseModel):
    zones: list[ZoneCountOut]


class VehicleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    vehicle_id: str
    current_status: VehicleStatus
    last_seen_at: datetime | None
    last_lat: float | None
    last_lon: float | None
    last_battery_pct: int | None


class VehicleListOut(BaseModel):
    vehicles: list[VehicleOut]


class VehicleFaultIn(BaseModel):
    reason: str = Field(min_length=1, max_length=512)
