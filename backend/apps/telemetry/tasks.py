from __future__ import annotations

from celery import shared_task

from apps.telemetry import zone_counter_buffer


@shared_task(
    name='telemetry.flush_zone_counter_buffer',
    ignore_result=True,
)
def flush_zone_counter_buffer_task() -> dict[int, int]:
    """Drain Redis-buffered zone counters into Postgres.

    `drain_to_postgres` only decrements the Redis counter after the
    Postgres UPDATE succeeds, so a failure here leaves the buffered
    values intact for the next tick.
    """
    return zone_counter_buffer.get_default().drain_to_postgres()
