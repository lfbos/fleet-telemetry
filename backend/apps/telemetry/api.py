from __future__ import annotations

from django.http import HttpRequest
from ninja import Router, Status

from apps.fleet.models import Vehicle, Zone
from apps.telemetry import services
from apps.telemetry.schemas import TelemetryEventIn, TelemetryEventOut
from apps.telemetry.signals import telemetry_event_committed
from fleet_telemetry.schemas import ErrorOut

router = Router(tags=['telemetry'])


@router.post(
    '/events',
    response={201: TelemetryEventOut, 404: ErrorOut, 422: ErrorOut},
)
def post_telemetry_event(
    request: HttpRequest, payload: TelemetryEventIn
) -> Status[TelemetryEventOut | ErrorOut]:
    try:
        event, created = services.ingest_event(payload)
    except Vehicle.DoesNotExist:
        return Status(
            404, ErrorOut(detail=f'vehicle {payload.vehicle_id!r} not found')
        )
    except Zone.DoesNotExist:
        return Status(
            422, ErrorOut(detail=f'zone {payload.zone_entered!r} not found')
        )

    if created:
        # send_robust (not send): if a receiver raises, the exception
        # is captured in the result list instead of bubbling up here.
        # Detection failures must not break ingest.
        telemetry_event_committed.send_robust(
            sender=type(event), event=event
        )

    return Status(
        201,
        TelemetryEventOut.from_event(
            event,
            vehicle_id=payload.vehicle_id,
            zone_entered=payload.zone_entered,
        ),
    )
