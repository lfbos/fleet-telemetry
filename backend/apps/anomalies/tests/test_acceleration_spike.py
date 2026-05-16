from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.anomalies.constants import ACCELERATION_SPIKE_MPS2, AnomalyType
from apps.anomalies.services import detect_event_anomalies
from apps.fleet.tests.factories import VehicleFactory
from apps.telemetry.tests.factories import TelemetryEventFactory


@pytest.mark.django_db
def test_acceleration_spike_fires_on_sudden_speedup() -> None:
    vehicle = VehicleFactory()
    now = timezone.now()
    TelemetryEventFactory(
        vehicle=vehicle, timestamp=now - timedelta(seconds=1), speed_mps=0.5
    )
    # 0.5 → 4.0 m/s in 1s = 3.5 m/s², well above 2.0 m/s² threshold.
    event = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now, speed_mps=4.0
    )
    anomalies = detect_event_anomalies(event)
    spikes = [a for a in anomalies if a.type == AnomalyType.ACCELERATION_SPIKE]
    assert len(spikes) == 1
    assert spikes[0].details['acceleration_mps2'] == 3.5


@pytest.mark.django_db
def test_acceleration_spike_fires_on_sudden_braking() -> None:
    """|Δspeed| means both acceleration and braking trigger."""
    vehicle = VehicleFactory()
    now = timezone.now()
    TelemetryEventFactory(
        vehicle=vehicle, timestamp=now - timedelta(seconds=1), speed_mps=4.0
    )
    event = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now, speed_mps=0.5
    )
    anomalies = detect_event_anomalies(event)
    spikes = [a for a in anomalies if a.type == AnomalyType.ACCELERATION_SPIKE]
    assert len(spikes) == 1


@pytest.mark.django_db
def test_acceleration_spike_skips_smooth_change() -> None:
    vehicle = VehicleFactory()
    now = timezone.now()
    TelemetryEventFactory(
        vehicle=vehicle, timestamp=now - timedelta(seconds=2), speed_mps=1.0
    )
    # 1.0 → 1.5 m/s in 2s = 0.25 m/s² — well under threshold.
    event = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now, speed_mps=1.5
    )
    anomalies = detect_event_anomalies(event)
    assert not any(a.type == AnomalyType.ACCELERATION_SPIKE for a in anomalies)


@pytest.mark.django_db
def test_acceleration_spike_at_threshold_does_not_fire() -> None:
    vehicle = VehicleFactory()
    now = timezone.now()
    TelemetryEventFactory(
        vehicle=vehicle, timestamp=now - timedelta(seconds=1), speed_mps=0.0
    )
    # Exactly threshold (2.0 m/s in 1s); detector uses `>`, not `>=`.
    event = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now, speed_mps=ACCELERATION_SPIKE_MPS2
    )
    anomalies = detect_event_anomalies(event)
    assert not any(a.type == AnomalyType.ACCELERATION_SPIKE for a in anomalies)
