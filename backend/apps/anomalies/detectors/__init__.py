"""Anomaly detectors — one module per anomaly type.

Every module exports `detect_<type>`. Per-event detectors take an
event (and optionally a prior event) and return `Anomaly | None`.
Scheduled detectors take no args and return `list[Anomaly]`. The
re-exports below let callers say `from apps.anomalies.detectors
import detect_stuck` (or any of the others) without caring which
file it lives in.
"""
from apps.anomalies.detectors.acceleration_spike import (
    detect_acceleration_spike,
)
from apps.anomalies.detectors.battery_drop_rate import detect_battery_drop_rate
from apps.anomalies.detectors.battery_sensor_stuck import (
    detect_battery_sensor_stuck,
)
from apps.anomalies.detectors.chronic_fault_rate import (
    detect_chronic_fault_rate,
)
from apps.anomalies.detectors.fault_reported import detect_fault_reported
from apps.anomalies.detectors.low_battery import detect_low_battery
from apps.anomalies.detectors.overspeed import detect_overspeed
from apps.anomalies.detectors.stuck import detect_stuck
from apps.anomalies.detectors.telemetry_gap import detect_telemetry_gap

__all__ = [
    'detect_acceleration_spike',
    'detect_battery_drop_rate',
    'detect_battery_sensor_stuck',
    'detect_chronic_fault_rate',
    'detect_fault_reported',
    'detect_low_battery',
    'detect_overspeed',
    'detect_stuck',
    'detect_telemetry_gap',
]
