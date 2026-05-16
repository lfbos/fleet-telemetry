from __future__ import annotations

from django.http import HttpRequest
from ninja import NinjaAPI

from apps.anomalies.api import router as anomalies_router
from apps.fleet.api import fleet_router, vehicles_router, zones_router
from apps.telemetry.api import router as telemetry_router

api = NinjaAPI(
    version='1.0.0',
    title='Fleet Telemetry API',
    description='Telemetry ingestion, zone counters, fleet state, and anomalies.',
)


@api.get('/health', tags=['health'])
def health(request: HttpRequest) -> dict[str, str]:
    return {'status': 'ok'}


api.add_router('/fleet', fleet_router)
api.add_router('/zones', zones_router)
api.add_router('/vehicles', vehicles_router)
api.add_router('/telemetry', telemetry_router)
api.add_router('/anomalies', anomalies_router)
