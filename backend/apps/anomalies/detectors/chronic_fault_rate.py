"""CHRONIC_FAULT_RATE: a vehicle accumulated at least
`CHRONIC_FAULT_RATE_THRESHOLD` faults within the last
`CHRONIC_FAULT_RATE_WINDOW_DAYS` days.

Scheduled detector. Dedup: skip if an anomaly for this vehicle
already exists inside the current window.
"""
from __future__ import annotations

from datetime import timedelta

from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from apps.anomalies.constants import (
    CHRONIC_FAULT_RATE_THRESHOLD,
    CHRONIC_FAULT_RATE_WINDOW_DAYS,
    AnomalySeverity,
    AnomalyType,
)
from apps.anomalies.models import Anomaly
from apps.fleet.models import MaintenanceRecord


def detect_chronic_fault_rate() -> list[Anomaly]:
    now = timezone.now()
    window_start = now - timedelta(days=CHRONIC_FAULT_RATE_WINDOW_DAYS)

    # vehicle_id -> fault count in the window. Vehicles with zero
    # faults are not in the result.
    faults_by_vehicle: dict[int, int] = dict(
        MaintenanceRecord.objects.filter(opened_at__gte=window_start)
        .values('vehicle_id')
        .annotate(n=Count('id'))
        .values_list('vehicle_id', 'n')
    )

    # Prefetch the dedup set so we don't hit the DB once per candidate.
    already_alerted_pks: set[int] = set(
        Anomaly.objects.filter(
            type=AnomalyType.CHRONIC_FAULT_RATE,
            detected_at__gte=window_start,
        ).values_list('vehicle_id', flat=True)
    )

    pending: list[Anomaly] = []
    for vehicle_pk, fault_count in faults_by_vehicle.items():
        if fault_count < CHRONIC_FAULT_RATE_THRESHOLD:
            continue
        if vehicle_pk in already_alerted_pks:
            continue
        pending.append(
            Anomaly(
                vehicle_id=vehicle_pk,
                type=AnomalyType.CHRONIC_FAULT_RATE,
                severity=AnomalySeverity.WARNING,
                source_event=None,
                details={
                    'window_days': CHRONIC_FAULT_RATE_WINDOW_DAYS,
                    'fault_count': fault_count,
                    'threshold': CHRONIC_FAULT_RATE_THRESHOLD,
                },
            )
        )

    if pending:
        with transaction.atomic():
            Anomaly.objects.bulk_create(pending)
    return pending
