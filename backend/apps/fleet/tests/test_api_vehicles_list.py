from __future__ import annotations

import pytest

from apps.fleet.constants import VehicleStatus
from apps.fleet.models import Vehicle


@pytest.mark.django_db
def test_list_vehicles_returns_all_seeded(client, api_url: str) -> None:
    response = client.get(f'{api_url}/vehicles')
    assert response.status_code == 200
    body = response.json()
    assert 'vehicles' in body
    expected = Vehicle.objects.count()
    assert len(body['vehicles']) == expected


@pytest.mark.django_db
def test_list_vehicles_shape_per_item(client, api_url: str) -> None:
    response = client.get(f'{api_url}/vehicles')
    item = response.json()['vehicles'][0]
    assert set(item.keys()) == {
        'vehicle_id',
        'current_status',
        'last_seen_at',
        'last_lat',
        'last_lon',
        'last_battery_pct',
    }


@pytest.mark.django_db
def test_list_vehicles_reflects_state_changes(client, api_url: str) -> None:
    v = Vehicle.objects.get(vehicle_id='v-1')
    v.current_status = VehicleStatus.FAULT
    v.last_battery_pct = 42
    v.save()

    response = client.get(f'{api_url}/vehicles')
    by_id = {item['vehicle_id']: item for item in response.json()['vehicles']}
    assert by_id['v-1']['current_status'] == 'fault'
    assert by_id['v-1']['last_battery_pct'] == 42


@pytest.mark.django_db
def test_list_vehicles_stable_order(client, api_url: str) -> None:
    """Order must be by creation pk so v-1..v-50 appear in sequence."""
    response = client.get(f'{api_url}/vehicles')
    ids = [v['vehicle_id'] for v in response.json()['vehicles']]
    # Seeded vehicles were inserted v-1..v-50 in order; their pk order matches.
    assert ids[:5] == ['v-1', 'v-2', 'v-3', 'v-4', 'v-5']
