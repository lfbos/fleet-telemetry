# AI Interaction Log

## Tooling

Claude Code (Opus 4.7) in `opusplan` mode (Opus to plan, Sonnet to
execute), plus `claude-mem` for cross-session memory and custom
Explore / Plan sub-agents. Tool access to the repo; every change
reviewed before keeping.

## Architecture shipped

- **Three Django apps, one-way deps.** `fleet` ← `telemetry` ←
  `anomalies`. Cross-app FKs use string references so each migration
  graph stays independent.
- **One file per anomaly.** `apps/anomalies/detectors/<type>.py`,
  each exporting a single `detect_<type>` function. `services.py`
  is the dispatcher. Tests mirror the layout
  (`tests/test_<type>.py`).
- **Async detection + periodic work via Celery.** A
  `telemetry_event_committed` signal (`send_robust` so a receiver
  bug cannot crash ingest) dispatches per-event tasks. Celery beat
  drives the zone-counter flush (5 s) and scheduled detection
  (30 s).
- **Redis-backed zone counter buffer.** Concurrent same-zone entries
  would contend on one Postgres row. `ZoneCounterBuffer` buffers
  via `INCR`; beat task drains atomically (`WATCH`/`MULTI`).
  Autouse pytest fixture injects `fakeredis`.
- **Anomaly catalog: 21 → 9.** Brainstormed 21; shipped 11; trimmed
  to 9 after dropping `IMPLAUSIBLE_JUMP` (Haversine overkill for
  this MVP) and `STATUS_INCONSISTENCY` (subsumed by `STUCK` over a
  window).

## Programming patterns corrected

### Over-defensive code

- Lazy import inside `try/except` in `apps/telemetry/api.py` "just
  in case of circular imports" — no cycle existed. Reverted to
  top-level.
- A helper converted whatever Redis returned into an integer,
  handling three possible input types (raw bytes, text, or a number).
  But the Redis client is configured to always hand back text — two
  of the three branches could never run. Removed.
- `field_validator` on the API schema sniffing Django model
  instances via `hasattr(item, '_meta')`. Replaced with explicit
  conversion at the API boundary.
- Broad `try/except Exception:` inside every Celery task body.
  Removed; failures now reach Celery's `task_failure` signal
  instead of being silently swallowed.

### Module split + Django boot order

First split of `apps/anomalies/services.py` (596 lines) grouped
detectors by category; requested shape was one file per anomaly.
Second attempt put per-anomaly modules at the app root with
re-exports in `apps/anomalies/__init__.py`, which raised
`AppRegistryNotReady` because the modules import `Anomaly` from
`apps.anomalies.models` — a model cannot register before its app
finishes loading. Final shape uses a `detectors/` sub-package
whose `__init__.py` loads lazily.

### Using infrastructure already present

Scheduling for the zone-counter drain and scheduled detectors
first landed as `make flush-zones` / `make detect-anomalies`
`manage.py` commands typed by hand, with a comment deferring
"real cron wiring" to deployment. The Celery worker, Redis broker,
and per-event detection task were already in place. Migrated to
Celery beat; dropped the `manage.py` commands and their Makefile
targets.

### Hidden contracts

- **N+1 in `TelemetryEventOut.from_event`.** Accessed
  `event.vehicle.vehicle_id` and `event.zone_entered.zone_id`
  directly. Refactored to take explicit string kwargs so the
  contract is visible at the call site.
- **Compound name hiding a side effect.**
  `_cancel_active_mission_and_open_maintenance` always created the
  maintenance record, even when no active mission existed. Split
  into `_cancel_active_mission_if_any` + `_open_maintenance_record`.
- **`_request: HttpRequest` rename broke at runtime.** Django Ninja
  generates a Pydantic model from the function signature; Pydantic
  rejects leading-underscore field names. Reverted.

## Polish pass on the per-detector layout

Five mechanical follow-ups after the per-anomaly split: unified the
detector verb to `detect_*`; moved `fresh_event` to a shared helper
in `apps/anomalies/tests/factories.py`; tightened `event: Any` →
`event: TelemetryEvent`; extracted the duplicated dedup pattern
into `detectors/_dedup.py`; renamed `test_services.py` →
`test_dispatcher.py`.
