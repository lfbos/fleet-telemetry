# fleet-telemetry-app — backend

Django 6 + Django Ninja 1.x REST API for the fleet telemetry monitoring
service. Persists telemetry events from up to 50 autonomous vehicles,
tracks per-zone entry counts under concurrent ingest, runs anomaly
detection, and exposes operator endpoints for fleet state queries and
fault overrides.

## Quick start

Requirements: Docker (for Postgres + Redis), Python ≥ 3.13,
[uv](https://docs.astral.sh/uv/), GNU make. All commands below should
be run **from the repo root**.

```bash
cp backend/.env.example backend/.env   # default creds work for local
make docker-up                         # start postgres on :5433 + redis on :6379
make be-install                        # uv sync
make be-migrate                        # apply migrations + seed (20 zones, 50 vehicles)
make be-dev                            # runserver on :8000
```

`make docker-up` starts only the data services (Postgres + Redis); the
backend runs on the host so hot-reload works. To run the whole stack
in containers instead, use `make docker-up-all`.

Browse the live OpenAPI at <http://localhost:8000/api/v1/docs>.

## Configuration

`backend/.env` must define `REDIS_URL` — the backend uses Redis for
the zone counter buffer (`/zones/counts` returns 500 without it) and
as the Celery broker. The default in `.env.example`
(`redis://localhost:6379/0`) points at the local docker-compose
service.

## Endpoints

All under `/api/v1`. Full schemas at `/api/v1/docs`.

| Method | Path                                       | Purpose                                            |
|--------|--------------------------------------------|----------------------------------------------------|
| GET    | `/health`                                  | Liveness probe                                     |
| GET    | `/fleet/state`                             | Per-status counts across all vehicles + total      |
| GET    | `/vehicles`                                | List all vehicles with current state               |
| GET    | `/zones/counts`                            | Per-zone entry counts                              |
| POST   | `/telemetry/events`                        | Ingest a telemetry event                           |
| POST   | `/vehicles/{vehicle_id}/fault`             | Operator override: transition vehicle to fault     |
| GET    | `/anomalies?vehicle_id=&from=&to=&limit=`  | List anomalies filtered by vehicle and time range  |

## Project structure

```
backend/apps/
├── fleet/        Vehicle, Mission, MaintenanceRecord, Zone
├── telemetry/    TelemetryEvent + ingest_event + ZoneCounterBuffer
└── anomalies/    Anomaly + 9 detectors under detectors/<type>.py,
                  dispatched by services.py
```

## Commands

```bash
make ci-backend     # full CI: ruff + mypy + pytest + coverage
make be-test        # pytest only
make be-lint        # ruff check
make be-typecheck   # mypy
make docker-down-v  # drop local DB volume (destructive)
make docker-up      # start postgres + redis again
make be-migrate     # apply migrations + seed
```

## Async detection (optional)

Anomaly detection runs synchronously by default
(`CELERY_TASK_ALWAYS_EAGER=true`). To move detection off the request
thread, start the Celery worker + beat sidecars:

```bash
docker-compose --profile async up celery_worker celery_beat
```

Beat fires the periodic `flush_zone_counter_buffer` (5 s) and
`run_scheduled_anomaly_detection` (30 s) tasks. Schedule lives in
`settings.CELERY_BEAT_SCHEDULE`.
