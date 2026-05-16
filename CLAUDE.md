# CLAUDE.md

Project guide for Claude Code. Read this first, then load the relevant reference doc for the task at hand.

## Project context

Monitoring service for a fleet of ~50 autonomous industrial vehicles operating in a warehouse. Each vehicle emits a JSON telemetry event at 1 Hz containing: `vehicle_id`, `timestamp`, `lat/lon`, `battery_pct`, `speed_mps`, `status` (`idle`/`moving`/`charging`/`fault`), `error_codes`, and `zone_entered` (the zone the vehicle just crossed into, or `null` otherwise).

The warehouse is partitioned into 20 named zones (hardcoded in `backend/apps/fleet/constants.py::ZONES`). The system needs to:

- Ingest telemetry under bursty concurrent writes
- Track per-zone entry counts safely under contention
- Atomically cancel an active mission and open a maintenance record when a vehicle transitions to `fault`
- Detect anomalies in real time (per-event) and on a schedule (cron)
- Expose REST endpoints for current fleet state and recent anomalies
- Surface a small operator dashboard (vehicle status, last anomaly per vehicle, zone counters)

For decisions and trade-offs, see `docs/ADR.md`.

## Tech Stack

- **Backend**: Python 3.13, Django 5.1+, Django Ninja 1.x, Pydantic v2, PostgreSQL 17+, uv
- **Frontend**: React 19, TypeScript (strict), Vite 5+, Redux Toolkit + RTK Query, react-redux 9+, Tailwind v3+, pnpm
- **Testing**: pytest + factory-boy (backend), Vitest + Playwright (frontend)
- **Infra**: Docker, Node 22 LTS, AWS, Kubernetes + Helm, GitHub Actions
- **Task runner**: Makefile (single entry point — see `make help`)

## Core Rules (universal)

1. **Use `make <target>`** instead of raw commands. Add a target if missing.
2. **Run `make ci` before claiming a task is done.**
3. **Pydantic schemas at API boundaries** — never return raw Django ORM instances from Ninja.
4. **TypeScript strict, no `any`.** Use `unknown` and narrow.
5. **RTK Query for server state** — never raw `fetch` or data-fetching in `useEffect`.
6. **Test coverage gate: 80%.** Tests required for changed behavior.
7. **Wrap multi-step DB writes in `transaction.atomic()`.**
8. **Use `select_related` / `prefetch_related`** to avoid N+1.
9. **Pin dep versions** — Docker base images, lockfiles committed.
10. **Never commit** `.env`, secrets, or API keys.
11. **Never deploy `:latest`** to staging or prod — use git SHA tags.
12. **Never bypass auth** "for testing" in production code paths.
13. **Never add** dependencies manually, always using the tools available

## Reference Documents

Load these on demand based on what you're working on. Do not read all upfront.

### Backend — `@.claude/backend.md`
**Read when:** Working on Django apps, Ninja routers, services, models, migrations, or pytest. Covers Django Ninja API patterns, service layer, ORM rules, type hints, and the full pytest setup (factories, fixtures, configuration).

### Frontend — `@.claude/frontend.md`
**Read when:** Working on React components, Redux slices, RTK Query endpoints, Tailwind styling, or Vitest/Playwright tests. Covers React 19 features to prefer, state management split, API type generation, and testing patterns.

### Infrastructure — `@.claude/infra.md`
**Read when:** Touching Dockerfiles, docker-compose, Helm charts, K8s manifests, AWS resources, or GitHub Actions workflows. Covers multi-stage Docker, ECR + IRSA + Secrets Manager, Helm conventions, and CI/CD pipelines.

## Project Structure

```
fleet-telemetry-app/
├── backend/                # Django + Ninja
├── frontend/               # React + Vite
├── infra/                  # helm/, k8s/, terraform/
├── .github/workflows/      # CI/CD
├── docker-compose.yml      # Local dev deps
├── Makefile                # Run `make help`
├── CLAUDE.md
└── .claude/                # AI reference docs (committed)
    ├── backend.md
    ├── frontend.md
    └── infra.md
```

## Ask first before

- Adding new dependencies (heavy ones especially).
- Schema changes requiring data backfill.
- Auth, permissions, or billing logic changes.
- Cross-app refactors (moving models between Django apps).
- IAM policy changes or new AWS services with ongoing cost.
