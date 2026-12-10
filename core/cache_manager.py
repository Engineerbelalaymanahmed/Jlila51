"""
Jlila51 — Cache Manager
============================
A simple TTL-based cache (in-memory by default, optionally persisted
to a JSON file) used to avoid redundant network calls for slow or
rate-limited lookups (GeoIP, WHOIS). Caching is opt-in per module call
(`cache=` in options) rather than forced framework-wide, since some
results -- a port scan, for instance -- must always reflect the
current moment. See docs/ARCHITECTURE.md.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class CacheManager:
    """A minimal TTL cache. Values must be JSON-serializable if a cache_file is used."""

    def __init__(self, cache_file: str | Path | None = None) -> None:
        self._store: dict[str, tuple[float, Any]] = {}  # key -> (expires_at_epoch, value)
        self._cache_file = Path(cache_file) if cache_file else None
        if self._cache_file and self._cache_file.exists():
            self._load()

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl_seconds: float = 300.0) -> None:
        self._store[key] = (time.time() + ttl_seconds, value)
        if self._cache_file:
            self._persist()

    def invalidate(self, key: str) -> None:
        self._store.pop(key, None)
        if self._cache_file:
            self._persist()

    def clear(self) -> None:
        self._store.clear()
        if self._cache_file:
            self._persist()

    def _persist(self) -> None:
        cache_file = self._cache_file
        if cache_file is None:  # defensive: only called when a cache_file is configured
            return
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(self._store))

    def _load(self) -> None:
        cache_file = self._cache_file
        if cache_file is None:
            return
        try:
            raw = json.loads(cache_file.read_text())
            self._store = {key: tuple(entry) for key, entry in raw.items()}
        except (json.JSONDecodeError, OSError):
            self._store = {}
