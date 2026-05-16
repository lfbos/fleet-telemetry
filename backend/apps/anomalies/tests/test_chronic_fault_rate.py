from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.anomalies.constants import (
    CHRONIC_FAULT_RATE_WINDOW_DAYS,
    AnomalyType,
)
from apps.anomalies.detectors.chronic_fault_rate import (
    detect_chronic_fault_rate,
)
from apps.anomalies.models import Anomaly
from apps.fleet.tests.factories import (
    MaintenanceRecordFactory,
    VehicleFactory,
)


@pytest.mark.django_db
def test_chronic_fault_rate_fires_above_threshold() -> None:
    Anomaly.objects.filter(type=AnomalyType.CHRONIC_FAULT_RATE).delete()
    bad = VehicleFactory(vehicle_id='chronic-bad')
    for _ in range(10):  # well above threshold (3)
        MaintenanceRecordFactory(vehicle=bad)

    pending = detect_chronic_fault_rate()

    fired = [a for a in pending if a.vehicle_id == bad.pk]
    assert len(fired) == 1
    assert fired[0].details['fault_count'] == 10
    assert fired[0].details['window_days'] == CHRONIC_FAULT_RATE_WINDOW_DAYS


@pytest.mark.django_db
def test_chronic_fault_rate_silent_when_no_faults() -> None:
    Anomaly.objects.filter(type=AnomalyType.CHRONIC_FAULT_RATE).delete()
    assert detect_chronic_fault_rate() == []


@pytest.mark.django_db
def test_chronic_fault_rate_skips_below_threshold() -> None:
    """A vehicle with fewer faults than the threshold does not fire."""
    Anomaly.objects.filter(type=AnomalyType.CHRONIC_FAULT_RATE).delete()
    bad = VehicleFactory(vehicle_id='chronic-floor')
    for _ in range(2):  # only 2, under threshold (3)
        MaintenanceRecordFactory(vehicle=bad)

    pending = detect_chronic_fault_rate()
    assert not any(a.vehicle_id == bad.pk for a in pending)


@pytest.mark.django_db
def test_chronic_fault_rate_dedups_within_window() -> None:
    Anomaly.objects.filter(type=AnomalyType.CHRONIC_FAULT_RATE).delete()
    bad = VehicleFactory(vehicle_id='chronic-dedup')
    for _ in range(10):
        MaintenanceRecordFactory(vehicle=bad)

    first = detect_chronic_fault_rate()
    second = detect_chronic_fault_rate()
    assert len(first) == 1
    assert len(second) == 0


@pytest.mark.django_db
def test_chronic_fault_rate_ignores_old_maintenance() -> None:
    """Records older than the window should not count."""
    Anomaly.objects.filter(type=AnomalyType.CHRONIC_FAULT_RATE).delete()
    bad = VehicleFactory(vehicle_id='chronic-old')
    # Create 10 old records (outside window).
    old_dt = timezone.now() - timedelta(
        days=CHRONIC_FAULT_RATE_WINDOW_DAYS + 5
    )
    for _ in range(10):
        rec = MaintenanceRecordFactory(vehicle=bad)
        # `opened_at` has auto_now_add=True; bypass it.
        type(rec).objects.filter(pk=rec.pk).update(opened_at=old_dt)

    pending = detect_chronic_fault_rate()
    assert not any(a.vehicle_id == bad.pk for a in pending)
