# Architecture Decision Record

## 1. The two most important decisions

### 1a. Three Django apps with a one-way dependency graph

The domain has three concerns:

- **fleet**: durable state (Vehicle, Mission, MaintenanceRecord, Zone).
- **telemetry**: ingest path (TelemetryEvent and `ingest_event`).
- **anomalies**: detection catalog (Anomaly and the detectors).

Each lives in its own Django app, with its own migrations, factories,
and tests. Dependencies only go one way: `fleet` depends on nothing,
`telemetry` depends on `fleet`, `anomalies` depends on both. Cross-app
foreign keys use string references (`'fleet.Vehicle'`) so each app's
migration graph stays independent.

### 1b. The 9 anomalies we ship

The spec leaves anomaly definition to us. We picked 9 signals that map
to real failure modes an operator would care about. Each lives in its
own module at `apps/anomalies/detectors/<type>.py` and exports a
single `detect_<type>` function (per-event detectors return
`Anomaly | None`, scheduled detectors return `list[Anomaly]`).
`services.py` is the dispatcher that runs every per-event detector
over a freshly committed telemetry event. The unit tests mirror the
layout (`tests/test_<type>.py`).

1. **`FAULT_REPORTED`**: the vehicle itself raises a fault status. The
   check-engine light came on.
2. **`LOW_BATTERY`**: the vehicle is running low and needs to charge.
   Same logic as a phone hitting 15%, with a more urgent alert at 5%.
3. **`OVERSPEED`**: the vehicle is going faster than the warehouse
   speed limit. Like a car driving too fast through a parking lot full
   of people.
4. **`BATTERY_DROP_RATE`**: the battery is draining way faster than
   it should. Like an electric car going from 80% to 40% in a single
   minute. Either the sensor is lying or there is a real leak.
5. **`ACCELERATION_SPIKE`**: sudden change in speed (either direction).
   Slamming the throttle, or slamming the brakes. Both are collision
   risks; the operator needs to know.
6. **`BATTERY_SENSOR_STUCK`**: the battery reading stays the same no
   matter how much the vehicle moves. Like a battery indicator stuck
   at 70%. The sensor is wrong, so the vehicle could lose power and
   stop suddenly with no warning.
7. **`STUCK`**: the vehicle reports `moving` for a sustained window of
   events but its speed stays near zero. Motor on, going nowhere.
   Wheel slip, obstruction, or software hang.
8. **`TELEMETRY_GAP`**: the vehicle stopped sending data. Like a
   phone call that suddenly goes silent. Could be the signal, the
   battery, or the device itself.
9. **`CHRONIC_FAULT_RATE`**: a vehicle has accumulated more than a
   threshold of faults over the last 30 days. A single fault is
   noise; a pile of them in a short window points at a deeper issue
   worth a maintenance dive.

## 2. Improvements

### What the MVP already handles well

Concurrency lives at the SQL layer, not in Python. Zone counters
increment via `F('entry_count') + 1` inside one UPDATE (safe under
bursts of vehicles entering the same zone). The fault cascade wraps
`select_for_update()` on Vehicle and Mission inside
`transaction.atomic()`, so concurrent fault POSTs serialize. Anomaly
detection runs in its own atomic block, so a detector failure does
not roll back the ingest.

### What we shipped after the MVP

Four scalability items landed once the core endpoints and detectors
were stable.

1. **Async anomaly detection and periodic background work.** A
   `telemetry_event_committed` signal decouples ingest from
   detection. A receiver in `apps/anomalies` dispatches a Celery
   task per event. With `CELERY_TASK_ALWAYS_EAGER=True` (the
   default for tests and single-process dev) the task runs inline.
   With a worker process consuming from a Redis broker, ingest
   returns immediately and detection runs out of band. Celery
   beat (a sidecar in the `async` docker-compose profile) drives
   two periodic tasks declared in `settings.CELERY_BEAT_SCHEDULE`:
   `telemetry.flush_zone_counter_buffer` every 5 s (drains the
   Redis-buffered zone counters into Postgres) and
   `anomalies.run_scheduled_anomaly_detection` every 30 s (runs
   `TELEMETRY_GAP`, `STUCK`, and `CHRONIC_FAULT_RATE`).

