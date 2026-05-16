# fleet-telemetry-app — frontend

React 19 + TypeScript (strict) + Vite operator dashboard for the
fleet telemetry monitoring service. Polls the backend every 2 s and
renders vehicle status, recent anomalies, and per-zone entry counts.

## Quick start

Requirements: Node 22 LTS, [pnpm](https://pnpm.io/), and the backend
running on `localhost:8000` (see `backend/README.md`). All commands
should be run **from the repo root**.

```bash
make fe-install     # pnpm install
make fe-dev         # Vite dev server on :5173
```

Open <http://localhost:5173>. The Vite dev server proxies `/api/*` to
`http://localhost:8000`, so the dashboard talks to a backend running
on the host with no extra config.

## Architecture

- **State management** — Redux Toolkit + RTK Query. Server state
  goes through `apps.anomalies` / `apps.fleet` / `apps.zones` API
  slices; local UI state stays in component hooks.
- **API base URL** — defaults to `/api/v1/` (relative). Override with
  `VITE_API_URL=https://api.example.com/api/v1` for deployed builds
  where the backend lives on a different origin.
- **Styling** — Tailwind v3.
- **Testing** — Vitest + Testing Library. RTK Query hooks are mocked
  per test for isolation.

## Project structure

```
frontend/src/
├── app/              Redux store, RTK Query base
├── features/
│   ├── fleet/        Fleet state + vehicle list
│   ├── anomalies/    Recent anomalies feed
│   ├── zones/        Zone entry counters
│   ├── dashboard/    Combined operator view (VehicleGrid, panels)
│   └── health/       Backend reachability indicator
├── lib/              baseApi, time helpers
└── test/             setup + helpers
```

## Configuration

`frontend/.env` (optional):

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_API_URL` | _(unset)_ | Backend API origin. Leave unset in local dev to use the Vite proxy (`/api` → `localhost:8000`). |

## Commands

```bash
make fe-install     # pnpm install
make fe-dev         # Vite dev server on :5173 (hot reload)
make fe-build       # production build to dist/
make fe-test        # vitest (single run)
make fe-test-watch  # vitest watch mode
make fe-test-cov    # vitest with v8 coverage (HTML in coverage/)
make fe-lint        # eslint
make fe-typecheck   # tsc --noEmit
make ci-frontend    # lint + typecheck + test-cov + build (mirrors CI)
```
