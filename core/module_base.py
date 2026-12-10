"""
Jlila51 — Base Module Interface
====================================
Every scanning/analysis module in Jlila51 implements ModuleBase. This
guarantees a consistent contract across CLI, GUI, and API surfaces:
metadata, input validation, execution, and structured results.
"""

from __future__ import annotations

import abc
import dataclasses
import datetime as dt
import enum
from typing import Any

from core.logging_manager import get_logger
from utils.time_utils import utcnow


class RiskLevel(enum.StrEnum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclasses.dataclass(slots=True)
class ModuleResult:
    """Structured output returned by every module run."""

    module_name: str
    target: str
    success: bool
    data: dict[str, Any] = dataclasses.field(default_factory=dict)
    findings: list[dict[str, Any]] = dataclasses.field(default_factory=list)
    errors: list[str] = dataclasses.field(default_factory=list)
    started_at: dt.datetime = dataclasses.field(default_factory=utcnow)
    finished_at: dt.datetime | None = None

    def mark_finished(self) -> None:
        self.finished_at = utcnow()

    @property
    def duration_seconds(self) -> float | None:
        if self.finished_at is None:
            return None
        return (self.finished_at - self.started_at).total_seconds()

    def to_dict(self) -> dict[str, Any]:
        return {
            "module": self.module_name,
            "target": self.target,
            "success": self.success,
            "data": self.data,
            "findings": self.findings,
            "errors": self.errors,
            "started_at": self.started_at.isoformat(),
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "duration_seconds": self.duration_seconds,
        }


class ModuleBase(abc.ABC):
    """
    Abstract base class every Jlila51 module must implement.

    Subclasses provide metadata via class attributes and implement
    `validate_target` and `run`. The framework (CLI/GUI/API) never
    calls a module's internals directly -- it always goes through
    `execute`, which is what makes modules swappable and safe to load
    dynamically via the plugin system.
    """

    name: str = "unnamed_module"
    description: str = ""
    version: str = "0.1.0"
    category: str = "general"

    def __init__(self) -> None:
        self.logger = get_logger(self.name)

    @abc.abstractmethod
    def validate_target(self, target: str) -> bool:
        """Return True if `target` is a syntactically valid input for this module."""

    @abc.abstractmethod
    def run(self, target: str, **options: Any) -> ModuleResult:
        """Execute the module against `target` and return a ModuleResult."""

    def execute(self, target: str, **options: Any) -> ModuleResult:
        """
        Public entrypoint used by the CLI/GUI/API. Wraps `run` with
        validation and consistent error handling so individual
        modules don't need to repeat this boilerplate, and so a bug
        in one module can never take down the rest of the framework.
        """
        if not self.validate_target(target):
            result = ModuleResult(module_name=self.name, target=target, success=False)
            result.errors.append(f"Invalid target for {self.name}: {target!r}")
            result.mark_finished()
            return result

        try:
            result = self.run(target, **options)
        except Exception as exc:  # noqa: BLE001 - module boundary must not crash the framework
            self.logger.exception(f"Module {self.name} failed against {target}")
            result = ModuleResult(module_name=self.name, target=target, success=False)
            result.errors.append(str(exc))

        result.mark_finished()
        return result
