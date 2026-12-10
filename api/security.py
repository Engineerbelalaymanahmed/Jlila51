"""
Jlila51 API — Authentication & Rate Limiting
=================================================
API keys are created via the CLI (`jlila51 apikey create <name>`),
never through the API itself -- there is no endpoint that can mint
credentials, which avoids any bootstrapping-trust problem. This module
only validates keys presented via the `X-API-Key` header, and enforces
a per-key rate limit (sliding window) as part of that same check,
since rate limiting only makes sense once we know who is asking. See
docs/ARCHITECTURE.md for the rationale.
"""

from __future__ import annotations

import hashlib
import secrets
import threading
import time
from collections import defaultdict

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session as SqlaSession

from api.dependencies import get_db
from core.config import ConfigManager
from database.models import ApiKeyRecord
from utils.time_utils import utcnow

_KEY_PREFIX = "jlila51_"


def generate_api_key() -> tuple[str, str]:
    """Return (plaintext_key, key_hash). Only the hash is ever stored."""
    plaintext = f"{_KEY_PREFIX}{secrets.token_urlsafe(32)}"
    return plaintext, hash_key(plaintext)


def hash_key(plaintext: str) -> str:
    return hashlib.sha256(plaintext.encode("utf-8")).hexdigest()


class RateLimiter:
    """A simple thread-safe sliding-window rate limiter, keyed by an arbitrary string."""

    def __init__(self, max_requests: int = 60, window_seconds: float = 60.0) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def check(self, key: str) -> bool:
        now = time.time()
        cutoff = now - self.window_seconds
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] < cutoff:
                hits.pop(0)
            if len(hits) >= self.max_requests:
                return False
            hits.append(now)
            return True


_api_config = ConfigManager().config.api
_rate_limiter = RateLimiter(max_requests=_api_config.rate_limit_per_minute, window_seconds=60.0)


def require_api_key(
    x_api_key: str | None = Header(default=None),
    db: SqlaSession = Depends(get_db),
) -> ApiKeyRecord:
    """FastAPI dependency: validate X-API-Key and enforce the per-key rate limit."""
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-API-Key header"
        )

    key_hash = hash_key(x_api_key)
    record = (
        db.query(ApiKeyRecord)
        .filter(ApiKeyRecord.key_hash == key_hash, ApiKeyRecord.revoked.is_(False))
        .one_or_none()
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or revoked API key"
        )

    if not _rate_limiter.check(key_hash):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
            headers={"Retry-After": "60"},
        )

    record.last_used_at = utcnow()
    db.commit()
    return record
