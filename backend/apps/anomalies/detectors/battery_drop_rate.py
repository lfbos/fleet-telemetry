"""BATTERY_DROP_RATE: battery draining faster than the per-minute threshold.

Compares against the immediately prior event of the same vehicle.
"""
from __future__ import annotations

from apps.anomalies.constants import (
    BATTERY_DROP_RATE_CRITICAL_PCT_PER_MIN,
    BATTERY_DROP_RATE_PCT_PER_MIN,
    AnomalySeverity,
    AnomalyType,
)
from apps.anomalies.models import Anomaly
from apps.telemetry.models import TelemetryEvent


def detect_battery_drop_rate(
    event: TelemetryEvent, prior: TelemetryEvent
) -> Anomaly | None:
    delta_seconds = (event.timestamp - prior.timestamp).total_seconds()
    if delta_seconds <= 0:
        return None  # out-of-order or duplicate timestamp

    drained_pct = prior.battery_pct - event.battery_pct
    if drained_pct <= 0:
        return None  # battery not dropping — phantom-rise lives in roadmap

    # Drain extrapolated to one minute so the threshold is intuitive
    # regardless of how fast events arrive. `(% over Δt seconds) * 60`
    # answers "if the drain continued at this pace, how much would the
    # battery lose in a minute?" — values around 10–30 are typical
    # under heavy load, anything above ~50 is implausible.
    rate_pct_per_min = (drained_pct / delta_seconds) * 60.0
    if rate_pct_per_min < BATTERY_DROP_RATE_PCT_PER_MIN:
        return None

    severity = (
        AnomalySeverity.CRITICAL
        if rate_pct_per_min >= BATTERY_DROP_RATE_CRITICAL_PCT_PER_MIN
        else AnomalySeverity.WARNING
    )
    return Anomaly(
        vehicle=event.vehicle,
        type=AnomalyType.BATTERY_DROP_RATE,
        severity=severity,
        source_event=event,
        details={
            'prior_battery_pct': prior.battery_pct,
            'current_battery_pct': event.battery_pct,
            'delta_seconds': delta_seconds,
            'rate_pct_per_min': round(rate_pct_per_min, 2),
            'threshold_pct_per_min': BATTERY_DROP_RATE_PCT_PER_MIN,
        },
    )
