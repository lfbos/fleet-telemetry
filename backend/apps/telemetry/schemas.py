from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from apps.fleet.constants import VehicleStatus


class TelemetryEventIn(BaseModel):
    vehicle_id: str = Field(min_length=1, max_length=64)
    timestamp: datetime
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    battery_pct: int = Field(ge=0, le=100)
    speed_mps: float = Field(ge=0)
    status: VehicleStatus
    error_codes: list[str] = Field(default_factory=list)
    zone_entered: str | None = Field(default=None, max_length=64)
    # Optional client-supplied key for safe retry. If two events arrive
    # with the same key, the second is treated as a duplicate and the
    # first event is returned.
    idempotency_key: str | None = Field(default=None, max_length=128)


class TelemetryEventOut(BaseModel):
    id: int
    vehicle_id: str
    timestamp: datetime
    received_at: datetime
    lat: float
    lon: float
    battery_pct: int
    speed_mps: float
    status: VehicleStatus
    error_codes: list[str]
    zone_entered: str | None

    @classmethod
    def from_event(
        cls,
        event: Any,
        *,
        vehicle_id: str,
        zone_entered: str | None,
    ) -> TelemetryEventOut:
        # vehicle_id and zone_entered are passed in (not pulled off `event`) so
        # callers can't accidentally trigger N+1: either supply them from
        # known input (the inbound payload), or from a queryset that has
        # already paid for `select_related('vehicle', 'zone_entered')`.
        return cls(
            id=event.id,
            vehicle_id=vehicle_id,
            timestamp=event.timestamp,
            received_at=event.received_at,
            lat=event.lat,
            lon=event.lon,
            battery_pct=event.battery_pct,
            speed_mps=event.speed_mps,
            status=VehicleStatus(event.status),
            error_codes=list(event.error_codes),
            zone_entered=zone_entered,
        )
