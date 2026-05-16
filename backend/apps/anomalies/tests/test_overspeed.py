from __future__ import annotations

import pytest

from apps.anomalies.constants import (
    OVERSPEED_THRESHOLD_MPS,
    AnomalySeverity,
    AnomalyType,
)
from apps.anomalies.services import detect_event_anomalies
from apps.anomalies.tests.factories import fresh_event


@pytest.mark.django_db
def test_overspeed_triggers_above_threshold() -> None:
    event = fresh_event(speed_mps=OVERSPEED_THRESHOLD_MPS + 0.5)

    anomalies = detect_event_anomalies(event)
    overspeed = [a for a in anomalies if a.type == AnomalyType.OVERSPEED]
    assert len(overspeed) == 1
    assert overspeed[0].severity == AnomalySeverity.WARNING
    assert overspeed[0].details['threshold_mps'] == OVERSPEED_THRESHOLD_MPS


@pytest.mark.django_db
def test_overspeed_does_not_trigger_at_threshold() -> None:
    event = fresh_event(speed_mps=OVERSPEED_THRESHOLD_MPS)
    anomalies = detect_event_anomalies(event)
    assert not any(a.type == AnomalyType.OVERSPEED for a in anomalies)
