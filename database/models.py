"""
Jlila51 — Database Models
==============================
SQLAlchemy 2.0-style declarative models mirroring core.session.Session
and core.module_base.ModuleResult, so scan sessions can be persisted
and later reloaded (for the `history` and `report` CLI commands) as
the exact same in-memory shapes used right after a live scan.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import JSON, DateTime, ForeignKey, String, TypeDecorator
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class UTCDateTime(TypeDecorator):
    """
    A `DateTime` that always round-trips as timezone-aware UTC.

    SQLite has no timezone type: a plain ``DateTime(timezone=True)`` column
    stores the value but hands it back naive. The framework stores aware
    datetimes (``utils.time_utils.utcnow()``) and does arithmetic on them
    afterwards, so a reloaded session would raise
    ``TypeError: can't subtract offset-naive and offset-aware datetimes``
    in ``ModuleResult.duration_seconds``. Values are normalised to UTC on
    the way in and re-tagged as UTC on the way out, which also makes
    already-stored naive rows (from earlier versions) read back correctly.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: dt.datetime | None, dialect) -> dt.datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=dt.UTC)
        return value.astimezone(dt.UTC).replace(tzinfo=None)

    def process_result_value(self, value: dt.datetime | None, dialect) -> dt.datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=dt.UTC)
        return value.astimezone(dt.UTC)


class Base(DeclarativeBase):
    pass


class SessionRecord(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_uuid: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    target: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[dt.datetime] = mapped_column(UTCDateTime())
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)

    results: Mapped[list[ModuleResultRecord]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ModuleResultRecord.id",
    )


class ModuleResultRecord(Base):
    __tablename__ = "module_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id"))
    module_name: Mapped[str] = mapped_column(String(100))
    target: Mapped[str] = mapped_column(String(255))
    success: Mapped[bool]
    data_json: Mapped[dict] = mapped_column(JSON, default=dict)
    findings_json: Mapped[list] = mapped_column(JSON, default=list)
    errors_json: Mapped[list] = mapped_column(JSON, default=list)
    started_at: Mapped[dt.datetime] = mapped_column(UTCDateTime())
    finished_at: Mapped[dt.datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    session: Mapped[SessionRecord] = relationship(back_populates="results")


class ApiKeyRecord(Base):
    """
    An API key for the REST API (Phase 5). Only a SHA-256 hash of the key
    is ever stored -- the plaintext key is shown once at creation time
    (via `jlila51 apikey create`) and cannot be retrieved again.
    """

    __tablename__ = "api_keys"

    id: Mapped[int] = mapped_column(primary_key=True)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[dt.datetime] = mapped_column(UTCDateTime())
    last_used_at: Mapped[dt.datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    revoked: Mapped[bool] = mapped_column(default=False)
