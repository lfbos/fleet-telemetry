"""Anomaly orchestration: query helpers + the per-event dispatcher.

Each individual anomaly lives in its own module under `detectors/`
(`stuck.py`, `low_battery.py`, ...). This file wires them together:
`list_anomalies` reads, `detect_event_anomalies` runs every per-event
detector over a freshly committed telemetry event.
"""
from __future__ import annotations

from datetime import datetime

from django.db import transaction

from apps.anomalies.detectors import (
    detect_acceleration_spike,
    detect_battery_drop_rate,
    detect_battery_sensor_stuck,
    detect_fault_reported,
    detect_low_battery,
    detect_overspeed,
)
from apps.anomalies.models import Anomaly
from apps.telemetry.models import TelemetryEvent


def list_anomalies(
    *,
    vehicle_id: str | None,
    since: datetime | None,
    until: datetime | None,
    limit: int,
) -> list[Anomaly]:
    qs = Anomaly.objects.select_related('vehicle').order_by('-detected_at')
    if vehicle_id is not None:
        qs = qs.filter(vehicle__vehicle_id=vehicle_id)
    if since is not None:
        qs = qs.filter(detected_at__gte=since)
    if until is not None:
        qs = qs.filter(detected_at__lte=until)
    return list(qs[:limit])


def detect_event_anomalies(event: TelemetryEvent) -> list[Anomaly]:
    """Run every per-event detector over a committed telemetry event.

    Must be invoked OUTSIDE the `transaction.atomic()` block that
    wraps `ingest_event`. Opens its own atomic block so the set of
    anomalies for one event is all-or-nothing.
    """
    pending: list[Anomaly] = []

    # Detectors that need only the current event.
    for single_event_detector in (
        detect_fault_reported,
        detect_low_battery,
        detect_overspeed,
    ):
        result = single_event_detector(event)
        if result is not None:
            pending.append(result)

    # Detectors that need the immediately prior event of this vehicle.
    prior = _get_prior_event(event)
    if prior is not None:
        for paired_detector in (
            detect_battery_drop_rate,
            detect_acceleration_spike,
        ):
            result = paired_detector(event, prior)
            if result is not None:
                pending.append(result)

    # Detector that needs the last N events of this vehicle.
    windowed = detect_battery_sensor_stuck(event)
    if windowed is not None:
        pending.append(windowed)

    if not pending:
        return []

    with transaction.atomic():
        for anomaly in pending:
            anomaly.save()
    return pending


def _get_prior_event(event: TelemetryEvent) -> TelemetryEvent | None:
    # Uses `timestamp` (edge clock), not `received_at`, so detection
    # stays correct under out-of-order arrival.
    return (
        TelemetryEvent.objects.filter(
            vehicle=event.vehicle, timestamp__lt=event.timestamp
        )
        .order_by('-timestamp')
        .first()
    )
