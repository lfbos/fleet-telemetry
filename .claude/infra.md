# Infrastructure Conventions

Docker · Node 22 LTS · AWS · Kubernetes · Helm · GitHub Actions · Makefile

## Layout

```
project-root/
├── infra/
│   ├── helm/<service>/         # Helm charts per service
│   ├── k8s/                    # Raw manifests (prefer Helm)
│   └── terraform/              # AWS resources (optional)
├── .github/workflows/
│   ├── backend-ci.yml
│   ├── frontend-ci.yml
│   ├── docker-build.yml
│   └── deploy.yml
├── docker-compose.yml          # Local dev deps
├── docker-compose.prod.yml     # Prod-like local
└── Makefile                    # Single entry point
```

## Makefile (single entry point)

**Always use `make <target>`** instead of remembering raw commands. The Makefile is the source of truth. If a task doesn't exist as a target, add it before running.

See `Makefile` in the project root for the full list of targets. Run `make help` to see them.

Expected variables (set via env or `.env.make`):
- `PROJECT` — project slug for image tags.
- `ENV` — target env for helm (`dev`, `staging`, `prod`).
- `DB_NAME` — local DB name.

Common targets:
- `make install` — install backend + frontend deps
- `make dev` — start docker deps; then `make be-dev` / `make fe-dev`
- `make test` / `make lint` / `make typecheck` — all stacks
- `make ci` — run full CI suite locally (must pass before pushing)
- `make docker-up` / `make db-shell` / `make db-reset`
- `make helm-lint` / `make helm-template ENV=dev` / `make helm-deploy ENV=staging`

## Docker Conventions

- **Multi-stage Dockerfiles** for backend and frontend.
- **Slim/alpine bases**: `python:3.13-slim`, `node:22-alpine`.
- **Non-root user** in runtime stage. Never `USER root` in production images.
- **Pin base images** to a specific minor version (`python:3.13-slim`, not `python:latest`).
- `.dockerignore` mirrors `.gitignore` + `node_modules`, `.venv`, `__pycache__`, `dist`, `.git`.
- **One image per service**. Don't bundle backend and frontend.
- Build args for non-secret config. **Never bake secrets** into images.

```dockerfile
# Backend Dockerfile
FROM python:3.13-slim AS builder
WORKDIR /app
RUN pip install uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

FROM python:3.13-slim
WORKDIR /app
RUN useradd -m -u 1000 app
COPY --from=builder /app/.venv /app/.venv
COPY --chown=app:app . .
USER app
ENV PATH="/app/.venv/bin:$PATH"
CMD ["gunicorn", "config.wsgi", "--bind", "0.0.0.0:8000", "--workers", "4"]
```

```dockerfile
# Frontend Dockerfile
FROM node:22-alpine AS builder
WORKDIR /app
RUN corepack enable
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
RUN pnpm build

FROM nginx:1.27-alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

## AWS Conventions

- **ECR** for image registry. Tag with **git SHA** (`:sha-abc1234`) for deployable artifacts. `latest` only for local dev.
- **Secrets Manager** for all secrets. Never plain env vars or SSM SecureString in K8s — use Secrets Manager + External Secrets Operator.
- **IRSA** (IAM Roles for Service Accounts) for pod-level AWS perms. Never long-lived access keys in pods.
- **RDS PostgreSQL 17** with read replicas in prod. **RDS Proxy** if connection count is a concern (autoscaling pods).
- **S3** for uploads/static. Use **presigned URLs** for client uploads.
- **CloudWatch Logs** for stdout (Fluent Bit or similar). Structured JSON logs.
- One primary region per env.

## Kubernetes Conventions

- Namespace per environment: `dev`, `staging`, `prod`.
- **Helm charts** in `infra/helm/<service>/`. Values per env: `values.dev.yaml`, etc.
- **Resource requests + limits** required on every container.
- **Liveness + readiness probes** required. Django Ninja exposes `/api/health/`.
- **HPA** on backend pods (CPU + custom metrics).
- **Migrations as Helm pre-install/pre-upgrade Job**, not in pod startup.
- **ConfigMaps** for non-secret config, **Secrets** mounted from Secrets Manager via External Secrets Operator.
- **NetworkPolicies** in prod: backend pods only accept traffic from ingress + frontend pods.
- **PodDisruptionBudgets** for production backends (`minAvailable: 1`).

Typical topology:

```
Internet
  → AWS ALB (Ingress)
    → frontend Service (nginx serving built React)
    → backend Service (gunicorn)
      → RDS PostgreSQL 17 (via RDS Proxy)
      → Redis (ElastiCache)
      → S3 (uploads)
```

## GitHub Actions / CI/CD

- One workflow per concern. Don't bundle in `ci.yml`:
  - `backend-ci.yml` — lint, typecheck, test, coverage
  - `frontend-ci.yml` — lint, typecheck, test, build
  - `docker-build.yml` — build + push on merge to main / tag
  - `deploy.yml` — Helm upgrade against EKS, manual dispatch or on tag
- **CI calls Makefile targets** (`make ci-backend`, `make ci-frontend`). Guarantees local/CI parity.
- **Path filters** so backend changes don't trigger frontend pipelines.
- **Cache deps**: `uv` cache, `pnpm` cache, Docker layer cache.
- **OIDC** for AWS auth — never long-lived keys in GitHub secrets. Use `aws-actions/configure-aws-credentials@v4` with `role-to-assume`.
- **Required checks** on `main`: backend CI, frontend CI, security scan.
- **GitHub Environments** (`dev`, `staging`, `prod`) with manual approval on prod.
- **Image tags**: `sha-${{ github.sha }}`. Never deploy `:latest` past local.
- **Security scanning**: `trivy` for images, `pip-audit` + `pnpm audit` for deps. Fail on HIGH/CRITICAL.

```yaml
# .github/workflows/deploy.yml
name: Deploy
on:
  workflow_dispatch:
    inputs:
      environment: { type: choice, options: [dev, staging, prod] }
      image_tag: { type: string, required: true }

permissions:
  id-token: write   # OIDC
  contents: read

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: ${{ inputs.environment }}
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: ${{ secrets.AWS_DEPLOY_ROLE }}
          aws-region: us-east-1
      - run: aws eks update-kubeconfig --name <cluster>
      - uses: azure/setup-helm@v4
      - run: make helm-deploy ENV=${{ inputs.environment }} IMAGE_TAG=${{ inputs.image_tag }}
```

## Gotchas

- Docker on macOS (Apple Silicon): build with `--platform linux/amd64` when targeting x86 EKS, or use multi-arch buildx.
- Helm `--wait` doesn't catch all failure modes; combine with `kubectl rollout status` in CI.
- EKS IRSA roles must trust BOTH the OIDC provider AND the service account namespace/name.
- GitHub Actions `pull_request` workflows can't access secrets when triggered from forks — `pull_request_target` is risky; review carefully.
- RDS Proxy has per-proxy connection limits; monitor if autoscaling aggressively.
- `kubectl edit` in prod is a smell — always go through Helm/GitOps.
