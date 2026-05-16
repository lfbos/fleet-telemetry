from __future__ import annotations

from datetime import datetime

from django.http import HttpRequest
from django.shortcuts import get_object_or_404
from ninja import Query, Router

from apps.anomalies import services
from apps.anomalies.schemas import AnomalyListOut, AnomalyOut
from apps.fleet.models import Vehicle

router = Router(tags=['anomalies'])


@router.get('', response=AnomalyListOut)
def list_anomalies(
    request: HttpRequest,
    vehicle_id: str | None = Query(default=None),
    since: datetime | None = Query(default=None, alias='from'),
    until: datetime | None = Query(default=None, alias='to'),
    limit: int = Query(default=50, ge=1, le=500),
) -> AnomalyListOut:
    if vehicle_id is not None:
        get_object_or_404(Vehicle, vehicle_id=vehicle_id)
    anomalies = services.list_anomalies(
        vehicle_id=vehicle_id, since=since, until=until, limit=limit
    )
    return AnomalyListOut(
        anomalies=[AnomalyOut.from_anomaly(a) for a in anomalies]
    )
