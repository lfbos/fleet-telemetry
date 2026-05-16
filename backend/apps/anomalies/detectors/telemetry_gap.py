"""TELEMETRY_GAP: vehicle stopped sending telemetry for longer than the threshold.

Scheduled detector. Dedup: skip if there's already a TELEMETRY_GAP
anomaly for the vehicle raised AFTER its current `last_seen_at`. Once
the vehicle reports again, `last_seen_at` moves forward and the next
silence period becomes alertable again.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import cast

from django.db import transaction
from django.db.models import OuterRef, Subquery
from django.utils import timezone

from apps.anomalies.constants import (
    TELEMETRY_GAP_CRITICAL_SECONDS,
    TELEMETRY_GAP_SECONDS,
    AnomalySeverity,
    AnomalyType,
)
from apps.anomalies.models import Anomaly
from apps.fleet.models import Vehicle


def detect_telemetry_gap() -> list[Anomaly]:
    now = timezone.now()
    threshold_dt = now - timedelta(seconds=TELEMETRY_GAP_SECONDS)
    critical_dt = now - timedelta(seconds=TELEMETRY_GAP_CRITICAL_SECONDS)

    # For each vehicle, fetch the timestamp of the most recent
    # TELEMETRY_GAP anomaly so we can dedup in one pass.
    latest_gap_at = (
        Anomaly.objects.filter(
            vehicle=OuterRef('pk'),
            type=AnomalyType.TELEMETRY_GAP,
        )
        .order_by('-detected_at')
        .values('detected_at')[:1]
    )

    silent = Vehicle.objects.filter(
        last_seen_at__isnull=False, last_seen_at__lt=threshold_dt
    ).annotate(latest_gap_at=Subquery(latest_gap_at))

    pending: list[Anomaly] = []
    for vehicle in silent:
        # The queryset already filtered `last_seen_at__isnull=False`,
        # but mypy can't follow that through; cast to keep it honest.
        last_seen = cast(datetime, vehicle.last_seen_at)

        if (
            vehicle.latest_gap_at is not None
            and vehicle.latest_gap_at > last_seen
        ):
            continue  # already alerted for this silence period

        severity = (
            AnomalySeverity.CRITICAL
            if last_seen < critical_dt
            else AnomalySeverity.WARNING
        )
        silent_seconds = (now - last_seen).total_seconds()
        pending.append(
            Anomaly(
                vehicle=vehicle,
                type=AnomalyType.TELEMETRY_GAP,
                severity=severity,
                source_event=None,
                details={
                    'silent_seconds': round(silent_seconds, 1),
                    'last_seen_at': last_seen.isoformat(),
                    'threshold_seconds': TELEMETRY_GAP_SECONDS,
                    'critical_threshold_seconds': TELEMETRY_GAP_CRITICAL_SECONDS,
                },
            )
        )

    if pending:
        with transaction.atomic():
            Anomaly.objects.bulk_create(pending)
    return pending
