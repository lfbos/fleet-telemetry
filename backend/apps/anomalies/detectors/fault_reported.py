"""FAULT_REPORTED: the vehicle itself reports `status=fault`."""
from __future__ import annotations

from apps.anomalies.constants import AnomalySeverity, AnomalyType
from apps.anomalies.models import Anomaly
from apps.fleet.constants import VehicleStatus
from apps.telemetry.models import TelemetryEvent


def detect_fault_reported(event: TelemetryEvent) -> Anomaly | None:
    if event.status != VehicleStatus.FAULT:
        return None
    return Anomaly(
        vehicle=event.vehicle,
        type=AnomalyType.FAULT_REPORTED,
        severity=AnomalySeverity.WARNING,
        source_event=event,
        details={
            'status': event.status,
            'error_codes': list(event.error_codes),
        },
    )
