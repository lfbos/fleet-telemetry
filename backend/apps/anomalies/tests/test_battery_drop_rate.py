from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.anomalies.constants import AnomalySeverity, AnomalyType
from apps.anomalies.services import detect_event_anomalies
from apps.fleet.tests.factories import VehicleFactory
from apps.telemetry.tests.factories import TelemetryEventFactory


@pytest.mark.django_db
def test_battery_drop_rate_warning_above_threshold() -> None:
    vehicle = VehicleFactory()
    now = timezone.now()
    prior = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now - timedelta(seconds=60), battery_pct=80
    )
    # 20% drop in 60s = 20%/min, above the warning threshold (10%/min).
    event = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now, battery_pct=60
    )

    anomalies = detect_event_anomalies(event)
    drop = [a for a in anomalies if a.type == AnomalyType.BATTERY_DROP_RATE]
    assert len(drop) == 1
    assert drop[0].severity == AnomalySeverity.WARNING
    assert drop[0].details['rate_pct_per_min'] == 20.0
    assert drop[0].source_event_id == event.pk
    assert prior.pk  # silence unused warning


@pytest.mark.django_db
def test_battery_drop_rate_critical_above_critical_threshold() -> None:
    vehicle = VehicleFactory()
    now = timezone.now()
    TelemetryEventFactory(
        vehicle=vehicle, timestamp=now - timedelta(seconds=60), battery_pct=80
    )
    # 40% drop in 60s = 40%/min, above critical threshold (30%/min).
    event = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now, battery_pct=40
    )

    anomalies = detect_event_anomalies(event)
    drop = [a for a in anomalies if a.type == AnomalyType.BATTERY_DROP_RATE]
    assert len(drop) == 1
    assert drop[0].severity == AnomalySeverity.CRITICAL


@pytest.mark.django_db
def test_battery_drop_rate_no_anomaly_when_under_threshold() -> None:
    vehicle = VehicleFactory()
    now = timezone.now()
    TelemetryEventFactory(
        vehicle=vehicle, timestamp=now - timedelta(seconds=600), battery_pct=80
    )
    # 5% drop in 600s = 0.5%/min, well under the warning threshold.
    event = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now, battery_pct=75
    )
    anomalies = detect_event_anomalies(event)
    assert not any(a.type == AnomalyType.BATTERY_DROP_RATE for a in anomalies)


@pytest.mark.django_db
def test_battery_drop_rate_no_anomaly_when_no_prior() -> None:
    event = TelemetryEventFactory(battery_pct=10)
    anomalies = detect_event_anomalies(event)
    assert not any(a.type == AnomalyType.BATTERY_DROP_RATE for a in anomalies)


@pytest.mark.django_db
def test_battery_drop_rate_skips_when_battery_increases() -> None:
    vehicle = VehicleFactory()
    now = timezone.now()
    TelemetryEventFactory(
        vehicle=vehicle, timestamp=now - timedelta(seconds=60), battery_pct=40
    )
    # Going UP, not down — phantom-rise belongs to the roadmap, not here.
    event = TelemetryEventFactory(
        vehicle=vehicle, timestamp=now, battery_pct=80
    )
    anomalies = detect_event_anomalies(event)
    assert not any(a.type == AnomalyType.BATTERY_DROP_RATE for a in anomalies)
