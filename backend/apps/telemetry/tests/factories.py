from __future__ import annotations

import factory
from django.utils import timezone

from apps.fleet.constants import VehicleStatus
from apps.fleet.tests.factories import VehicleFactory
from apps.telemetry.models import TelemetryEvent


class TelemetryEventFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = TelemetryEvent

    vehicle = factory.SubFactory(VehicleFactory)
    timestamp = factory.LazyFunction(timezone.now)
    lat = 37.41
    lon = -122.08
    battery_pct = 80
    speed_mps = 1.0
    status = VehicleStatus.MOVING
    error_codes = factory.LazyFunction(list)
    zone_entered = None
