"""
Jlila51 API — Shared Dependencies
======================================
Database engine/session wiring for FastAPI's dependency injection. The
engine is created once at import time (the standard SQLAlchemy +
FastAPI pattern); each request gets its own lightweight Session drawn
from that shared connection pool via `get_db`.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import Engine
from sqlalchemy.orm import Session as SqlaSession

from core.config import ConfigManager, JlilaConfig
from database.engine import get_engine, get_session_factory, init_db

_config = ConfigManager().config
_engine: Engine = get_engine(_config.database.url)
init_db(_engine)
_session_factory = get_session_factory(_engine)


def get_engine_instance() -> Engine:
    return _engine


def get_config() -> JlilaConfig:
    """The configuration loaded once at import time (shared by every request)."""
    return _config


def get_db() -> Generator[SqlaSession, None, None]:
    db = _session_factory()
    try:
        yield db
    finally:
        db.close()
