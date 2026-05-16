from __future__ import annotations

from django.contrib.postgres.fields import ArrayField
from django.db import models

from apps.fleet.constants import VehicleStatus


class TelemetryEvent(models.Model):
    vehicle = models.ForeignKey(
        'fleet.Vehicle',
        on_delete=models.PROTECT,
        related_name='events',
    )
    timestamp = models.DateTimeField()
    received_at = models.DateTimeField(auto_now_add=True)
    lat = models.FloatField()
    lon = models.FloatField()
    battery_pct = models.PositiveSmallIntegerField()
    speed_mps = models.FloatField()
    status = models.CharField(max_length=16, choices=VehicleStatus)
    error_codes = ArrayField(
        models.CharField(max_length=64),
        default=list,
        blank=True,
    )
    zone_entered = models.ForeignKey(
        'fleet.Zone',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='entry_events',
    )
    # Optional client-supplied key for safe retry. If a client posts an
    # event with a key that has already been ingested, the API returns
    # the existing row instead of creating a duplicate. See
    # `apps/telemetry/services.py:ingest_event`.
    idempotency_key = models.CharField(
        max_length=128,
        null=True,
        blank=True,
        unique=True,
    )

    class Meta:
        # Production-scale concerns (partitioning, retention, extra indexes)
        indexes = [
            models.Index(
                fields=['vehicle', '-timestamp'],
                name='event_vehicle_ts_idx',
            ),
        ]
