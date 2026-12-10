"""
Jlila51 — Database Engine
==============================
Creates the SQLAlchemy engine/session factory used to persist scan
sessions. Defaults to a local SQLite file so the framework works with
zero external setup; point config.database.url at Postgres/MySQL
later without changing any calling code.
"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session as SqlaSession
from sqlalchemy.orm import sessionmaker

from database.models import Base

_DEFAULT_URL = "sqlite:///cache/jlila51.db"


def _ensure_sqlite_parent_dir(url: str) -> None:
    """
    Create the directory a SQLite database file lives in.

    SQLite refuses to create a missing folder ("unable to open database
    file"), and the default `cache/` folder is deliberately not tracked by
    git -- so without this, the very first `jlila51 scan`, `apil key create`
    or API start-up on a fresh clone fails. Paths that SQLAlchemy owns
    (absolute URLs, `:memory:`, `file:` URIs, non-SQLite backends) are left
    untouched.
    """
    if not url.startswith("sqlite"):
        return
    _, separator, raw_path = url.partition("///")
    if not separator:
        return
    file_path = raw_path.split("?", 1)[0]
    if not file_path or file_path == ":memory:" or file_path.startswith("file:"):
        return
    parent = Path(file_path).expanduser().parent
    if str(parent) not in ("", "."):
        parent.mkdir(parents=True, exist_ok=True)


def get_engine(db_url: str | None = None) -> Engine:
    url = db_url or _DEFAULT_URL
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    _ensure_sqlite_parent_dir(url)
    return create_engine(url, future=True, connect_args=connect_args)


def init_db(engine: Engine) -> None:
    """Create all tables if they don't exist yet (Alembic handles real migrations)."""
    Base.metadata.create_all(engine)


def get_session_factory(engine: Engine) -> sessionmaker[SqlaSession]:
    return sessionmaker(bind=engine, expire_on_commit=False, future=True)
