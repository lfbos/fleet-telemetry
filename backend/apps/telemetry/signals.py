from __future__ import annotations

from django.dispatch import Signal

# Sent after a TelemetryEvent has been committed by `ingest_event`.
# Receivers get the event as the `event` keyword argument.
telemetry_event_committed = Signal()
