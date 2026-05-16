from __future__ import annotations

import pytest

from apps.fleet.constants import ZONES
from apps.fleet.models import Zone


@pytest.mark.django_db
def test_zones_counts_returns_all_twenty_zones(client, api_url: str) -> None:
    response = client.get(f'{api_url}/zones/counts')
    assert response.status_code == 200
    body = response.json()
    returned_ids = [z['zone_id'] for z in body['zones']]
    # Exact equality (not `>=`) so an accidental seed of extra/stray zones
    # surfaces here. Length check also flags duplicates if the unique
    # constraint on Zone.zone_id were ever relaxed.
    assert set(returned_ids) == set(ZONES)
    assert len(returned_ids) == len(ZONES)
    for zone in body['zones']:
        assert zone['entry_count'] == 0


@pytest.mark.django_db
def test_zones_counts_reflects_increment(client, api_url: str) -> None:
    Zone.objects.filter(zone_id='aisle_a').update(entry_count=7)
    response = client.get(f'{api_url}/zones/counts')
    assert response.status_code == 200
    by_id = {z['zone_id']: z for z in response.json()['zones']}
    assert by_id['aisle_a']['entry_count'] == 7


@pytest.mark.django_db
def test_zones_counts_stable_alphabetical_order(client, api_url: str) -> None:
    response = client.get(f'{api_url}/zones/counts')
    ids = [z['zone_id'] for z in response.json()['zones']]
    assert ids == sorted(ids)
