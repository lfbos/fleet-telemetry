from __future__ import annotations

import json
import threading
from datetime import UTC, datetime

import pytest
from django.db import connection, connections

from apps.fleet.constants import MissionStatus, VehicleStatus
from apps.fleet.models import MaintenanceRecord, Mission, Vehicle
from apps.fleet.tests.factories import MissionFactory, VehicleFactory


@pytest.mark.django_db
def test_post_fault_creates_maintenance_and_cancels_mission(
    client, api_url: str
) -> None:
    vehicle = Vehicle.objects.get(vehicle_id='v-3')
    vehicle.current_status = VehicleStatus.MOVING
    vehicle.save(update_fields=['current_status'])
    mission = MissionFactory(vehicle=vehicle, status=MissionStatus.ACTIVE)

    response = client.post(
        f'{api_url}/vehicles/v-3/fault',
        data=json.dumps({'reason': 'operator triggered'}),
        content_type='application/json',
    )
    assert response.status_code == 200, response.content

    body = response.json()
    assert body['vehicle_id'] == 'v-3'
    assert body['current_status'] == 'fault'

    vehicle.refresh_from_db()
    mission.refresh_from_db()
    assert vehicle.current_status == VehicleStatus.FAULT
    assert mission.status == MissionStatus.CANCELLED
    assert 'operator triggered' in mission.cancellation_reason
    assert MaintenanceRecord.objects.filter(vehicle=vehicle).count() == 1


@pytest.mark.django_db
def test_post_fault_preserves_last_telemetry_fields(
    client, api_url: str
) -> None:
    """Manual fault is a pure status change; telemetry-tracking fields stay."""
    vehicle = Vehicle.objects.get(vehicle_id='v-13')
    prior_seen = datetime(2026, 5, 14, 10, 0, 0, tzinfo=UTC)
    vehicle.current_status = VehicleStatus.MOVING
    vehicle.last_seen_at = prior_seen
    vehicle.last_lat = 37.5
    vehicle.last_lon = -122.1
    vehicle.last_battery_pct = 63
    vehicle.save()

    response = client.post(
        f'{api_url}/vehicles/v-13/fault',
        data=json.dumps({'reason': 'override'}),
        content_type='application/json',
    )
    assert response.status_code == 200

    vehicle.refresh_from_db()
    assert vehicle.current_status == VehicleStatus.FAULT
    # Untouched — they belong to the last telemetry observation, not to
    # operator overrides.
    assert vehicle.last_seen_at == prior_seen
    assert vehicle.last_lat == 37.5
    assert vehicle.last_lon == -122.1
    assert vehicle.last_battery_pct == 63


@pytest.mark.django_db
def test_post_fault_with_no_active_mission_still_opens_maintenance(
    client, api_url: str
) -> None:
    """Faulting a vehicle that has no active mission still opens a
    MaintenanceRecord (with cancelled_mission=None and empty error_codes).

    The cascade has two side effects — cancel the active mission, AND open
    a maintenance record — but only the first is conditional on a mission
    existing. The maintenance record is the durable artifact of the fault
    incident itself, so it must always be created. This test locks that
    invariant: if someone refactors _open_maintenance_record to become
    conditional on cancelled_mission being non-None, this test fails.
    """
    vehicle = Vehicle.objects.get(vehicle_id='v-14')
    vehicle.current_status = VehicleStatus.IDLE
    vehicle.save(update_fields=['current_status'])
    MaintenanceRecord.objects.filter(vehicle=vehicle).delete()
    # Sanity: no active mission for this vehicle going in.
    assert not Mission.objects.filter(
        vehicle=vehicle, status=MissionStatus.ACTIVE
    ).exists()

    response = client.post(
        f'{api_url}/vehicles/v-14/fault',
        data=json.dumps({'reason': 'idle-vehicle override'}),
        content_type='application/json',
    )
    assert response.status_code == 200, response.content

    vehicle.refresh_from_db()
    assert vehicle.current_status == VehicleStatus.FAULT

    records = MaintenanceRecord.objects.filter(vehicle=vehicle)
    assert records.count() == 1
    record = records.get()
    assert record.cancelled_mission is None
    assert record.error_codes == []


@pytest.mark.django_db
def test_post_fault_idempotent_returns_409(client, api_url: str) -> None:
    vehicle = Vehicle.objects.get(vehicle_id='v-4')
    vehicle.current_status = VehicleStatus.FAULT
    vehicle.save(update_fields=['current_status'])

    response = client.post(
        f'{api_url}/vehicles/v-4/fault',
        data=json.dumps({'reason': 'again'}),
        content_type='application/json',
    )
    assert response.status_code == 409
    assert 'already in fault' in response.json()['detail']
    assert MaintenanceRecord.objects.filter(vehicle=vehicle).count() == 0


@pytest.mark.django_db
def test_post_fault_empty_reason_returns_422(client, api_url: str) -> None:
    response = client.post(
        f'{api_url}/vehicles/v-5/fault',
        data=json.dumps({'reason': ''}),
        content_type='application/json',
    )
    assert response.status_code == 422


@pytest.mark.django_db
def test_post_fault_missing_reason_returns_422(client, api_url: str) -> None:
    response = client.post(
        f'{api_url}/vehicles/v-5/fault',
        data=json.dumps({}),
        content_type='application/json',
    )
    assert response.status_code == 422


@pytest.mark.django_db
def test_post_fault_unknown_vehicle_returns_404(client, api_url: str) -> None:
    response = client.post(
        f'{api_url}/vehicles/does-not-exist/fault',
        data=json.dumps({'reason': 'x'}),
        content_type='application/json',
    )
    assert response.status_code == 404


@pytest.mark.django_db(transaction=True)
def test_post_fault_concurrent_only_one_maintenance_created(
    api_url: str,
) -> None:
    """Two concurrent fault POSTs on same vehicle: 1 succeeds, others 409."""
    from django.test import Client

    vehicle = VehicleFactory(
        vehicle_id='race-v', current_status=VehicleStatus.MOVING
    )
    MaintenanceRecord.objects.filter(vehicle=vehicle).delete()

    statuses: list[int] = []

    def hit() -> None:
        local = Client()
        try:
            r = local.post(
                f'{api_url}/vehicles/race-v/fault',
                data=json.dumps({'reason': 'race'}),
                content_type='application/json',
            )
            statuses.append(r.status_code)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=hit) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    connection.close()

    assert statuses.count(200) == 1, statuses
    assert statuses.count(409) == 4, statuses
    assert MaintenanceRecord.objects.filter(vehicle=vehicle).count() == 1
    assert Mission.objects.filter(
        vehicle=vehicle, status=MissionStatus.CANCELLED
    ).count() <= 1
