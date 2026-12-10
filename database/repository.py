"""
Jlila51 — Session Repository
=================================
Persists core.session.Session objects to the database and reconstructs
them on read, so the exact same in-memory shape (and therefore the
same report generator) works whether the data just came from a live
scan or was loaded back from storage.
"""

from __future__ import annotations

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session as SqlaSession

from core.exceptions import SessionError
from core.module_base import ModuleResult
from core.session import Session as ScanSession
from database.models import ModuleResultRecord, SessionRecord


def _escape_like(value: str) -> str:
    r"""Escape LIKE metacharacters so a user-supplied prefix matches literally."""
    return value.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")


class SessionRepository:
    def __init__(self, db_session: SqlaSession) -> None:
        self._db = db_session

    def save(self, session: ScanSession) -> int:
        record = SessionRecord(
            session_uuid=session.session_id,
            target=session.target,
            created_at=session.created_at,
            metadata_json=session.metadata,
        )
        for result in session.results:
            record.results.append(
                ModuleResultRecord(
                    module_name=result.module_name,
                    target=result.target,
                    success=result.success,
                    data_json=result.data,
                    findings_json=result.findings,
                    errors_json=result.errors,
                    started_at=result.started_at,
                    finished_at=result.finished_at,
                )
            )
        self._db.add(record)
        try:
            self._db.commit()
            self._db.refresh(record)
        except SQLAlchemyError as exc:
            # Roll back so the caller's session is still usable: without this,
            # one failed write (duplicate UUID, disk full, JSON that won't
            # serialise) leaves the session in PendingRollbackError and every
            # later query on it fails too.
            self._db.rollback()
            raise SessionError(
                "Could not save the scan session", details={"error": str(exc)}
            ) from exc
        return record.id

    def get_by_uuid(self, session_uuid: str) -> ScanSession | None:
        record = (
            self._db.query(SessionRecord)
            .filter(SessionRecord.session_uuid == session_uuid)
            .one_or_none()
        )
        return self._to_domain(record) if record else None

    def get_by_uuid_prefix(self, prefix: str) -> ScanSession | None:
        # LIKE metacharacters in the caller's prefix must be treated literally:
        # unescaped, a prefix of "%" matches every session and "_" matches any
        # single character, so `jlila51 history show %` would silently return an
        # unrelated scan.
        pattern = f"{_escape_like(prefix)}%"
        record = (
            self._db.query(SessionRecord)
            .filter(SessionRecord.session_uuid.like(pattern, escape="\\"))
            .order_by(SessionRecord.created_at.desc())
            .first()
        )
        return self._to_domain(record) if record else None

    def list_recent(self, limit: int = 20, offset: int = 0) -> list[SessionRecord]:
        return (
            self._db.query(SessionRecord)
            .order_by(SessionRecord.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def count(self) -> int:
        return self._db.query(SessionRecord).count()

    @staticmethod
    def _to_domain(record: SessionRecord) -> ScanSession:
        session = ScanSession(
            session_id=record.session_uuid,
            created_at=record.created_at,
            target=record.target,
            metadata=record.metadata_json or {},
        )
        for row in record.results:
            result = ModuleResult(
                module_name=row.module_name,
                target=row.target,
                success=row.success,
                data=row.data_json or {},
                findings=row.findings_json or [],
                errors=row.errors_json or [],
                started_at=row.started_at,
                finished_at=row.finished_at,
            )
            session.add_result(result)
        return session
