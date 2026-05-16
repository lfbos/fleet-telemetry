from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator

from apps.anomalies.constants import AnomalySeverity, AnomalyType


class AnomalyOut(BaseModel):
    id: int
    vehicle_id: str
    type: AnomalyType
    severity: AnomalySeverity
    detected_at: datetime
    details: dict[str, Any]
    source_event_id: int | None

    @field_validator('details', mode='before')
    @classmethod
    def _coerce_details(cls, value: Any) -> Any:
        return value or {}

    @classmethod
    def from_anomaly(cls, anomaly: Any) -> AnomalyOut:
        return cls(
            id=anomaly.id,
            vehicle_id=anomaly.vehicle.vehicle_id,
            type=AnomalyType(anomaly.type),
            severity=AnomalySeverity(anomaly.severity),
            detected_at=anomaly.detected_at,
            details=anomaly.details or {},
            source_event_id=anomaly.source_event_id,
        )


class AnomalyListOut(BaseModel):
    anomalies: list[AnomalyOut]
