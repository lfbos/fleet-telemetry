"""Dedup helpers shared across detectors that use a windowed approach."""
from __future__ import annotations

from collections.abc import Iterable

from apps.anomalies.constants import AnomalyType
from apps.anomalies.models import Anomaly
from apps.fleet.models import Vehicle


def already_alerted_within_window(
    vehicle: Vehicle,
    anomaly_type: AnomalyType,
    recent_event_pks: Iterable[int],
) -> bool:
    """True if the most recent anomaly of this type for the vehicle
    was raised from an event still inside the given window."""
    last = (
        Anomaly.objects.filter(vehicle=vehicle, type=anomaly_type)
        .order_by('-detected_at')
        .first()
    )
    if last is None:
        return False
    return last.source_event_id in set(recent_event_pks)
