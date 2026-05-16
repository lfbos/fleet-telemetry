"""Redis-backed buffer for zone entry counters.

Many vehicles can enter the same zone in the same second, all writing
to the same Postgres row. We buffer those increments in Redis (`INCR`),
and a Celery beat task drains the batched totals to Postgres a few
seconds later.
"""
from __future__ import annotations

import logging
from typing import ClassVar, cast

import redis
from django.conf import settings
from django.db import transaction
from django.db.models import F

from apps.fleet.models import Zone

logger = logging.getLogger(__name__)


class ZoneCounterBuffer:
    """Buffer zone-entry increments in Redis and drain them to Postgres."""

    PENDING_KEY_PREFIX: ClassVar[str] = 'zone_pending:'

    def __init__(self, client: redis.Redis) -> None:
        self._client = client

    def record_entry(self, zone_pk: int) -> None:
        self._client.incr(f'{self.PENDING_KEY_PREFIX}{zone_pk}')

    def pending_count(self, zone_pk: int) -> int:
        # `decode_responses=True` on the client guarantees a str on hit;
        # the cast is just to satisfy the sync/async-union return type.
        value = self._client.get(f'{self.PENDING_KEY_PREFIX}{zone_pk}')
        return int(cast(str, value)) if value is not None else 0

    def pending_counts_by_zone(self) -> dict[int, int]:
        # SCAN over the namespace, strip the prefix to recover each zone pk.
        out: dict[int, int] = {}
        for key in self._client.scan_iter(match=f'{self.PENDING_KEY_PREFIX}*'):
            raw = self._client.get(key)
            if raw is None:
                continue
            zone_pk = int(cast(str, key).split(':', 1)[1])
            out[zone_pk] = int(cast(str, raw))
        return out

    def drain_to_postgres(self) -> dict[int, int]:
        """Flush every pending counter into its Postgres `entry_count`.

        Strategy per key, in this order:
          1. Read the current count from Redis.
          2. Apply `entry_count + count` to Postgres in one UPDATE.
          3. Atomically subtract that count from Redis (or delete if 0).

        Postgres-first means a Postgres failure leaves the buffered
        value intact for the next tick. Missing zones are dropped with
        a warning — fleet zones are hardcoded in
        `apps/fleet/constants.py::ZONES`, so this is an alert, not a
        recovery path.
        """
        flushed: dict[int, int] = {}
        for key in list(
            self._client.scan_iter(match=f'{self.PENDING_KEY_PREFIX}*')
        ):
            raw = self._client.get(key)
            if raw is None:
                continue
            count = int(cast(str, raw))
            if count == 0:
                continue
            zone_pk = int(cast(str, key).split(':', 1)[1])
            with transaction.atomic():
                updated = Zone.objects.filter(pk=zone_pk).update(
                    entry_count=F('entry_count') + count
                )
            if updated:
                self._subtract_or_delete(key, count)
                flushed[zone_pk] = count
            else:
                logger.warning(
                    'Dropping %s buffered entries for unknown zone pk=%s',
                    count,
                    zone_pk,
                )
                self._subtract_or_delete(key, count)
        return flushed

    def _subtract_or_delete(self, key: str, count: int) -> None:
        """Atomically subtract `count` from `key`; delete the key when
        the remainder is ≤ 0.

        Uses Redis WATCH/MULTI/EXEC so a concurrent writer (another
        `record_entry` between our read and our write) does not get
        silently overwritten — the transaction aborts and we retry.
        """
        with self._client.pipeline() as pipe:
            while True:
                try:
                    pipe.watch(key)
                    current = pipe.get(key)
                    if current is None:
                        pipe.unwatch()
                        return
                    remaining = int(cast(str, current)) - count
                    pipe.multi()
                    if remaining <= 0:
                        pipe.delete(key)
                    else:
                        pipe.set(key, remaining)
                    pipe.execute()
                    return
                except redis.WatchError:
                    continue


_default: ZoneCounterBuffer | None = None


def get_default() -> ZoneCounterBuffer:
    """Module-level singleton built from `settings.REDIS_URL`."""
    global _default
    if _default is None:
        _default = ZoneCounterBuffer(
            redis.from_url(settings.REDIS_URL, decode_responses=True)
        )
    return _default


def set_default(buffer: ZoneCounterBuffer | None) -> None:
    """Test hook: inject a fakeredis-backed buffer."""
    global _default
    _default = buffer
