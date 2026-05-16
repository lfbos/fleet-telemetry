from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.anomalies.constants import (
    STUCK_NEAR_ZERO_SPEED_MPS,
    STUCK_WINDOW_EVENTS,
    AnomalySeverity,
)
from apps.anomalies.detectors.stuck import detect_stuck
from apps.fleet.constants import VehicleStatus
from apps.fleet.models import Vehicle
from apps.fleet.tests.factories import VehicleFactory
from apps.telemetry.tests.factories import TelemetryEventFactory


def _seed_stuck_window(
    *, n: int = STUCK_WINDOW_EVENTS, speed_mps: float = 0.0
) -> Vehicle:
    """Create N status=moving events for one vehicle at the given speed."""
    vehicle = VehicleFactory(current_status=VehicleStatus.MOVING)
    now = timezone.now()
    for i in range(n):
        TelemetryEventFactory(
            vehicle=vehicle,
            timestamp=now - timedelta(seconds=(n - i)),
            status=VehicleStatus.MOVING,
            speed_mps=speed_mps,
        )
    return vehicle


@pytest.mark.django_db
def test_stuck_fires_when_speed_stays_near_zero() -> None:
    vehicle = _seed_stuck_window(speed_mps=0.0)
    pending = detect_stuck()
    fired = [a for a in pending if a.vehicle_id == vehicle.pk]
    assert len(fired) == 1
    assert fired[0].severity == AnomalySeverity.WARNING
    assert fired[0].details['max_speed_mps'] < STUCK_NEAR_ZERO_SPEED_MPS


@pytest.mark.django_db
def test_stuck_no_fire_when_speed_is_nontrivial() -> None:
    vehicle = _seed_stuck_window(speed_mps=1.0)
    pending = detect_stuck()
    assert not any(a.vehicle_id == vehicle.pk for a in pending)


@pytest.mark.django_db
def test_stuck_no_fire_when_status_not_moving() -> None:
    vehicle = _seed_stuck_window(speed_mps=0.0)
    vehicle.current_status = VehicleStatus.IDLE
    vehicle.save(update_fields=['current_status'])
    pending = detect_stuck()
    assert not any(a.vehicle_id == vehicle.pk for a in pending)


@pytest.mark.django_db
def test_stuck_no_fire_below_window_size() -> None:
    _seed_stuck_window(n=STUCK_WINDOW_EVENTS - 1, speed_mps=0.0)
    pending = detect_stuck()
    assert len(pending) == 0


@pytest.mark.django_db
def test_stuck_dedups_within_window() -> None:
    vehicle = _seed_stuck_window(speed_mps=0.0)
    first = detect_stuck()
    assert any(a.vehicle_id == vehicle.pk for a in first)

    second = detect_stuck()
    assert not any(a.vehicle_id == vehicle.pk for a in second)
