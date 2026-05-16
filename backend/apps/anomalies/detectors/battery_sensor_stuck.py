"""BATTERY_SENSOR_STUCK: battery reading is identical across the last N
moving events for this vehicle.

Looks at the last N `status=moving` events (idle/charging/fault events
are skipped, not counted against the window). Dedup: skip if the most
recent BATTERY_SENSOR_STUCK anomaly was raised from an event still
inside the current window — we wait for the window to scroll past
before refiring.
"""
from __future__ import annotations

from apps.anomalies.constants import (
    BATTERY_SENSOR_STUCK_WINDOW_EVENTS,
    AnomalySeverity,
    AnomalyType,
)
from apps.anomalies.detectors.common import already_alerted_within_window
from apps.anomalies.models import Anomaly
from apps.fleet.constants import VehicleStatus
from apps.telemetry.models import TelemetryEvent


def detect_battery_sensor_stuck(event: TelemetryEvent) -> Anomaly | None:
    lookback_count = BATTERY_SENSOR_STUCK_WINDOW_EVENTS

    # Newest event first, so lookback_window[0] is the most recent
    # and lookback_window[-1] is the oldest in the window.
    lookback_window = list(
        TelemetryEvent.objects.filter(
            vehicle=event.vehicle,
            timestamp__lte=event.timestamp,
            status=VehicleStatus.MOVING,
        ).order_by('-timestamp')[:lookback_count]
    )
    if len(lookback_window) < lookback_count:
        return None

    # All moving events in the window must share the most recent
    # battery_pct — any variation means the sensor is reporting.
    reference_pct = lookback_window[0].battery_pct
    if not all(evt.battery_pct == reference_pct for evt in lookback_window):
        return None

    if already_alerted_within_window(
        event.vehicle,
        AnomalyType.BATTERY_SENSOR_STUCK,
        (evt.pk for evt in lookback_window),
    ):
        return None

    oldest_in_window = lookback_window[-1]
    return Anomaly(
        vehicle=event.vehicle,
        type=AnomalyType.BATTERY_SENSOR_STUCK,
        severity=AnomalySeverity.WARNING,
        source_event=event,
        details={
            'window_events': lookback_count,
            'battery_pct': reference_pct,
            'first_seen_at': oldest_in_window.timestamp.isoformat(),
        },
    )
