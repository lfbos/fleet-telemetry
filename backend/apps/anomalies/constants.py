from __future__ import annotations

from django.db import models


class AnomalySeverity(models.TextChoices):
    INFO = 'info', 'Info'
    WARNING = 'warning', 'Warning'
    CRITICAL = 'critical', 'Critical'


class AnomalyType(models.TextChoices):
    # Full catalog and rationale: docs/ADR.md section 1b.

    # Triggered by one event in isolation.
    FAULT_REPORTED = 'fault_reported', 'Fault reported'
    LOW_BATTERY = 'low_battery', 'Low battery'
    OVERSPEED = 'overspeed', 'Overspeed'

    # Need the prior event of the same vehicle.
    BATTERY_DROP_RATE = 'battery_drop_rate', 'Battery drop rate'
    ACCELERATION_SPIKE = 'acceleration_spike', 'Acceleration spike'
    BATTERY_SENSOR_STUCK = 'battery_sensor_stuck', 'Battery sensor stuck'

    # Need a periodic sweep across the fleet (Celery beat).
    STUCK = 'stuck', 'Stuck'
    TELEMETRY_GAP = 'telemetry_gap', 'Telemetry gap'
    CHRONIC_FAULT_RATE = 'chronic_fault_rate', 'Chronic fault rate'

    # Reserved value for a deferred detector (see docs/ADR.md section 3).
    GEOFENCE_VIOLATION = 'geofence_violation', 'Geofence violation'


# Detection thresholds, grouped per anomaly. Tuning each value is a
# product decision; the suffix (PCT, MPS, MPS2, SECONDS, ...) is the
# unit so the constant is self-documenting at the call site.

# LOW_BATTERY: warning fires below the first threshold; critical
# fires below the second.
LOW_BATTERY_THRESHOLD_PCT = 15
LOW_BATTERY_CRITICAL_PCT = 5

# OVERSPEED: speed cap for the warehouse floor (≈ 18 km/h).
OVERSPEED_THRESHOLD_MPS = 5.0

# BATTERY_DROP_RATE: per-minute drain rate between two consecutive
# events. Warning above the first, critical above the second.
BATTERY_DROP_RATE_PCT_PER_MIN = 10
BATTERY_DROP_RATE_CRITICAL_PCT_PER_MIN = 30

# ACCELERATION_SPIKE: |Δspeed| / Δt between two consecutive events.
# Catches both throttle slams and brake slams.
ACCELERATION_SPIKE_MPS2 = 2.0

# BATTERY_SENSOR_STUCK: identical battery_pct across N consecutive
# moving events suggests the sensor is frozen.
BATTERY_SENSOR_STUCK_WINDOW_EVENTS = 30

# STUCK: vehicle reports `status=moving` while speed stays under the
# near-zero threshold across the whole window.
STUCK_WINDOW_EVENTS = 30
STUCK_NEAR_ZERO_SPEED_MPS = 0.1

# TELEMETRY_GAP: silent vehicle. Warning above the first threshold,
# critical above the second.
TELEMETRY_GAP_SECONDS = 30
TELEMETRY_GAP_CRITICAL_SECONDS = 300

# CHRONIC_FAULT_RATE: a vehicle that accumulated this many faults
# within the look-back window.
CHRONIC_FAULT_RATE_WINDOW_DAYS = 30
CHRONIC_FAULT_RATE_THRESHOLD = 3
