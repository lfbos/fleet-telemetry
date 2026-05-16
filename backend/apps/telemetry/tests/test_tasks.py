from __future__ import annotations

import pytest

from apps.fleet.tests.factories import ZoneFactory
from apps.telemetry import zone_counter_buffer
from apps.telemetry.tasks import flush_zone_counter_buffer_task


@pytest.mark.django_db
def test_flush_zone_counter_buffer_drains_pending_counts() -> None:
    """With `CELERY_TASK_ALWAYS_EAGER=True`, `.delay()` runs inline
    and the task drains the buffered counters into Postgres."""
    buffer = zone_counter_buffer.get_default()
    zone = ZoneFactory(zone_id='task-zone', name='Task Zone', entry_count=4)
    buffer.record_entry(zone.pk)
    buffer.record_entry(zone.pk)

    flush_zone_counter_buffer_task.delay()

    zone.refresh_from_db()
    assert zone.entry_count == 6
    assert buffer.pending_count(zone.pk) == 0
