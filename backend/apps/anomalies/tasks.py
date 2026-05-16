from __future__ import annotations

import logging

from celery import shared_task

from apps.anomalies.detectors import chronic_fault_rate, stuck, telemetry_gap
from apps.anomalies.services import detect_event_anomalies
from apps.telemetry.models import TelemetryEvent

logger = logging.getLogger(__name__)


@shared_task(
    name='anomalies.detect_event_anomalies',
    autoretry_for=(),
    ignore_result=True,
)
def detect_event_anomalies_task(event_pk: int) -> None:
    """Run per-event anomaly detection asynchronously.

    Takes the event's primary key (Celery tasks should accept
    serializable args, not model instances) and re-fetches with the
    relations the detector needs to avoid N+1.
    """
    try:
        event = TelemetryEvent.objects.select_related(
            'vehicle', 'zone_entered'
        ).get(pk=event_pk)
    except TelemetryEvent.DoesNotExist:
        logger.warning(
            'detect_event_anomalies_task: event id=%s not found', event_pk
        )
        return
    detect_event_anomalies(event)


@shared_task(
    name='anomalies.run_scheduled_anomaly_detection',
    ignore_result=True,
)
def run_scheduled_anomaly_detection_task() -> dict[str, int]:
    """Run every scheduled (non-event-driven) detector in one tick.

    Returns `{detector_name: anomalies_created}`. If one detector
    raises, the whole task fails — Celery / Sentry surface it, and
    beat fires again on the next tick.
    """
    # Resolve via the module (not direct function imports) so tests
    # can patch each detector without late-binding surprises.
    runners = (
        ('telemetry_gap', telemetry_gap.detect_telemetry_gap),
        ('stuck', stuck.detect_stuck),
        ('chronic_fault_rate', chronic_fault_rate.detect_chronic_fault_rate),
    )
    return {name: len(runner()) for name, runner in runners}
