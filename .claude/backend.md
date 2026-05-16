# Backend Conventions

Django 5.1+ · Django Ninja 1.x · Pydantic v2 · PostgreSQL 17+ · Python 3.13 · uv · pytest

## Project Layout

```
backend/
├── apps/<domain>/
│   ├── api.py              # Django Ninja Router
│   ├── schemas.py          # Pydantic schemas (In/Out/Update)
│   ├── models.py           # Django ORM
│   ├── services.py         # Business logic
│   └── tests/
│       ├── conftest.py
│       ├── factories.py
│       ├── test_api.py
│       └── test_services.py
├── config/                 # settings, urls, asgi/wsgi
├── manage.py
├── pyproject.toml          # includes [tool.pytest.ini_options]
└── Dockerfile
```

## Django Ninja API

- All endpoints in `apps/<domain>/api.py` as `Router` instances mounted in `config/urls.py`.
- Use Pydantic schemas for **all** request/response bodies — never return raw ORM instances.
- Schema naming: `<Entity>In`, `<Entity>Out`, `<Entity>Update`.
- Auth via `@router.get("/foo", auth=AuthBearer())` — never bypass.
- Pagination: `ninja.pagination.paginate` with `PageNumberPagination`.

```python
# apps/orders/schemas.py
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from decimal import Decimal

class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    total: Decimal
    created_at: datetime

# apps/orders/api.py
from ninja import Router
from .schemas import OrderOut
from .services import list_orders_for_user

router = Router(tags=["orders"])

@router.get("/orders", response=list[OrderOut], auth=AuthBearer())
def list_orders(request):
    return list_orders_for_user(request.auth.user_id)
```

## Service Layer

- Business logic goes in `apps/<domain>/services.py`. Routers stay thin (parse request, shape response).
- Services receive primitives or schemas, return ORM instances or schemas.
- No cross-app imports of models — go through the owning app's services.

## Database

- `select_related` / `prefetch_related` proactively; flag N+1 in PR review.
- Wrap multi-model writes in `transaction.atomic()`.
- One logical change per migration. Never edit applied migrations — create a new one.
- Index columns used in `.filter()` / `.order_by()` on large tables.
- `BigAutoField` as default PK (`DEFAULT_AUTO_FIELD`).

## Type Hints

- All function signatures with type hints, including return types.
- `from __future__ import annotations` at the top of files with forward refs.
- Prefer `list[X]` / `dict[X, Y]` over `List` / `Dict`.

## Testing (pytest)

### Required dev dependencies

`pytest`, `pytest-django`, `pytest-cov`, `pytest-xdist`, `pytest-watch`, `factory-boy`, `freezegun`, `respx` (or `responses`).

### Configuration (`pyproject.toml`)

```toml
[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "config.settings.test"
python_files = ["test_*.py", "*_test.py"]
addopts = ["-ra", "--strict-markers", "--strict-config", "--reuse-db"]
markers = [
    "slow: marks tests as slow",
    "integration: tests that hit external services",
    "e2e: end-to-end tests",
]
filterwarnings = ["error", "ignore::DeprecationWarning:django.*"]

[tool.coverage.run]
source = ["apps", "config"]
omit = ["*/migrations/*", "*/tests/*", "*/admin.py"]
branch = true

[tool.coverage.report]
fail_under = 80
show_missing = true
```

### Structure

- One `tests/` per app: `apps/<domain>/tests/`.
- `conftest.py` at app level for fixtures; project-level only for shared fixtures.
- One factory per model in `apps/<domain>/tests/factories.py`.
- Test files: `test_<module>.py` matching the source module.

### Patterns

```python
# apps/orders/tests/factories.py
import factory
from factory.django import DjangoModelFactory
from apps.orders.models import Order
from apps.users.tests.factories import UserFactory

class OrderFactory(DjangoModelFactory):
    class Meta:
        model = Order

    user = factory.SubFactory(UserFactory)
    total = factory.Faker("pydecimal", left_digits=4, right_digits=2, positive=True)
```

```python
# apps/orders/tests/test_api.py
import pytest
from ninja.testing import TestClient
from apps.orders.api import router
from apps.orders.tests.factories import OrderFactory

pytestmark = pytest.mark.django_db

@pytest.fixture
def client():
    return TestClient(router)

def test_list_orders_returns_only_owned(client, user, other_user):
    OrderFactory.create_batch(3, user=user)
    OrderFactory.create_batch(2, user=other_user)

    response = client.get("/orders", headers={"Authorization": f"Bearer {user.token}"})

    assert response.status_code == 200
    assert len(response.json()) == 3
```

```python
# apps/orders/tests/test_services.py
import pytest
from decimal import Decimal
from freezegun import freeze_time
from apps.orders.services import compute_order_total
from apps.orders.tests.factories import OrderFactory

pytestmark = pytest.mark.django_db

@freeze_time("2026-01-15")
def test_compute_order_total_applies_january_discount():
    order = OrderFactory(total="100.00")
    result = compute_order_total(order.id)
    assert result == Decimal("90.00")
```

### Rules

- `pytestmark = pytest.mark.django_db` at module level instead of repeating the decorator.
- Use `pytest.fixture` for setup; avoid `setUp`/`tearDown`.
- Mark slow tests with `@pytest.mark.slow`; exclude from default runs (`make be-test-fast`).
- Mock external HTTP with `respx` (httpx) or `responses` (requests) — never hit real APIs.
- Mock time with `freezegun.freeze_time`, not by patching `datetime.now`.
- Use `pytest.raises` for expected exceptions; assert on message when relevant.
- Parametrize tests instead of looping: `@pytest.mark.parametrize("input,expected", [...])`.

## Gotchas

- Django Ninja's OpenAPI lives at `/api/docs`. If `make fe-api-types` breaks, check the schema there first.
- Pydantic v2: `model_config = ConfigDict(...)`, not the v1 `class Config`.
- PostgreSQL JSONB: use `models.JSONField()` (Django 3.1+), not the older `django.contrib.postgres.fields.JSONField`.
- `pytest --reuse-db` speeds up local runs; if migrations fail, drop the test DB: `make db-reset`.
- `factory-boy` `SubFactory` can create unnecessary related objects; use `factory.SelfAttribute` or pass fixtures for chained relationships.
- Python 3.13 free-threaded build (`python3.13t`) is experimental — use standard `python:3.13-slim` for production.
