"""STUCK: vehicle reports `status=moving` while speed stays near zero
across the last N moving events.

Scheduled detector. Speed-based on purpose: cheaper than computing
lat/lon displacement, and a "stuck" vehicle that genuinely reports
speed > 0 is a different bug that belongs elsewhere.
"""
from __future__ import annotations

from collections import defaultdict

from django.db import transaction
from django.db.models import F, OuterRef, Subquery, Window
from django.db.models.functions import RowNumber

from apps.anomalies.constants import (
    STUCK_NEAR_ZERO_SPEED_MPS,
    STUCK_WINDOW_EVENTS,
    AnomalySeverity,
    AnomalyType,
)
from apps.anomalies.models import Anomaly
from apps.fleet.constants import VehicleStatus
from apps.fleet.models import Vehicle
from apps.telemetry.models import TelemetryEvent


def detect_stuck() -> list[Anomaly]:
    lookback_count = STUCK_WINDOW_EVENTS
    speed_threshold = STUCK_NEAR_ZERO_SPEED_MPS

    candidate_pks = list(
        Vehicle.objects.filter(
            current_status=VehicleStatus.MOVING
        ).values_list('pk', flat=True)
    )
    if not candidate_pks:
        return []

    # One query: ROW_NUMBER() over (vehicle_id, timestamp desc) +
    # filter row_number <= N gives the last N moving events per
    # candidate vehicle. Django wraps this as a subquery automatically
    # because the filter references a window annotation.
    recent_events_qs = (
        TelemetryEvent.objects.filter(
            vehicle_id__in=candidate_pks,
            status=VehicleStatus.MOVING,
        )
        .annotate(
            row_number=Window(
                expression=RowNumber(),
                partition_by=['vehicle_id'],
                order_by=F('timestamp').desc(),
            )
        )
        .filter(row_number__lte=lookback_count)
    )

    # Group by vehicle. Window output is newest-first per partition,
    # so each list ends up sorted [newest, ..., oldest].
    events_by_vehicle: defaultdict[int, list[TelemetryEvent]] = defaultdict(
        list
    )
    for evt in recent_events_qs:
        events_by_vehicle[evt.vehicle_id].append(evt)

    # One query for dedup: for each candidate, the source_event_id of
    # its most recent STUCK anomaly (None if there is none).
    latest_stuck_subq = (
        Anomaly.objects.filter(
            vehicle=OuterRef('pk'), type=AnomalyType.STUCK
        )
        .order_by('-detected_at')
        .values('source_event_id')[:1]
    )
    last_alert_source_by_vehicle: dict[int, int | None] = dict(
        Vehicle.objects.filter(pk__in=candidate_pks)
        .annotate(last_source=Subquery(latest_stuck_subq))
        .values_list('pk', 'last_source')
    )

    pending: list[Anomaly] = []
    for vehicle_pk in candidate_pks:
        lookback_window = events_by_vehicle.get(vehicle_pk, [])
        if len(lookback_window) < lookback_count:
            continue
        if not all(
            evt.speed_mps < speed_threshold for evt in lookback_window
        ):
            continue

        recent_pks = {evt.pk for evt in lookback_window}
        last_source = last_alert_source_by_vehicle.get(vehicle_pk)
        if last_source is not None and last_source in recent_pks:
            continue  # already alerted within this window

        newest = lookback_window[0]
        oldest = lookback_window[-1]
        max_speed = max(evt.speed_mps for evt in lookback_window)
        pending.append(
            Anomaly(
                vehicle_id=vehicle_pk,
                type=AnomalyType.STUCK,
                severity=AnomalySeverity.WARNING,
                source_event=newest,
                details={
                    'window_events': lookback_count,
                    'threshold_mps': speed_threshold,
                    'max_speed_mps': round(max_speed, 3),
                    'first_seen_at': oldest.timestamp.isoformat(),
                },
            )
        )

    if pending:
        with transaction.atomic():
            Anomaly.objects.bulk_create(pending)
    return pending