2. **Redis zone counter buffer.** Zone entries write to Redis
   (`INCR`) instead of issuing a per-event UPDATE on the same
   Postgres row. The Celery beat task above reads each counter
   and atomically decrements (or deletes) it, then applies the
   batched total to Postgres in one UPDATE per zone. Redis is
   required; tests inject a `fakeredis`-backed buffer via an
   autouse fixture.

3. **Idempotency keys.** Every event accepts an optional
   `idempotency_key`. A unique constraint plus an `IntegrityError`
   catch-and-re-query handles retries safely, even under concurrent
   posts of the same key.

4. **Index on `Anomaly.detected_at`.** `GET /anomalies` orders desc
   by `detected_at`. A dedicated B-tree index on the column keeps
   that read cheap as the table grows.

### What still needs work

1. **WebSockets for the dashboard.** Polling at 2 seconds is fine at
   50 vehicles, but the cost scales with operators × refresh rate.
   The next step is server-sent events (SSE) for the read-only feed,
   and only WebSocket if real-time interactivity is ever needed. RTK
   Query's `streamingUpdates` hook makes the swap contained to the
   API layer; components stay the same.

2. **Authentication and roles.** The API is anonymous. Production
   needs token-based.

3. **Observability.** The MVP only uses Python's `logging`. Production
   needs an error tracker (Sentry or equivalent) to catch the
   silenced detection errors, metrics for latency and throughput, and
   structured logs.

4. **Anomaly catalog extensions.** Eleven more anomalies were left
   out of this MVP because they add scope and complexity (new model
   fields, new catalogs, or product decisions that need ops input
   rather than hardcoded defaults):

   - **`IMPLAUSIBLE_JUMP`**: vehicle's reported location jumped
     impossibly fast over a short interval.
   - **`STATUS_INCONSISTENCY`**: reported `status` and instantaneous
     speed disagree on a single event (e.g. `status=idle` while
     `speed_mps > 0`). The `status=moving` while speed is near zero
     flavor is already covered by `STUCK` over a window; the
     remaining single-event flavor is deferred until ops decide which
     mismatches are real signal vs sensor jitter.
   - **`GEOFENCE_VIOLATION`**: vehicle entered a zone it is not
     supposed to be in. Needs a model to say which vehicle can go
     where.
   - **`FAULT_FLAPPING`**: vehicle keeps switching between fault and
     normal status in a short window. An intermittent fault is harder
     to diagnose than a steady one.
   - **`CHARGING_NO_PROGRESS`**: vehicle says it is charging but the
     battery is not going up. Bad cable, dirty contact, or broken
     charger.
   - **`RECURRING_ERROR_CODE`**: the same error code appears many
     times in a short window. Points to a real cause that a single
     fault event does not show on its own.
   - **`ZONE_DWELL_TOO_LONG`**: vehicle stuck in one zone for too
     long, blocking other vehicles or workflow.
   - **`OVERSPEED_IN_RESTRICTED_ZONE`**: going over the speed limit
     inside a zone with a much tighter limit (like a charging bay).
     Same speed, much higher risk.
   - **`BATTERY_PHANTOM_INCREASE`**: battery reading goes up while the
     vehicle is not charging. Sensor error or wrong reading.
   - **`CLOCK_SKEW`**: the vehicle's clock has drifted away from the
     server's clock. Not a vehicle problem on its own, but it
     confuses every detector that compares timestamps.
   - **`ZONE_CAPACITY_EXCEEDED`**: more vehicles inside a zone than
     its physical capacity allows (especially charging bays with
     limited spots).
