"""Unit tests for api/security.py's RateLimiter."""

from __future__ import annotations

import time

from api.security import RateLimiter


def test_allows_requests_under_limit():
    limiter = RateLimiter(max_requests=3, window_seconds=60)
    assert limiter.check("key1") is True
    assert limiter.check("key1") is True
    assert limiter.check("key1") is True


def test_rejects_requests_over_limit():
    limiter = RateLimiter(max_requests=2, window_seconds=60)
    assert limiter.check("key1") is True
    assert limiter.check("key1") is True
    assert limiter.check("key1") is False


def test_different_keys_have_independent_limits():
    limiter = RateLimiter(max_requests=1, window_seconds=60)
    assert limiter.check("key1") is True
    assert limiter.check("key2") is True


def test_window_resets_after_expiry():
    limiter = RateLimiter(max_requests=1, window_seconds=0.05)
    assert limiter.check("key1") is True
    assert limiter.check("key1") is False
    time.sleep(0.1)
    assert limiter.check("key1") is True
