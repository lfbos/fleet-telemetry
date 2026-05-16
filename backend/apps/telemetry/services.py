from __future__ import annotations

from django.db import IntegrityError, transaction

from apps.fleet.constants import VehicleStatus
from apps.fleet.models import Vehicle, Zone
from apps.fleet.services import transition_to_fault, update_vehicle_last_state
from apps.telemetry import zone_counter_buffer
from apps.telemetry.models import TelemetryEvent
from apps.telemetry.schemas import TelemetryEventIn


def ingest_event(
    event_in: TelemetryEventIn,
) -> tuple[TelemetryEvent, bool]:
    """Ingest a telemetry event.

    Returns ``(event, created)`` like Django's ``get_or_create``:
    ``created=False`` means the event was a duplicate of one already
    committed under the same ``idempotency_key`` (no new row inserted,
    no zone counter increment, no fault cascade, no detection signal).
    Callers use the flag to decide whether to fire downstream
    notifications.
    """
    if event_in.idempotency_key:
        existing = TelemetryEvent.objects.filter(
            idempotency_key=event_in.idempotency_key
        ).first()
        if existing is not None:
            return existing, False

    try:
        return _create_event(event_in), True
    except IntegrityError:
        # Race: another request just claimed the same idempotency_key
        # between our lookup and our INSERT. Re-lookup and return it.
        if event_in.idempotency_key:
            return (
                TelemetryEvent.objects.get(
                    idempotency_key=event_in.idempotency_key
                ),
                False,
            )
        raise


def _create_event(event_in: TelemetryEventIn) -> TelemetryEvent:
    with transaction.atomic():
        vehicle = Vehicle.objects.get(vehicle_id=event_in.vehicle_id)
        previous_status = vehicle.current_status

        zone: Zone | None = None
        if event_in.zone_entered:
            zone = Zone.objects.get(zone_id=event_in.zone_entered)

        event = TelemetryEvent.objects.create(
            vehicle=vehicle,
            timestamp=event_in.timestamp,
            lat=event_in.lat,
            lon=event_in.lon,
            battery_pct=event_in.battery_pct,
            speed_mps=event_in.speed_mps,
            status=event_in.status,
            error_codes=list(event_in.error_codes),
            zone_entered=zone,
            idempotency_key=event_in.idempotency_key,
        )

        # A vehicle's first fault report opens a new incident; later
        # fault reports while already in fault are routine updates.
        is_fault_transition = (
            event_in.status == VehicleStatus.FAULT
            and previous_status != VehicleStatus.FAULT
        )
        if is_fault_transition:
            transition_to_fault(vehicle=vehicle, source_event=event)
        else:
            update_vehicle_last_state(vehicle_pk=vehicle.pk, event=event)

        if zone is not None:
            # Hot path: buffer the increment in Redis. A Celery beat
            # task drains the pending counters to Postgres every few
            # seconds, absorbing hot-row contention from concurrent
            # same-zone entries.
            zone_counter_buffer.get_default().record_entry(zone.pk)

        return event
