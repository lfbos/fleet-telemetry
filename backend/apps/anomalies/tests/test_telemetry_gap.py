from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.anomalies.constants import (
    TELEMETRY_GAP_CRITICAL_SECONDS,
    TELEMETRY_GAP_SECONDS,
    AnomalySeverity,
)
from apps.anomalies.detectors.telemetry_gap import detect_telemetry_gap
from apps.anomalies.models import Anomaly
from apps.fleet.models import Vehicle
from apps.fleet.tests.factories import VehicleFactory


@pytest.mark.django_db
def test_telemetry_gap_warning_after_threshold() -> None:
    Vehicle.objects.all().update(last_seen_at=None)
    now = timezone.now()
    vehicle = VehicleFactory(
        vehicle_id='gap-warn',
        last_seen_at=now - timedelta(seconds=TELEMETRY_GAP_SECONDS + 30),
    )

    pending = detect_telemetry_gap()

    fired = [a for a in pending if a.vehicle_id == vehicle.pk]
    assert len(fired) == 1
    assert fired[0].severity == AnomalySeverity.WARNING
    assert fired[0].source_event_id is None


@pytest.mark.django_db
def test_telemetry_gap_critical_past_critical_threshold() -> None:
    Vehicle.objects.all().update(last_seen_at=None)
    now = timezone.now()
    vehicle = VehicleFactory(
        vehicle_id='gap-crit',
        last_seen_at=now
        - timedelta(seconds=TELEMETRY_GAP_CRITICAL_SECONDS + 60),
    )

    pending = detect_telemetry_gap()

    fired = [a for a in pending if a.vehicle_id == vehicle.pk]
    assert len(fired) == 1
    assert fired[0].severity == AnomalySeverity.CRITICAL


@pytest.mark.django_db
def test_telemetry_gap_no_fire_for_fresh_vehicle() -> None:
    Vehicle.objects.all().update(last_seen_at=None)
    vehicle = VehicleFactory(
        vehicle_id='gap-fresh',
        last_seen_at=timezone.now() - timedelta(seconds=5),
    )
    pending = detect_telemetry_gap()
    assert not any(a.vehicle_id == vehicle.pk for a in pending)


@pytest.mark.django_db
def test_telemetry_gap_skips_never_seen_vehicle() -> None:
    """Vehicles that never connected are out of scope for this detector."""
    Vehicle.objects.all().update(last_seen_at=None)
    vehicle = VehicleFactory(vehicle_id='gap-never', last_seen_at=None)
    pending = detect_telemetry_gap()
    assert not any(a.vehicle_id == vehicle.pk for a in pending)


@pytest.mark.django_db
def test_telemetry_gap_dedups_within_silence_period() -> None:
    Vehicle.objects.all().update(last_seen_at=None)
    now = timezone.now()
    VehicleFactory(
        vehicle_id='gap-dedup',
        last_seen_at=now - timedelta(seconds=TELEMETRY_GAP_SECONDS + 30),
    )

    first = detect_telemetry_gap()
    second = detect_telemetry_gap()

    assert len(first) == 1
    assert len(second) == 0


@pytest.mark.django_db
def test_telemetry_gap_refires_after_vehicle_reports_again() -> None:
    """Vehicle reported → got silent → was alerted. Then it reported
    again (last_seen_at advances), then went silent again. The detector
    must alert for the NEW silence period."""
    Vehicle.objects.all().update(last_seen_at=None)
    now = timezone.now()
    vehicle = VehicleFactory(
        vehicle_id='gap-rearm',
        last_seen_at=now - timedelta(seconds=TELEMETRY_GAP_SECONDS + 30),
    )
    first = detect_telemetry_gap()
    assert len(first) == 1

    # Simulate the first alert being from an earlier silence period by
    # backdating it. Then the vehicle reports fresh (last_seen_at moves
    # forward, still old enough to be silent again — which is what we
    # want to alert on).
    Anomaly.objects.filter(vehicle=vehicle).update(
        detected_at=now - timedelta(hours=1)
    )
    vehicle.last_seen_at = now - timedelta(seconds=TELEMETRY_GAP_SECONDS + 5)
    vehicle.save(update_fields=['last_seen_at'])

    second = detect_telemetry_gap()
    fired = [a for a in second if a.vehicle_id == vehicle.pk]
    assert len(fired) == 1, (
        'a new silence period after a fresh report should trigger again'
    )
