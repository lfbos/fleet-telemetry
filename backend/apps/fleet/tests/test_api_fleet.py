from __future__ import annotations

import pytest

from apps.fleet.constants import VehicleStatus
from apps.fleet.models import Vehicle
from apps.fleet.tests.factories import VehicleFactory


@pytest.mark.django_db
def test_fleet_state_empty(client, api_url: str) -> None:
    Vehicle.objects.all().delete()
    response = client.get(f'{api_url}/fleet/state')
    assert response.status_code == 200
    body = response.json()
    assert body == {
        'counts': {'idle': 0, 'moving': 0, 'charging': 0, 'fault': 0},
        'total': 0,
    }


@pytest.mark.django_db
def test_fleet_state_mixed_statuses(client, api_url: str) -> None:
    Vehicle.objects.all().delete()
    VehicleFactory.create_batch(3, current_status=VehicleStatus.IDLE)
    VehicleFactory.create_batch(2, current_status=VehicleStatus.MOVING)
    VehicleFactory.create_batch(1, current_status=VehicleStatus.FAULT)

    response = client.get(f'{api_url}/fleet/state')
    assert response.status_code == 200
    body = response.json()
    assert body['counts'] == {'idle': 3, 'moving': 2, 'charging': 0, 'fault': 1}
    assert body['total'] == 6


@pytest.mark.django_db
def test_fleet_state_seeded_fifty_vehicles(client, api_url: str) -> None:
    # 50 seeded vehicles from migration fleet.0002 are all idle by default.
    response = client.get(f'{api_url}/fleet/state')
    assert response.status_code == 200
    body = response.json()
    assert body['total'] == Vehicle.objects.count()
    assert sum(body['counts'].values()) == body['total']
