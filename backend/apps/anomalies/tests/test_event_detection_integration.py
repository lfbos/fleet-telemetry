"""HTTP-level integration: posting a telemetry event runs detection.

These tests cross the whole stack (Django Ninja → ingest → signal →
Celery eager task → detector) so they live separately from the
per-detector unit tests.
"""
from __future__ import annotations

import json
from unittest.mock import patch

import pytest
from django.utils import timezone

from apps.anomalies.models import Anomaly
from apps.telemetry.models import TelemetryEvent


@pytest.mark.django_db
def test_post_telemetry_event_triggers_anomaly_detection(
    client, api_url: str
) -> None:
    """End-to-end: ingest a low-battery event and assert the API
    surfaces a LOW_BATTERY anomaly via GET /anomalies."""
    payload = {
        'vehicle_id': 'v-1',
        'timestamp': timezone.now().isoformat(),
        'lat': 37.41,
        'lon': -122.08,
        'battery_pct': 3,  # critical
        'speed_mps': 1.0,
        'status': 'moving',
        'error_codes': [],
        'zone_entered': None,
    }

    response = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload),
        content_type='application/json',
    )
    assert response.status_code == 201

    list_resp = client.get(f'{api_url}/anomalies?vehicle_id=v-1')
    body = list_resp.json()
    types = {a['type'] for a in body['anomalies']}
    assert 'low_battery' in types
    low_battery = next(
        a for a in body['anomalies'] if a['type'] == 'low_battery'
    )
    assert low_battery['severity'] == 'critical'


@pytest.mark.django_db
def test_detection_failure_does_not_break_ingest(client, api_url: str) -> None:
    """If detection raises, the ingest response must still be 201 and the
    TelemetryEvent must be committed."""
    payload = {
        'vehicle_id': 'v-1',
        'timestamp': timezone.now().isoformat(),
        'lat': 37.41,
        'lon': -122.08,
        'battery_pct': 80,
        'speed_mps': 1.0,
        'status': 'moving',
        'error_codes': [],
        'zone_entered': None,
    }

    # Patch where the name is looked up: the Celery task in
    # apps.anomalies.tasks imports detect_event_anomalies into its
    # namespace, so patch there. With CELERY_TASK_ALWAYS_EAGER the
    # task runs inline during the POST.
    with patch(
        'apps.anomalies.tasks.detect_event_anomalies',
        side_effect=RuntimeError('boom'),
    ) as patched:
        response = client.post(
            f'{api_url}/telemetry/events',
            data=json.dumps(payload),
            content_type='application/json',
        )

    assert patched.called, 'detector should have been invoked by the handler'
    assert response.status_code == 201
    # The event WAS committed by ingest, even though detection blew up.
    assert TelemetryEvent.objects.filter(vehicle__vehicle_id='v-1').exists()
    # No anomaly created because detection bailed.
    assert not Anomaly.objects.filter(
        source_event__vehicle__vehicle_id='v-1'
    ).exists()
