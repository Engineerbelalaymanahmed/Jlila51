"""
Jlila51 GUI — Background Workers
=====================================
Every module in this framework does network I/O, which would freeze
the GUI thread if called directly. These QObject workers are moved
onto a QThread and run there instead; results/log lines/errors come
back to the GUI thread via Qt signals (thread-safe by design).
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Signal

from core.module_base import ModuleBase, ModuleResult


class ModuleRunWorker(QObject):
    """Runs a single module against a single target on a background thread."""

    log_message = Signal(str)
    finished = Signal(object)  # ModuleResult
    failed = Signal(str)

    def __init__(
        self, module: ModuleBase, target: str, options: dict[str, Any] | None = None
    ) -> None:
        super().__init__()
        self._module = module
        self._target = target
        self._options = options or {}

    def run(self) -> None:
        try:
            self.log_message.emit(f"Running {self._module.name} against {self._target}...")
            result: ModuleResult = self._module.execute(self._target, **self._options)
            status = "OK" if result.success else "FAILED"
            self.log_message.emit(f"{self._module.name} finished: {status}")
            for finding in result.findings:
                risk = finding.get("risk", "info").upper()
                self.log_message.emit(f"  ! [{risk}] {finding['title']}")
            self.finished.emit(result)
        except Exception as exc:  # noqa: BLE001 - a worker must report, never crash the GUI thread
            self.failed.emit(str(exc))


class PipelineWorker(QObject):
    """Runs several modules in sequence against one target, emitting progress as it goes."""

    log_message = Signal(str)
    progress = Signal(int, int)  # (completed, total)
    module_done = Signal(object)  # ModuleResult, emitted after each module
    finished = Signal(list)  # list[ModuleResult], emitted once at the end
    failed = Signal(str)

    def __init__(
        self, modules: list[ModuleBase], target: str, options: dict[str, Any] | None = None
    ) -> None:
        super().__init__()
        self._modules = modules
        self._target = target
        self._options = options or {}

    def run(self) -> None:
        results: list[ModuleResult] = []
        total = len(self._modules)
        try:
            for index, module in enumerate(self._modules, start=1):
                self.log_message.emit(f"Running {module.name}...")
                result = module.execute(self._target, **self._options)
                results.append(result)
                self.module_done.emit(result)
                self.progress.emit(index, total)
                status = "OK" if result.success else "FAILED"
                self.log_message.emit(f"{module.name}: {status}")
            self.finished.emit(results)
        except Exception as exc:  # noqa: BLE001 - same rationale as ModuleRunWorker
            self.failed.emit(str(exc))
