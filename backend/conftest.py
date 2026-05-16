from __future__ import annotations

from collections.abc import Iterator

import fakeredis
import pytest
from django.test import Client

from apps.telemetry import zone_counter_buffer


@pytest.fixture
def client() -> Client:
    return Client()


@pytest.fixture
def api_url() -> str:
    return '/api/v1'


@pytest.fixture(autouse=True)
def _zone_counter_buffer() -> Iterator[zone_counter_buffer.ZoneCounterBuffer]:
    """Wire a fakeredis-backed ZoneCounterBuffer for every test.

    Production code constructs the singleton from `settings.REDIS_URL`;
    tests skip that path entirely by injecting an instance built on
    `fakeredis.FakeRedis`. Reset after each test so state never leaks
    across cases.
    """
    fake = fakeredis.FakeRedis(decode_responses=True)
    buffer = zone_counter_buffer.ZoneCounterBuffer(fake)
    zone_counter_buffer.set_default(buffer)
    try:
        yield buffer
    finally:
        zone_counter_buffer.set_default(None)
