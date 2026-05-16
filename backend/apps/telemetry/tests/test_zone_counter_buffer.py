from __future__ import annotations

import json
from unittest.mock import patch

import pytest
from django.db import OperationalError
from django.utils import timezone

from apps.fleet.tests.factories import ZoneFactory
from apps.telemetry import zone_counter_buffer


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


# ZoneCounterBuffer unit behavior


@pytest.mark.django_db
def test_record_and_drain() -> None:
    buffer = zone_counter_buffer.get_default()
    zone = ZoneFactory(zone_id='zcb-z1', name='ZCB Z1', entry_count=10)

    buffer.record_entry(zone.pk)
    buffer.record_entry(zone.pk)
    buffer.record_entry(zone.pk)
    assert buffer.pending_count(zone.pk) == 3

    flushed = buffer.drain_to_postgres()
    assert flushed == {zone.pk: 3}

    zone.refresh_from_db()
    assert zone.entry_count == 13
    assert buffer.pending_count(zone.pk) == 0


@pytest.mark.django_db
def test_drain_handles_multiple_zones() -> None:
    buffer = zone_counter_buffer.get_default()
    z1 = ZoneFactory(zone_id='zcb-z-a', name='ZCB Z A', entry_count=0)
    z2 = ZoneFactory(zone_id='zcb-z-b', name='ZCB Z B', entry_count=5)

    for _ in range(7):
        buffer.record_entry(z1.pk)
    for _ in range(2):
        buffer.record_entry(z2.pk)

    flushed = buffer.drain_to_postgres()
    assert flushed == {z1.pk: 7, z2.pk: 2}

    z1.refresh_from_db()
    z2.refresh_from_db()
    assert z1.entry_count == 7
    assert z2.entry_count == 7


@pytest.mark.django_db
def test_drain_preserves_pending_count_when_postgres_update_fails() -> None:
    from apps.fleet.models import Zone

    buffer = zone_counter_buffer.get_default()
    zone = ZoneFactory(
        zone_id='zcb-db-fail', name='ZCB DB Fail', entry_count=2
    )
    buffer.record_entry(zone.pk)
    buffer.record_entry(zone.pk)
    buffer.record_entry(zone.pk)

    with patch.object(Zone.objects, 'filter') as filter_mock:
        filter_mock.return_value.update.side_effect = OperationalError(
            'simulated transient db failure'
        )
        with pytest.raises(
            OperationalError, match='simulated transient db failure'
        ):
            buffer.drain_to_postgres()

    zone.refresh_from_db()
    assert zone.entry_count == 2
    assert buffer.pending_count(zone.pk) == 3


@pytest.mark.django_db
def test_drain_drops_pending_for_unknown_zone() -> None:
    """Buffered entries pointing at a non-existent zone are discarded
    on drain (logged but not persisted)."""
    from apps.fleet.models import Zone

    buffer = zone_counter_buffer.get_default()
    max_pk = (
        Zone.objects.order_by('-pk').values_list('pk', flat=True).first() or 0
    )
    missing_zone_pk = max_pk + 1000
    buffer.record_entry(missing_zone_pk)
    buffer.record_entry(missing_zone_pk)

    flushed = buffer.drain_to_postgres()

    assert flushed == {}
    assert buffer.pending_count(missing_zone_pk) == 0


# End-to-end ingest path


@pytest.mark.django_db
def test_ingest_buffers_in_redis_not_postgres(client, api_url: str) -> None:
    """Ingest writes to Redis. Postgres entry_count is unchanged until
    the flush command runs."""
    buffer = zone_counter_buffer.get_default()
    zone = ZoneFactory(zone_id='zcb-ing', name='ZCB Ingest', entry_count=0)

    for _ in range(2):
        response = client.post(
            f'{api_url}/telemetry/events',
            data=json.dumps(_event_payload(zone_entered='zcb-ing')),
            content_type='application/json',
        )
        assert response.status_code == 201

    zone.refresh_from_db()
    assert zone.entry_count == 0, (
        'Postgres should not have moved yet; the writes are buffered in Redis'
    )
    assert buffer.pending_count(zone.pk) == 2

    list_resp = client.get(f'{api_url}/zones/counts')
    by_id = {z['zone_id']: z for z in list_resp.json()['zones']}
    assert by_id['zcb-ing']['entry_count'] == 2

    buffer.drain_to_postgres()
    zone.refresh_from_db()
    assert zone.entry_count == 2
    assert buffer.pending_count(zone.pk) == 0
