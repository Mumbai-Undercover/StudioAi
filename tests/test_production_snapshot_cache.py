"""Tests for production snapshot cache."""

import time

from packages.application.production_snapshot_cache import ProductionSnapshotCache


def test_ttl_cache_reuses_value():
    cache = ProductionSnapshotCache(ttl_seconds=60)
    calls = {"n": 0}

    def factory():
        calls["n"] += 1
        return {"ok": True}

    assert cache.get_or_set("key", factory)["ok"] is True
    assert cache.get_or_set("key", factory)["ok"] is True
    assert calls["n"] == 1


def test_ttl_cache_expires():
    cache = ProductionSnapshotCache(ttl_seconds=0.01)
    calls = {"n": 0}

    def factory():
        calls["n"] += 1
        return calls["n"]

    assert cache.get_or_set("key", factory) == 1
    time.sleep(0.02)
    assert cache.get_or_set("key", factory) == 2


def test_invalidate():
    cache = ProductionSnapshotCache(ttl_seconds=60)
    cache.get_or_set("a", lambda: 1)
    cache.invalidate("a")
    assert cache.get_or_set("a", lambda: 2) == 2
