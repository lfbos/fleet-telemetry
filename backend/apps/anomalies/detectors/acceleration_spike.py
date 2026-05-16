"""ACCELERATION_SPIKE: sudden change in speed between two consecutive events."""
from __future__ import annotations

from apps.anomalies.constants import (
    ACCELERATION_SPIKE_MPS2,
    AnomalySeverity,
    AnomalyType,
)
from apps.anomalies.models import Anomaly
from apps.telemetry.models import TelemetryEvent


def detect_acceleration_spike(
    event: TelemetryEvent, prior: TelemetryEvent
) -> Anomaly | None:
    delta_seconds = (event.timestamp - prior.timestamp).total_seconds()
    if delta_seconds <= 0:
        return None

    accel_mps2 = abs(event.speed_mps - prior.speed_mps) / delta_seconds
    if accel_mps2 <= ACCELERATION_SPIKE_MPS2:
        return None

    return Anomaly(
        vehicle=event.vehicle,
        type=AnomalyType.ACCELERATION_SPIKE,
        severity=AnomalySeverity.WARNING,
        source_event=event,
        details={
            'prior_speed_mps': prior.speed_mps,
            'current_speed_mps': event.speed_mps,
            'delta_seconds': delta_seconds,
            'acceleration_mps2': round(accel_mps2, 2),
            'threshold_mps2': ACCELERATION_SPIKE_MPS2,
        },
    )
