"""Tests for core/cache_manager.py."""

from __future__ import annotations

import time

from core.cache_manager import CacheManager


def test_set_and_get_returns_value():
    cache = CacheManager()
    cache.set("key1", {"a": 1}, ttl_seconds=60)
    assert cache.get("key1") == {"a": 1}


def test_get_missing_key_returns_none():
    cache = CacheManager()
    assert cache.get("missing") is None


def test_entry_expires_after_ttl():
    cache = CacheManager()
    cache.set("key1", "value", ttl_seconds=0.05)
    assert cache.get("key1") == "value"
    time.sleep(0.1)
    assert cache.get("key1") is None


def test_invalidate_removes_entry():
    cache = CacheManager()
    cache.set("key1", "value", ttl_seconds=60)
    cache.invalidate("key1")
    assert cache.get("key1") is None


def test_clear_removes_all_entries():
    cache = CacheManager()
    cache.set("key1", "value1", ttl_seconds=60)
    cache.set("key2", "value2", ttl_seconds=60)
    cache.clear()
    assert cache.get("key1") is None
    assert cache.get("key2") is None


def test_persists_to_file_and_reloads(tmp_path):
    cache_file = tmp_path / "cache.json"
    cache1 = CacheManager(cache_file=cache_file)
    cache1.set("key1", {"nested": [1, 2, 3]}, ttl_seconds=60)

    cache2 = CacheManager(cache_file=cache_file)
    assert cache2.get("key1") == {"nested": [1, 2, 3]}
