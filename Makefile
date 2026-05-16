.PHONY: help install test lint typecheck build clean ci \
        be-install be-dev be-test be-test-cov be-lint be-format be-typecheck \
        be-migrate be-makemigrations \
        fe-install fe-dev fe-test fe-test-watch fe-test-cov \
        fe-lint fe-typecheck fe-build \
        docker-up docker-up-all docker-down docker-down-v docker-logs \
        ci-backend ci-frontend

# Default target
help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-25s\033[0m %s\n", $$1, $$2}'

# ============================================================
# Top-level (composite)
# ============================================================
install: be-install fe-install ## Install all dependencies (backend + frontend)
test: be-test fe-test ## Run all tests
lint: be-lint fe-lint ## Lint everything
typecheck: be-typecheck fe-typecheck ## Type-check everything
build: fe-build ## Build all production artifacts
ci: ci-backend ci-frontend ## Run full CI suite locally
clean: ## Remove build artifacts, caches, node_modules, venvs
	cd backend && rm -rf .venv .pytest_cache .ruff_cache .mypy_cache htmlcov .coverage
	cd frontend && rm -rf node_modules dist .vite coverage

# ============================================================
# Backend (Django)
# ============================================================
be-install: ## Backend: install deps
	cd backend && uv sync

be-dev: ## Backend: run dev server
	cd backend && uv run python manage.py runserver

be-test: ## Backend: run pytest
	cd backend && uv run pytest

be-test-cov: ## Backend: run pytest with coverage
	cd backend && uv run pytest --cov --cov-report=html --cov-report=term

be-lint: ## Backend: ruff check
	cd backend && uv run ruff check .

be-format: ## Backend: ruff format
	cd backend && uv run ruff format .

be-typecheck: ## Backend: mypy
	cd backend && uv run mypy .

be-migrate: ## Backend: run migrations
	cd backend && uv run python manage.py migrate

be-makemigrations: ## Backend: create migrations
	cd backend && uv run python manage.py makemigrations

# ============================================================
# Frontend (React)
# ============================================================
fe-install: ## Frontend: install deps
	cd frontend && pnpm install

fe-dev: ## Frontend: dev server
	cd frontend && pnpm dev

fe-test: ## Frontend: vitest run
	cd frontend && pnpm test:run

fe-test-watch: ## Frontend: vitest watch
	cd frontend && pnpm test

fe-test-cov: ## Frontend: vitest with coverage
	cd frontend && pnpm test:coverage

fe-lint: ## Frontend: eslint
	cd frontend && pnpm lint

fe-typecheck: ## Frontend: tsc --noEmit
	cd frontend && pnpm typecheck

fe-build: ## Frontend: production build
	cd frontend && pnpm build

# ============================================================
# Docker (local)
# ============================================================
docker-up: ## Start the Postgres + Redis data services (no app containers)
	docker-compose up -d postgres redis

docker-up-all: ## Start the full stack in docker (postgres + redis + backend + frontend)
	docker-compose up -d

docker-down: ## Stop docker-compose
	docker-compose down

docker-down-v: ## Stop docker-compose AND remove volumes (DANGER: destroys DB)
	docker-compose down -v

docker-logs: ## Tail all docker-compose logs
	docker-compose logs -f

# ============================================================
# CI mirrors (so devs can run the exact CI suite locally)
# ============================================================
ci-backend: be-lint be-typecheck be-test-cov ## Run backend CI suite locally
ci-frontend: fe-lint fe-typecheck fe-test-cov fe-build ## Run frontend CI suite locally
