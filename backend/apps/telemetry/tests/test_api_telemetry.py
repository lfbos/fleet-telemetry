from __future__ import annotations

import json
import threading
from datetime import timedelta

import pytest
from django.db import connection, connections
from django.utils import timezone

from apps.fleet.constants import MissionStatus, VehicleStatus
from apps.fleet.models import MaintenanceRecord, Mission, Vehicle, Zone
from apps.fleet.tests.factories import (
    MissionFactory,
    VehicleFactory,
    ZoneFactory,
)
from apps.telemetry import zone_counter_buffer
from apps.telemetry.models import TelemetryEvent


def _payload(**overrides) -> dict:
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
def test_post_event_happy_path(client, api_url: str) -> None:
    response = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(_payload()),
        content_type='application/json',
    )
    assert response.status_code == 201, response.content
    body = response.json()
    assert body['vehicle_id'] == 'v-1'
    assert body['zone_entered'] is None
    assert TelemetryEvent.objects.filter(vehicle__vehicle_id='v-1').count() == 1


@pytest.mark.django_db
def test_post_event_with_zone_increments_counter(client, api_url: str) -> None:
    before = Zone.objects.get(zone_id='aisle_a').entry_count
    response = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(_payload(zone_entered='aisle_a')),
        content_type='application/json',
    )
    assert response.status_code == 201
    assert response.json()['zone_entered'] == 'aisle_a'
    zone_counter_buffer.get_default().drain_to_postgres()
    after = Zone.objects.get(zone_id='aisle_a').entry_count
    assert after == before + 1


@pytest.mark.django_db
def test_post_event_fault_transition_creates_maintenance(
    client, api_url: str
) -> None:
    vehicle = Vehicle.objects.get(vehicle_id='v-2')
    vehicle.current_status = VehicleStatus.MOVING
    vehicle.save(update_fields=['current_status'])
    MissionFactory(vehicle=vehicle, status=MissionStatus.ACTIVE)

    response = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(
            _payload(
                vehicle_id='v-2',
                status='fault',
                error_codes=['E101'],
            )
        ),
        content_type='application/json',
    )
    assert response.status_code == 201

    vehicle.refresh_from_db()
    assert vehicle.current_status == VehicleStatus.FAULT
    assert MaintenanceRecord.objects.filter(vehicle=vehicle).count() == 1
    assert not Mission.objects.filter(
        vehicle=vehicle, status=MissionStatus.ACTIVE
    ).exists()


@pytest.mark.django_db
def test_post_event_unknown_vehicle_returns_404(client, api_url: str) -> None:
    response = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(_payload(vehicle_id='does-not-exist')),
        content_type='application/json',
    )
    assert response.status_code == 404
    assert 'not found' in response.json()['detail']


@pytest.mark.django_db
def test_post_event_unknown_zone_returns_422(client, api_url: str) -> None:
    response = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(_payload(zone_entered='not_a_zone')),
        content_type='application/json',
    )
    assert response.status_code == 422


@pytest.mark.django_db
def test_post_event_invalid_battery_returns_validation_error(
    client, api_url: str
) -> None:
    response = client.post(
        f'{api_url}/telemetry/events',
        data=json.dumps(_payload(battery_pct=150)),
        content_type='application/json',
    )
    assert response.status_code == 422


@pytest.mark.django_db(transaction=True)
def test_post_event_concurrent_zone_increments_no_lost_updates(
    api_url: str,
) -> None:
    """50 concurrent ingest events for the same zone must produce entry_count=50."""
    from django.test import Client

    # transaction=True earlier in the suite may have truncated migration seeds.
    ZoneFactory(zone_id='charging_bay_1', name='Charging Bay 1', entry_count=0)
    VehicleFactory.create_batch(10)
    vehicle_ids = list(
        Vehicle.objects.values_list('vehicle_id', flat=True)[:10]
    )

    def hit(vehicle_id: str) -> int:
        local_client = Client()
        try:
            response = local_client.post(
                f'{api_url}/telemetry/events',
                data=json.dumps(
                    _payload(
                        vehicle_id=vehicle_id,
                        zone_entered='charging_bay_1',
                        timestamp=(
                            timezone.now() + timedelta(microseconds=hash(vehicle_id) % 1000)
                        ).isoformat(),
                    )
                ),
                content_type='application/json',
            )
            return response.status_code
        finally:
            connections.close_all()

    threads = []
    results: list[int] = []
    for vid in vehicle_ids * 5:
        # `v=vid` captures the current loop value via default-arg binding
        # (avoids the late-binding closure bug). `list.append` is atomic
        # under CPython's GIL, so the shared `results` list does not need
        # an explicit lock around the append.
        t = threading.Thread(target=lambda v=vid: results.append(hit(v)))
        threads.append(t)
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    connection.close()
    assert all(code == 201 for code in results), results
    zone_counter_buffer.get_default().drain_to_postgres()
    final = Zone.objects.get(zone_id='charging_bay_1').entry_count
    assert final == 50, f'expected 50, got {final}'
