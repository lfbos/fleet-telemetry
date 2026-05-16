from __future__ import annotations

from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.utils import timezone

from apps.fleet.constants import (
    MaintenanceStatus,
    MissionStatus,
    VehicleStatus,
)


class Vehicle(models.Model):
    vehicle_id = models.CharField(max_length=64, unique=True)
    current_status = models.CharField(
        max_length=16,
        choices=VehicleStatus.choices,
        default=VehicleStatus.IDLE,
    )
    last_seen_at = models.DateTimeField(null=True, blank=True)
    last_lat = models.FloatField(null=True, blank=True)
    last_lon = models.FloatField(null=True, blank=True)
    last_battery_pct = models.PositiveSmallIntegerField(null=True, blank=True)

    def __str__(self) -> str:
        return self.vehicle_id


class Zone(models.Model):
    zone_id = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)
    entry_count = models.BigIntegerField(default=0)

    def __str__(self) -> str:
        return self.zone_id


class Mission(models.Model):
    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.PROTECT, related_name='missions'
    )
    status = models.CharField(
        max_length=16,
        choices=MissionStatus.choices,
        default=MissionStatus.ACTIVE,
    )
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True, default='')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['vehicle'],
                condition=models.Q(status=MissionStatus.ACTIVE),
                name='one_active_mission_per_vehicle',
            ),
        ]


class MaintenanceRecord(models.Model):
    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.PROTECT, related_name='maintenance_records'
    )
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    cancelled_mission = models.ForeignKey(
        Mission,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='maintenance_records',
    )
    error_codes = ArrayField(
        models.CharField(max_length=64),
        default=list,
        blank=True,
    )
    status = models.CharField(
        max_length=16,
        choices=MaintenanceStatus.choices,
        default=MaintenanceStatus.OPEN,
    )
