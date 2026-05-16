from __future__ import annotations

import factory

from apps.fleet.constants import (
    MaintenanceStatus,
    MissionStatus,
    VehicleStatus,
)
from apps.fleet.models import MaintenanceRecord, Mission, Vehicle, Zone


class VehicleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Vehicle
        django_get_or_create = ('vehicle_id',)

    vehicle_id = factory.Sequence(lambda n: f'test-v-{n}')
    current_status = VehicleStatus.IDLE


class ZoneFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Zone
        django_get_or_create = ('zone_id',)

    zone_id = factory.Sequence(lambda n: f'test-zone-{n}')
    name = factory.LazyAttribute(lambda o: o.zone_id.replace('_', ' ').title())
    entry_count = 0


class MissionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Mission

    vehicle = factory.SubFactory(VehicleFactory)
    status = MissionStatus.ACTIVE


class MaintenanceRecordFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MaintenanceRecord

    vehicle = factory.SubFactory(VehicleFactory)
    status = MaintenanceStatus.OPEN
    error_codes = factory.LazyFunction(list)
