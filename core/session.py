"""
Jlila51 — Session Manager
=============================
A Session groups one or more module executions against a target under
a single identifier, so results can later be aggregated into a report
(Phase 3).
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import uuid
from typing import Any

from core.module_base import ModuleResult
from utils.time_utils import utcnow


@dataclasses.dataclass
class Session:
    session_id: str = dataclasses.field(default_factory=lambda: str(uuid.uuid4()))
    created_at: dt.datetime = dataclasses.field(default_factory=utcnow)
    target: str = ""
    results: list[ModuleResult] = dataclasses.field(default_factory=list)
    metadata: dict[str, Any] = dataclasses.field(default_factory=dict)

    def add_result(self, result: ModuleResult) -> None:
        self.results.append(result)

    def summary(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "target": self.target,
            "created_at": self.created_at.isoformat(),
            "modules_run": [r.module_name for r in self.results],
            "successful": sum(1 for r in self.results if r.success),
            "failed": sum(1 for r in self.results if not r.success),
        }


class SessionManager:
    """Creates and tracks Session objects for the lifetime of the process."""

    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}

    def create(self, target: str, **metadata: Any) -> Session:
        session = Session(target=target, metadata=metadata)
        self._sessions[session.session_id] = session
        return session

    def get(self, session_id: str) -> Session | None:
        return self._sessions.get(session_id)

    def all(self) -> list[Session]:
        return list(self._sessions.values())
