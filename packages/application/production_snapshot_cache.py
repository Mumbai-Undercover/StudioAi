"""
Short-lived TTL cache for expensive production scans.

Ground-truth and vertical-slice scans walk the Unreal Content tree and
manifests — too slow to repeat on every dashboard API call.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T")

DEFAULT_TTL_SECONDS = 45.0


class ProductionSnapshotCache:
    """Process-wide TTL cache keyed by scan type."""

    def __init__(self, ttl_seconds: float = DEFAULT_TTL_SECONDS) -> None:
        self.ttl = ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()
        self._inflight: dict[str, threading.Event] = {}

    def get_or_set(self, key: str, factory: Callable[[], T]) -> T:
        with self._lock:
            hit = self._store.get(key)
            if hit and time.time() - hit[0] < self.ttl:
                return hit[1]
            if key in self._inflight:
                waiter = self._inflight[key]
                is_owner = False
            else:
                waiter = threading.Event()
                self._inflight[key] = waiter
                is_owner = True

        if not is_owner:
            waiter.wait(timeout=120)
            with self._lock:
                hit = self._store.get(key)
                if hit:
                    return hit[1]
            return factory()

        try:
            value = factory()
            with self._lock:
                self._store[key] = (time.time(), value)
            return value
        finally:
            with self._lock:
                event = self._inflight.pop(key, None)
            if event:
                event.set()

    def invalidate(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._store.clear()
            else:
                self._store.pop(key, None)


_GLOBAL_CACHE = ProductionSnapshotCache()


def get_production_cache() -> ProductionSnapshotCache:
    return _GLOBAL_CACHE
