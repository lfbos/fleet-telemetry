from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.anomalies.constants import (
    BATTERY_SENSOR_STUCK_WINDOW_EVENTS,
    AnomalyType,
)
from apps.anomalies.services import detect_event_anomalies
from apps.fleet.constants import VehicleStatus
from apps.fleet.tests.factories import VehicleFactory
from apps.telemetry.models import TelemetryEvent
from apps.telemetry.tests.factories import TelemetryEventFactory


def _seed_chain(
    *,
    n: int,
    seconds_apart: float = 1.0,
    base: dict | None = None,
) -> list[TelemetryEvent]:
    """Create N events for one vehicle, newest last, spaced `seconds_apart`."""
    base = base or {}
    vehicle = VehicleFactory()
    now = timezone.now()
    events: list[TelemetryEvent] = []
    for i in range(n):
        ts = now - timedelta(seconds=(n - 1 - i) * seconds_apart)
        events.append(
            TelemetryEventFactory(
                vehicle=vehicle,
                timestamp=ts,
                **base,
            )
        )
    return events


@pytest.mark.django_db
def test_battery_sensor_stuck_fires_after_n_moving_events_same_pct() -> None:
    events = _seed_chain(
        n=BATTERY_SENSOR_STUCK_WINDOW_EVENTS,
        seconds_apart=1.0,
        base={'status': VehicleStatus.MOVING, 'battery_pct': 70},
    )
    last_event = events[-1]
    anomalies = detect_event_anomalies(last_event)
    stuck = [
        a for a in anomalies if a.type == AnomalyType.BATTERY_SENSOR_STUCK
    ]
    assert len(stuck) == 1
    assert stuck[0].details['battery_pct'] == 70
    assert stuck[0].details['window_events'] == BATTERY_SENSOR_STUCK_WINDOW_EVENTS


@pytest.mark.django_db
def test_battery_sensor_stuck_does_not_fire_below_window() -> None:
    events = _seed_chain(
        n=BATTERY_SENSOR_STUCK_WINDOW_EVENTS - 1,
        base={'status': VehicleStatus.MOVING, 'battery_pct': 70},
    )
    anomalies = detect_event_anomalies(events[-1])
    assert not any(
        a.type == AnomalyType.BATTERY_SENSOR_STUCK for a in anomalies
    )


@pytest.mark.django_db
def test_battery_sensor_stuck_does_not_fire_if_pct_varies() -> None:
    """One varying pct in the window should defuse the detector."""
    vehicle = VehicleFactory()
    now = timezone.now()
    for i in range(BATTERY_SENSOR_STUCK_WINDOW_EVENTS - 1):
        TelemetryEventFactory(
            vehicle=vehicle,
            timestamp=now - timedelta(seconds=(BATTERY_SENSOR_STUCK_WINDOW_EVENTS - i)),
            status=VehicleStatus.MOVING,
            battery_pct=70,
        )
    # Inject one varying event in the middle.
    TelemetryEventFactory(
        vehicle=vehicle,
        timestamp=now - timedelta(seconds=1),
        status=VehicleStatus.MOVING,
        battery_pct=69,
    )
    current = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now, status=VehicleStatus.MOVING, battery_pct=70
    )
    anomalies = detect_event_anomalies(current)
    assert not any(
        a.type == AnomalyType.BATTERY_SENSOR_STUCK for a in anomalies
    )


@pytest.mark.django_db
def test_battery_sensor_stuck_ignores_non_moving_events() -> None:
    """Idle/charging/fault events between moving events are skipped,
    not counted against the window. As long as there are N moving
    events with the same battery_pct, the detector still fires."""
    vehicle = VehicleFactory()
    now = timezone.now()
    # N moving events at battery_pct=70.
    for i in range(BATTERY_SENSOR_STUCK_WINDOW_EVENTS):
        TelemetryEventFactory(
            vehicle=vehicle,
            timestamp=now
            - timedelta(seconds=(BATTERY_SENSOR_STUCK_WINDOW_EVENTS - i + 5)),
            status=VehicleStatus.MOVING,
            battery_pct=70,
        )
    # An idle event interleaved in the recent past — should be skipped.
    TelemetryEventFactory(
        vehicle=vehicle,
        timestamp=now - timedelta(seconds=2),
        status=VehicleStatus.IDLE,
        battery_pct=70,
    )
    # Run detection on a fresh moving event at the same battery_pct.
    current = TelemetryEventFactory(
        vehicle=vehicle,
        timestamp=now,
        status=VehicleStatus.MOVING,
        battery_pct=70,
    )
    anomalies = detect_event_anomalies(current)
    assert any(
        a.type == AnomalyType.BATTERY_SENSOR_STUCK for a in anomalies
    )


@pytest.mark.django_db
def test_battery_sensor_stuck_deduplicates_within_window() -> None:
    """Once we fire, we don't refire while the same window applies."""
    events = _seed_chain(
        n=BATTERY_SENSOR_STUCK_WINDOW_EVENTS,
        seconds_apart=1.0,
        base={'status': VehicleStatus.MOVING, 'battery_pct': 70},
    )
    # First fire on the last event.
    first_anomalies = detect_event_anomalies(events[-1])
    assert any(
        a.type == AnomalyType.BATTERY_SENSOR_STUCK for a in first_anomalies
    )

    # New event arrives, still stuck at 70%, status=moving. Should NOT
    # produce a second anomaly because the previous one's source event
    # is still in the window.
    next_event = TelemetryEventFactory(
        vehicle=events[-1].vehicle,
        timestamp=events[-1].timestamp + timedelta(seconds=1),
        status=VehicleStatus.MOVING,
        battery_pct=70,
    )
    next_anomalies = detect_event_anomalies(next_event)
    assert not any(
        a.type == AnomalyType.BATTERY_SENSOR_STUCK for a in next_anomalies
    )
