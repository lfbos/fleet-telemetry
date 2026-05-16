from __future__ import annotations

import json

import pytest
from django.utils import timezone

from apps.anomalies.models import Anomaly
from apps.fleet.models import Zone
from apps.fleet.tests.factories import ZoneFactory
from apps.telemetry import zone_counter_buffer
from apps.telemetry.models import TelemetryEvent


def _event_payload(**overrides) -> dict:
    base = {
        'vehicle_id': 'v-1',
        'timestamp': timezone.now().isoformat(),
        'lat': 37.41,
        'lon': -122.08,
        'battery_pct': 78,
        'speed_mps': 1.2,
        'status': 'moving',
        'error_codes': [],
        'zone_entered': None,
    }
    base.update(overrides)
    return base


@pytest.mark.django_db
def test_duplicate_idempotency_key_returns_same_event(
    client, api_url: str
) -> None:
    """A repeated POST with the same key returns the same event id and
    does not create a second row."""
    payload = _event_payload(idempotency_key='retry-1')

    response_a = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload),
        content_type='application/json',
    )
    response_b = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload),
        content_type='application/json',
    )

    assert response_a.status_code == 201
    assert response_b.status_code == 201
    assert response_a.json()['id'] == response_b.json()['id']
    assert TelemetryEvent.objects.filter(
        idempotency_key='retry-1'
    ).count() == 1


@pytest.mark.django_db
def test_duplicate_does_not_double_increment_zone_counter(
    client, api_url: str
) -> None:
    ZoneFactory(zone_id='aisle_z', name='Aisle Z')
    before = Zone.objects.get(zone_id='aisle_z').entry_count

    payload = _event_payload(
        zone_entered='aisle_z', idempotency_key='zone-retry-1'
    )
    client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload),
        content_type='application/json',
    )
    client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload),
        content_type='application/json',
    )

    zone_counter_buffer.get_default().drain_to_postgres()
    after = Zone.objects.get(zone_id='aisle_z').entry_count
    assert after == before + 1


@pytest.mark.django_db
def test_duplicate_does_not_retrigger_detection(
    client, api_url: str
) -> None:
    """Re-sending an event under the same idempotency key must not
    cause anomaly detection to run a second time."""
    payload = _event_payload(battery_pct=3, idempotency_key='dup-detect')

    client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload),
        content_type='application/json',
    )
    after_first = Anomaly.objects.filter(
        vehicle__vehicle_id='v-1'
    ).count()
    client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload),
        content_type='application/json',
    )
    after_second = Anomaly.objects.filter(
        vehicle__vehicle_id='v-1'
    ).count()

    assert after_second == after_first


@pytest.mark.django_db
def test_distinct_keys_are_independent(client, api_url: str) -> None:
    payload_a = _event_payload(idempotency_key='key-a')
    payload_b = _event_payload(idempotency_key='key-b')

    response_a = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload_a),
        content_type='application/json',
    )
    response_b = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload_b),
        content_type='application/json',
    )

    assert response_a.json()['id'] != response_b.json()['id']


@pytest.mark.django_db
def test_no_idempotency_key_works_normally(client, api_url: str) -> None:
    payload_1 = _event_payload()
    payload_2 = _event_payload()  # same vehicle, no key

    response_1 = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload_1),
        content_type='application/json',
    )
    response_2 = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(payload_2),
        content_type='application/json',
    )

    # Two distinct events without keys.
    assert response_1.json()['id'] != response_2.json()['id']
