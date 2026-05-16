from __future__ import annotations

import pytest

from apps.anomalies.constants import AnomalySeverity, AnomalyType
from apps.anomalies.models import Anomaly
from apps.anomalies.services import detect_event_anomalies
from apps.anomalies.tests.factories import fresh_event
from apps.fleet.constants import VehicleStatus


@pytest.mark.django_db
def test_fault_reported_creates_anomaly() -> None:
    event = fresh_event(status=VehicleStatus.FAULT, error_codes=['E101'])

    anomalies = detect_event_anomalies(event)

    assert len(anomalies) == 1
    a = anomalies[0]
    assert a.type == AnomalyType.FAULT_REPORTED
    assert a.severity == AnomalySeverity.WARNING
    assert a.source_event_id == event.pk
    assert a.details['error_codes'] == ['E101']
    assert Anomaly.objects.filter(type=AnomalyType.FAULT_REPORTED).count() == 1


@pytest.mark.django_db
def test_fault_reported_does_not_trigger_for_other_statuses() -> None:
    for status in (
        VehicleStatus.IDLE,
        VehicleStatus.MOVING,
        VehicleStatus.CHARGING,
    ):
        Anomaly.objects.all().delete()
        event = fresh_event(status=status, speed_mps=1.0)
        anomalies = detect_event_anomalies(event)
        assert not any(
            a.type == AnomalyType.FAULT_REPORTED for a in anomalies
        ), f'unexpected FAULT_REPORTED for status={status}'
