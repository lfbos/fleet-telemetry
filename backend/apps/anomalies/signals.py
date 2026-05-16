from __future__ import annotations

from typing import Any

from django.dispatch import receiver

from apps.anomalies.tasks import detect_event_anomalies_task
from apps.telemetry.signals import telemetry_event_committed


@receiver(
    telemetry_event_committed,
    dispatch_uid='anomalies.detect_event_anomalies',
)
def _dispatch_event_detection(
    sender: Any, event: Any, **kwargs: Any
) -> None:
    """Dispatch per-event anomaly detection to a Celery worker.

    With `CELERY_TASK_ALWAYS_EAGER=True` (tests, single-process dev)
    the task runs inline. With a worker process consuming from the
    Redis broker, ingest returns immediately and detection runs
    asynchronously.
    """
    detect_event_anomalies_task.delay(event.pk)
