"""LOW_BATTERY: battery percentage below threshold, with a critical tier."""
from __future__ import annotations

from apps.anomalies.constants import (
    LOW_BATTERY_CRITICAL_PCT,
    LOW_BATTERY_THRESHOLD_PCT,
    AnomalySeverity,
    AnomalyType,
)
from apps.anomalies.models import Anomaly
from apps.telemetry.models import TelemetryEvent


def detect_low_battery(event: TelemetryEvent) -> Anomaly | None:
    pct = event.battery_pct
    if pct >= LOW_BATTERY_THRESHOLD_PCT:
        return None
    severity = (
        AnomalySeverity.CRITICAL
        if pct < LOW_BATTERY_CRITICAL_PCT
        else AnomalySeverity.WARNING
    )
    return Anomaly(
        vehicle=event.vehicle,
        type=AnomalyType.LOW_BATTERY,
        severity=severity,
        source_event=event,
        details={
            'battery_pct': pct,
            'threshold_pct': LOW_BATTERY_THRESHOLD_PCT,
            'critical_threshold_pct': LOW_BATTERY_CRITICAL_PCT,
        },
    )
