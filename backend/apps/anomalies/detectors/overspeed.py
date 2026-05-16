"""OVERSPEED: vehicle moving faster than the warehouse speed limit."""
from __future__ import annotations

from apps.anomalies.constants import (
    OVERSPEED_THRESHOLD_MPS,
    AnomalySeverity,
    AnomalyType,
)
from apps.anomalies.models import Anomaly
from apps.telemetry.models import TelemetryEvent


def detect_overspeed(event: TelemetryEvent) -> Anomaly | None:
    if event.speed_mps <= OVERSPEED_THRESHOLD_MPS:
        return None
    return Anomaly(
        vehicle=event.vehicle,
        type=AnomalyType.OVERSPEED,
        severity=AnomalySeverity.WARNING,
        source_event=event,
        details={
            'speed_mps': event.speed_mps,
            'threshold_mps': OVERSPEED_THRESHOLD_MPS,
        },
    )
