from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.anomalies.constants import AnomalySeverity, AnomalyType
from apps.anomalies.tests.factories import AnomalyFactory
from apps.fleet.models import Vehicle


@pytest.mark.django_db
def test_list_anomalies_empty(client, api_url: str) -> None:
    response = client.get(f'{api_url}/anomalies')
    assert response.status_code == 200
    assert response.json() == {'anomalies': []}


@pytest.mark.django_db
def test_list_anomalies_filter_by_vehicle(client, api_url: str) -> None:
    v1 = Vehicle.objects.get(vehicle_id='v-7')
    v2 = Vehicle.objects.get(vehicle_id='v-8')
    AnomalyFactory(vehicle=v1, type=AnomalyType.LOW_BATTERY)
    AnomalyFactory(vehicle=v2, type=AnomalyType.OVERSPEED)

    response = client.get(f'{api_url}/anomalies?vehicle_id=v-7')
    assert response.status_code == 200
    body = response.json()
    assert len(body['anomalies']) == 1
    assert body['anomalies'][0]['vehicle_id'] == 'v-7'
    assert body['anomalies'][0]['type'] == 'low_battery'


@pytest.mark.django_db
def test_list_anomalies_filter_by_time_range(client, api_url: str) -> None:
    v = Vehicle.objects.get(vehicle_id='v-9')
    now = timezone.now()
    AnomalyFactory(vehicle=v, detected_at=now - timedelta(hours=2))
    AnomalyFactory(vehicle=v, detected_at=now - timedelta(minutes=10))
    AnomalyFactory(vehicle=v, detected_at=now + timedelta(hours=1))

    response = client.get(
        f'{api_url}/anomalies',
        {
            'vehicle_id': 'v-9',
            'from': (now - timedelta(hours=1)).isoformat(),
            'to': now.isoformat(),
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body['anomalies']) == 1


@pytest.mark.django_db
def test_list_anomalies_orders_descending(client, api_url: str) -> None:
    v = Vehicle.objects.get(vehicle_id='v-10')
    now = timezone.now()
    AnomalyFactory(vehicle=v, detected_at=now - timedelta(minutes=5))
    AnomalyFactory(vehicle=v, detected_at=now - timedelta(minutes=1))
    AnomalyFactory(vehicle=v, detected_at=now - timedelta(minutes=10))

    response = client.get(f'{api_url}/anomalies?vehicle_id=v-10')
    timestamps = [a['detected_at'] for a in response.json()['anomalies']]
    assert timestamps == sorted(timestamps, reverse=True)


@pytest.mark.django_db
def test_list_anomalies_limit_clamped(client, api_url: str) -> None:
    v = Vehicle.objects.get(vehicle_id='v-11')
    AnomalyFactory.create_batch(5, vehicle=v)

    response = client.get(f'{api_url}/anomalies?vehicle_id=v-11&limit=2')
    body = response.json()
    assert len(body['anomalies']) == 2


@pytest.mark.django_db
def test_list_anomalies_unknown_vehicle_returns_404(client, api_url: str) -> None:
    response = client.get(f'{api_url}/anomalies?vehicle_id=does-not-exist')
    assert response.status_code == 404


@pytest.mark.django_db
def test_list_anomalies_includes_severity_and_details(
    client, api_url: str
) -> None:
    v = Vehicle.objects.get(vehicle_id='v-12')
    AnomalyFactory(
        vehicle=v,
        severity=AnomalySeverity.CRITICAL,
        details={'reason': 'test'},
    )
    response = client.get(f'{api_url}/anomalies?vehicle_id=v-12')
    item = response.json()['anomalies'][0]
    assert item['severity'] == 'critical'
    assert item['details'] == {'reason': 'test'}
