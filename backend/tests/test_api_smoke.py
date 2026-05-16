from __future__ import annotations

import pytest


@pytest.mark.django_db
def test_openapi_docs_responds(client, api_url: str) -> None:
    response = client.get(f'{api_url}/docs')
    assert response.status_code == 200


@pytest.mark.django_db
def test_openapi_schema_lists_all_endpoints(client, api_url: str) -> None:
    response = client.get(f'{api_url}/openapi.json')
    assert response.status_code == 200
    schema = response.json()
    paths = set(schema['paths'].keys())
    assert '/api/v1/fleet/state' in paths
    assert '/api/v1/zones/counts' in paths
    assert '/api/v1/telemetry/events' in paths
    assert '/api/v1/vehicles' in paths
    assert '/api/v1/vehicles/{vehicle_id}/fault' in paths
    assert '/api/v1/anomalies' in paths
    assert '/api/v1/health' in paths


@pytest.mark.django_db
def test_health_endpoint_returns_ok(client, api_url: str) -> None:
    """The frontend pings /health to verify backend connectivity.

    See frontend/src/features/health/healthApi.ts.
    """
    response = client.get(f'{api_url}/health')
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}
