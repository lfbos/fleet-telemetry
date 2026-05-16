from __future__ import annotations

from django.db import models
from django.utils import timezone

from apps.anomalies.constants import AnomalySeverity, AnomalyType


class Anomaly(models.Model):
    vehicle = models.ForeignKey(
        'fleet.Vehicle',
        on_delete=models.PROTECT,
        related_name='anomalies',
    )
    detected_at = models.DateTimeField(default=timezone.now)
    type = models.CharField(max_length=32, choices=AnomalyType)
    severity = models.CharField(max_length=16, choices=AnomalySeverity)
    source_event = models.ForeignKey(
        'telemetry.TelemetryEvent',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='anomalies',
    )
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        indexes = [
            # Per-vehicle history: GET /anomalies?vehicle_id=X
            # ordered by recency, plus the dedup queries in scheduled
            # detectors that filter by vehicle and sort by recency.
            models.Index(
                fields=['vehicle', '-detected_at'],
                name='anomaly_vehicle_detected_idx',
            ),
            # Fleet-wide time range: GET /anomalies?from=X&to=Y with no
            # vehicle filter. Without this index, that query degrades
            # to a full table scan as the table grows.
            models.Index(
                fields=['-detected_at'],
                name='anomaly_detected_idx',
            ),
        ]
