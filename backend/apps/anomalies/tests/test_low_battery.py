from __future__ import annotations

import pytest

from apps.anomalies.constants import (
    LOW_BATTERY_CRITICAL_PCT,
    LOW_BATTERY_THRESHOLD_PCT,
    AnomalySeverity,
    AnomalyType,
)
from apps.anomalies.services import detect_event_anomalies
from apps.anomalies.tests.factories import fresh_event


@pytest.mark.django_db
def test_low_battery_warning_at_threshold_boundary() -> None:
    event = fresh_event(battery_pct=LOW_BATTERY_THRESHOLD_PCT - 1)

    anomalies = detect_event_anomalies(event)
    low_battery = [a for a in anomalies if a.type == AnomalyType.LOW_BATTERY]
    assert len(low_battery) == 1
    assert low_battery[0].severity == AnomalySeverity.WARNING


@pytest.mark.django_db
def test_low_battery_critical_below_critical_threshold() -> None:
    event = fresh_event(battery_pct=LOW_BATTERY_CRITICAL_PCT - 1)

    anomalies = detect_event_anomalies(event)
    low_battery = [a for a in anomalies if a.type == AnomalyType.LOW_BATTERY]
    assert len(low_battery) == 1
    assert low_battery[0].severity == AnomalySeverity.CRITICAL


@pytest.mark.django_db
def test_low_battery_does_not_trigger_at_or_above_threshold() -> None:
    event = fresh_event(battery_pct=LOW_BATTERY_THRESHOLD_PCT)
    anomalies = detect_event_anomalies(event)
    assert not any(a.type == AnomalyType.LOW_BATTERY for a in anomalies)
