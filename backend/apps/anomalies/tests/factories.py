from __future__ import annotations

import factory

from apps.anomalies.constants import AnomalySeverity, AnomalyType
from apps.anomalies.models import Anomaly
from apps.fleet.tests.factories import VehicleFactory
from apps.telemetry.models import TelemetryEvent
from apps.telemetry.tests.factories import TelemetryEventFactory


class AnomalyFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Anomaly

    vehicle = factory.SubFactory(VehicleFactory)
    type = AnomalyType.LOW_BATTERY
    severity = AnomalySeverity.WARNING
    details = factory.LazyFunction(dict)


def fresh_event(**overrides) -> TelemetryEvent:
    """A TelemetryEvent for a freshly created Vehicle.

    Convenience wrapper so per-detector tests can stay one-liner-y
    when they need a vehicle they don't care about and an event with
    a few field overrides.
    """
    vehicle = VehicleFactory()
    return TelemetryEventFactory(vehicle=vehicle, **overrides)
