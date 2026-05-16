from __future__ import annotations

from django.db import models


class VehicleStatus(models.TextChoices):
    IDLE = 'idle', 'Idle'
    MOVING = 'moving', 'Moving'
    CHARGING = 'charging', 'Charging'
    FAULT = 'fault', 'Fault'


class MissionStatus(models.TextChoices):
    ACTIVE = 'active', 'Active'
    COMPLETED = 'completed', 'Completed'
    CANCELLED = 'cancelled', 'Cancelled'


class MaintenanceStatus(models.TextChoices):
    OPEN = 'open', 'Open'
    IN_PROGRESS = 'in_progress', 'In progress'
    CLOSED = 'closed', 'Closed'


ZONES: tuple[str, ...] = (
    'inbound_dock_a',
    'inbound_dock_b',
    'receiving_staging',
    'aisle_a',
    'aisle_b',
    'aisle_c',
    'high_bay_1',
    'high_bay_2',
    'bulk_storage',
    'pick_zone_1',
    'pick_zone_2',
    'pack_station',
    'sort_belt',
    'outbound_dock_a',
    'outbound_dock_b',
    'shipping_staging',
    'charging_bay_1',
    'charging_bay_2',
    'charging_bay_3',
    'maintenance_bay',
)

VEHICLE_COUNT = 50
