from __future__ import annotations

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.fleet.tests.factories import ZoneFactory
from apps.telemetry import zone_counter_buffer


@pytest.mark.django_db
def test_drain_zone_counter_uses_atomic_sql_update() -> None:
    """`drain_to_postgres` must apply each pending count via an
    SQL-level `entry_count = entry_count + N` UPDATE (Django
    F-expression), not via a Python-side read-modify-write.

    Overlapping Celery beat ticks (or a long-running drain that
    crosses the next tick) can race. An atomic SQL increment is safe
    under that race; a read-modify-write is not.
    """
    zone = ZoneFactory(zone_id='atom-zone-1', name='Atom Zone 1', entry_count=5)
    buffer = zone_counter_buffer.get_default()
    buffer.record_entry(zone.pk)
    buffer.record_entry(zone.pk)
    buffer.record_entry(zone.pk)

    with CaptureQueriesContext(connection) as ctx:
        buffer.drain_to_postgres()

    zone_updates = [
        q['sql']
        for q in ctx.captured_queries
        if q['sql'].lstrip().upper().startswith('UPDATE')
        and '"fleet_zone"' in q['sql']
    ]
    assert len(zone_updates) == 1, (
        f'expected exactly one UPDATE on fleet_zone, got {len(zone_updates)}: '
        f'{zone_updates}'
    )

    # Atomic increment renders the SET clause with entry_count on
    # BOTH sides of the `=`:
    #   SET "entry_count" = ("fleet_zone"."entry_count" + 3)
    # A regressed read-modify-write would render with entry_count on
    # the LEFT only and a parameterized value on the right:
    #   SET "entry_count" = 8
    set_clause = zone_updates[0].split('SET', 1)[1].split('WHERE', 1)[0]
    assert set_clause.count('entry_count') >= 2, (
        f'SET clause must reference entry_count on both sides (F-expression '
        f"for atomic SQL-level increment); got {set_clause!r}"
    )

    zone.refresh_from_db()
    assert zone.entry_count == 8
