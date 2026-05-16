"""Tests for the per-event dispatcher (`detect_event_anomalies`).

Cross-detector behaviors live here: an event triggering multiple
detectors at once, healthy events producing nothing, single-event +
paired detectors firing together, out-of-order events not finding a
"future" prior.
"""
from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.anomalies.constants import (
    OVERSPEED_THRESHOLD_MPS,
    AnomalyType,
)
from apps.anomalies.models import Anomaly
from apps.anomalies.services import detect_event_anomalies
from apps.anomalies.tests.factories import fresh_event
from apps.fleet.constants import VehicleStatus
from apps.fleet.tests.factories import VehicleFactory
from apps.telemetry.tests.factories import TelemetryEventFactory


@pytest.mark.django_db
def test_event_can_trigger_multiple_anomalies() -> None:
    """A faulted, low-battery, overspeed event should fire 3 detectors at once."""
    event = fresh_event(
        status=VehicleStatus.FAULT,
        battery_pct=3,
        speed_mps=OVERSPEED_THRESHOLD_MPS + 1,
        error_codes=['E_MULTI'],
    )

    anomalies = detect_event_anomalies(event)
    types = {a.type for a in anomalies}
    assert AnomalyType.FAULT_REPORTED in types
    assert AnomalyType.LOW_BATTERY in types
    assert AnomalyType.OVERSPEED in types
    assert len(anomalies) == 3


@pytest.mark.django_db
def test_healthy_event_creates_no_anomalies() -> None:
    event = fresh_event(
        status=VehicleStatus.MOVING,
        speed_mps=1.5,
        battery_pct=90,
        error_codes=[],
    )
    assert detect_event_anomalies(event) == []
    assert not Anomaly.objects.filter(source_event=event).exists()


@pytest.mark.django_db
def test_single_event_and_paired_detectors_can_both_fire() -> None:
    """One event triggering both LOW_BATTERY (single-event) and
    BATTERY_DROP_RATE (paired) gets both anomalies."""
    vehicle = VehicleFactory()
    now = timezone.now()
    TelemetryEventFactory(
        vehicle=vehicle, timestamp=now - timedelta(seconds=60), battery_pct=20
    )
    # Drops to 5 (critical) at a high rate.
    event = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now, battery_pct=5
    )

    anomalies = detect_event_anomalies(event)
    types = {a.type for a in anomalies}
    assert AnomalyType.LOW_BATTERY in types
    assert AnomalyType.BATTERY_DROP_RATE in types


@pytest.mark.django_db
def test_out_of_order_event_does_not_fire_paired_against_future() -> None:
    """A late-arriving event with timestamp earlier than the 'current'
    one must not pick the future event as its prior."""
    vehicle = VehicleFactory()
    now = timezone.now()
    # First in DB but with a LATER timestamp.
    TelemetryEventFactory(vehicle=vehicle, timestamp=now, battery_pct=80)
    # Late event arrives with EARLIER timestamp — no prior should be
    # found (the "future" event must not count as prior for this one).
    late = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now - timedelta(seconds=60), battery_pct=50
    )
    anomalies = detect_event_anomalies(late)
    assert not any(a.type == AnomalyType.BATTERY_DROP_RATE for a in anomalies)
