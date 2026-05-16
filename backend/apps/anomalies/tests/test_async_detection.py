from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from apps.anomalies.constants import (
    STUCK_WINDOW_EVENTS,
    TELEMETRY_GAP_SECONDS,
    AnomalyType,
)
from apps.anomalies.models import Anomaly
from apps.anomalies.tasks import (
    detect_event_anomalies_task,
    run_scheduled_anomaly_detection_task,
)
from apps.fleet.constants import VehicleStatus
from apps.fleet.models import Vehicle
from apps.fleet.tests.factories import MaintenanceRecordFactory, VehicleFactory
from apps.telemetry.tests.factories import TelemetryEventFactory


@pytest.mark.django_db
def test_task_dispatch_via_delay_runs_eagerly() -> None:
    """With `CELERY_TASK_ALWAYS_EAGER=True`, `.delay()` runs inline
    and the detector creates anomalies as expected."""
    vehicle = VehicleFactory()
    event = TelemetryEventFactory(
        vehicle=vehicle,
        timestamp=timezone.now(),
        battery_pct=3,
        status=VehicleStatus.MOVING,
    )

    detect_event_anomalies_task.delay(event.pk)

    types = set(
        Anomaly.objects.filter(source_event=event).values_list(
            'type', flat=True
        )
    )
    assert 'low_battery' in types


@pytest.mark.django_db
def test_task_handles_missing_event_id() -> None:
    """If the event was deleted between dispatch and execution, the
    task logs and returns rather than raising."""
    # Should not raise.
    detect_event_anomalies_task.delay(999_999)


@pytest.mark.django_db
def test_signal_dispatches_task_not_direct_call() -> None:
    """The signal receiver calls `detect_event_anomalies_task.delay`,
    not the synchronous function. This is what lets a real Celery
    worker take over in production."""
    from apps.telemetry.signals import telemetry_event_committed

    vehicle = VehicleFactory()
    event = TelemetryEventFactory(vehicle=vehicle, timestamp=timezone.now())

    with patch(
        'apps.anomalies.signals.detect_event_anomalies_task.delay'
    ) as mock_delay:
        telemetry_event_committed.send_robust(
            sender=type(event), event=event
        )

    mock_delay.assert_called_once_with(event.pk)


@pytest.mark.django_db
def test_run_scheduled_anomaly_detection_calls_each_detector() -> None:
    """Each scheduled detector runs exactly once per tick."""
    with (
        patch(
            'apps.anomalies.tasks.telemetry_gap.detect_telemetry_gap',
            return_value=[],
        ) as gap,
        patch(
            'apps.anomalies.tasks.stuck.detect_stuck', return_value=[]
        ) as stuck,
        patch(
            'apps.anomalies.tasks.chronic_fault_rate.detect_chronic_fault_rate',
            return_value=[],
        ) as chronic,
    ):
        run_scheduled_anomaly_detection_task.delay()

    gap.assert_called_once_with()
    stuck.assert_called_once_with()
    chronic.assert_called_once_with()


@pytest.mark.django_db
def test_scheduled_task_runs_all_detectors_end_to_end() -> None:
    """Real detectors (no mocks): each scheduled detector fires once
    when its triggering condition is present."""
    Anomaly.objects.all().delete()
    Vehicle.objects.all().update(last_seen_at=None)

    now = timezone.now()
    # TELEMETRY_GAP trigger.
    VehicleFactory(
        vehicle_id='cmd-gap',
        last_seen_at=now - timedelta(seconds=TELEMETRY_GAP_SECONDS + 60),
    )
    # STUCK trigger.
    stuck_vehicle = VehicleFactory(
        vehicle_id='cmd-stuck', current_status=VehicleStatus.MOVING
    )
    for i in range(STUCK_WINDOW_EVENTS):
        TelemetryEventFactory(
            vehicle=stuck_vehicle,
            timestamp=now - timedelta(seconds=(STUCK_WINDOW_EVENTS - i)),
            status=VehicleStatus.MOVING,
            speed_mps=0.0,
        )
    # CHRONIC_FAULT_RATE trigger.
    chronic_vehicle = VehicleFactory(vehicle_id='cmd-chronic')
    for _ in range(10):
        MaintenanceRecordFactory(vehicle=chronic_vehicle)

    run_scheduled_anomaly_detection_task.delay()

    types = set(Anomaly.objects.values_list('type', flat=True))
    assert AnomalyType.TELEMETRY_GAP in types
    assert AnomalyType.STUCK in types
    assert AnomalyType.CHRONIC_FAULT_RATE in types
