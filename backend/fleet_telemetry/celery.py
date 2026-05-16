"""Celery app for fleet_telemetry.

Per-event anomaly detection runs as a Celery task (`detect_event_anomalies_task`)
so the ingest API responds immediately rather than waiting on detection.
The signal receiver in `apps/anomalies/signals.py` dispatches the task.

In tests `CELERY_TASK_ALWAYS_EAGER=true` (default) keeps the task
synchronous so no broker / worker is needed. Production sets it false
and runs a Celery worker that consumes from the Redis broker.
"""
from __future__ import annotations

import os

from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fleet_telemetry.settings')

app = Celery('fleet_telemetry')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
