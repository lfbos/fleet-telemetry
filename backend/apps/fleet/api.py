from __future__ import annotations

from django.http import HttpRequest
from ninja import Router, Status

from apps.fleet import services
from apps.fleet.models import Vehicle
from apps.fleet.schemas import (
    FleetStateOut,
    VehicleFaultIn,
    VehicleListOut,
    VehicleOut,
    ZoneCountsResponse,
)
from fleet_telemetry.schemas import ErrorOut

fleet_router = Router(tags=['fleet'])
zones_router = Router(tags=['zones'])
vehicles_router = Router(tags=['vehicles'])


@fleet_router.get('/state', response=FleetStateOut)
def get_fleet_state(request: HttpRequest) -> FleetStateOut:
    counts = services.get_fleet_state()
    return FleetStateOut(counts=counts, total=sum(counts.values()))


@zones_router.get('/counts', response=ZoneCountsResponse)
def get_zone_counts(request: HttpRequest) -> ZoneCountsResponse:
    zones = services.get_zone_counts()
    return ZoneCountsResponse.model_validate({'zones': zones})


@vehicles_router.get('', response=VehicleListOut)
def list_vehicles(request: HttpRequest) -> VehicleListOut:
    vehicles = services.list_vehicles()
    return VehicleListOut.model_validate({'vehicles': vehicles})


@vehicles_router.post(
    '/{vehicle_id}/fault',
    response={200: VehicleOut, 404: ErrorOut, 409: ErrorOut},
)
def fault_vehicle(
    request: HttpRequest,
    vehicle_id: str,
    payload: VehicleFaultIn,
) -> Status[VehicleOut | ErrorOut]:
    """Force-transition a vehicle to fault (operator override).

    This is an action endpoint, not a generic status patch: the only
    state change reachable from here is `→ fault`, with the same cascade
    (active mission canceled, maintenance record opened) as a
    telemetry-driven fault.
    """
    try:
        vehicle = services.manual_fault_transition(
            vehicle_id=vehicle_id, reason=payload.reason
        )
    except Vehicle.DoesNotExist:
        return Status(404, ErrorOut(detail=f'vehicle {vehicle_id!r} not found'))
    except services.AlreadyInFaultError:
        return Status(
            409, ErrorOut(detail=f'vehicle {vehicle_id!r} already in fault')
        )
    return Status(200, VehicleOut.model_validate(vehicle))
