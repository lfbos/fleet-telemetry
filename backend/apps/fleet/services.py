from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from apps.fleet.constants import MissionStatus, VehicleStatus
from apps.fleet.models import MaintenanceRecord, Mission, Vehicle, Zone


class AlreadyInFaultError(Exception):
    """Vehicle is already in fault; manual transition rejected as a no-op."""


def get_fleet_state() -> dict[str, int]:
    # One aggregate query: one conditional Count per status. Empty
    # statuses come back as 0 — no Python-side fill needed.
    return Vehicle.objects.aggregate(
        **{
            status.value: Count('id', filter=Q(current_status=status))
            for status in VehicleStatus
        }
    )


def get_zone_counts() -> list[Zone]:
    """Return zones with their authoritative entry_count.

    Some recent increments have been buffered in Redis and not yet
    flushed to Postgres. We add those pending counts to the Postgres
    value before returning so the API surfaces the up-to-date total.
    """
    zones = list(Zone.objects.all().order_by('zone_id'))

    # Local import: the fleet app must not import telemetry at module
    # load time (one-way dependency rule — see docs/ADR.md §1a).
    from apps.telemetry import zone_counter_buffer

    pending = zone_counter_buffer.get_default().pending_counts_by_zone()
    for zone in zones:
        zone.entry_count = zone.entry_count + pending.get(zone.pk, 0)

    return zones


def list_vehicles() -> list[Vehicle]:
    """Return all vehicles ordered by creation (matches v-1..v-50 sequence)."""
    return list(Vehicle.objects.all().order_by('pk'))


def transition_to_fault(*, vehicle: Vehicle, source_event: Any) -> None:
    """Apply fault cascade triggered by an inbound telemetry event.

    `source_event` is duck-typed (TelemetryEvent from apps.telemetry) to avoid
    a cross-app import that would invert the dependency direction.
    """
    with transaction.atomic():
        v = Vehicle.objects.select_for_update().get(pk=vehicle.pk)

        # A late fault event must not roll the vehicle backwards: if we've
        # already processed a newer event, this fault is stale and its side
        # effects (mission cancel, maintenance record) would act on outdated state.
        if v.last_seen_at is not None and source_event.timestamp <= v.last_seen_at:
            return

        if v.current_status == VehicleStatus.FAULT:
            update_vehicle_last_state(vehicle_pk=v.pk, event=source_event)
            return

        reason = (
            ', '.join(source_event.error_codes)
            or 'vehicle entered fault status'
        )
        cancelled = _cancel_active_mission_if_any(vehicle=v, reason=reason)
        _open_maintenance_record(
            vehicle=v,
            cancelled_mission=cancelled,
            error_codes=list(source_event.error_codes),
        )

        v.current_status = VehicleStatus.FAULT
        v.last_seen_at = source_event.timestamp
        v.last_lat = source_event.lat
        v.last_lon = source_event.lon
        v.last_battery_pct = source_event.battery_pct
        v.save(
            update_fields=[
                'current_status',
                'last_seen_at',
                'last_lat',
                'last_lon',
                'last_battery_pct',
            ]
        )


def manual_fault_transition(*, vehicle_id: str, reason: str) -> Vehicle:
    """Operator-driven fault transition.

    Pure status change: `last_seen_at`, `last_lat`, `last_lon` and
    `last_battery_pct` are left untouched so they keep tracking the most
    recent *telemetry observation*. An operator override is not an
    observation and must not move that clock forward.
    """
    with transaction.atomic():
        v = Vehicle.objects.select_for_update().get(vehicle_id=vehicle_id)
        if v.current_status == VehicleStatus.FAULT:
            raise AlreadyInFaultError()

        cancelled = _cancel_active_mission_if_any(
            vehicle=v, reason=f'manual fault: {reason}'
        )
        _open_maintenance_record(
            vehicle=v, cancelled_mission=cancelled, error_codes=[]
        )

        v.current_status = VehicleStatus.FAULT
        v.save(update_fields=['current_status'])
        return v


def _cancel_active_mission_if_any(
    *, vehicle: Vehicle, reason: str
) -> Mission | None:
    """Cancel the vehicle's active mission, if there is one. Otherwise no-op.

    Returns the cancelled mission so callers can wire it into the maintenance
    record, or None if there was nothing to cancel.
    """
    active = (
        Mission.objects.select_for_update()
        .filter(vehicle=vehicle, status=MissionStatus.ACTIVE)
        .first()
    )
    if active is None:
        return None
    active.status = MissionStatus.CANCELLED
    active.ended_at = timezone.now()
    active.cancellation_reason = reason
    active.save(update_fields=['status', 'ended_at', 'cancellation_reason'])
    return active


def _open_maintenance_record(
    *,
    vehicle: Vehicle,
    cancelled_mission: Mission | None,
    error_codes: list[str],
) -> MaintenanceRecord:
    """Always opens a new maintenance record for a faulted vehicle."""
    return MaintenanceRecord.objects.create(
        vehicle=vehicle,
        cancelled_mission=cancelled_mission,
        error_codes=list(error_codes),
    )


def update_vehicle_last_state(*, vehicle_pk: int, event: Any) -> None:
    Vehicle.objects.filter(pk=vehicle_pk).filter(
        Q(last_seen_at__isnull=True) | Q(last_seen_at__lt=event.timestamp)
    ).update(
        current_status=event.status,
        last_seen_at=event.timestamp,
        last_lat=event.lat,
        last_lon=event.lon,
        last_battery_pct=event.battery_pct,
    )
