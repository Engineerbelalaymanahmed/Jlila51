"""
Jlila51 — Task Manager
===========================
Runs multiple module executions concurrently and tracks each task's
status, so callers (the `batch-scan` CLI command today; a future
GUI/API task queue tomorrow) don't need to hand-roll their own
concurrency or bookkeeping.

Thread-pool based rather than asyncio: every module in this framework
so far is I/O-bound (network calls), not CPU-bound, so threads give
the same real-world speedup with none of the "rewrite every module as
async" cost. See docs/ARCHITECTURE.md.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import enum
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

from core.module_base import ModuleBase, ModuleResult
from utils.time_utils import utcnow


class TaskStatus(enum.StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


@dataclasses.dataclass
class Task:
    task_id: str
    module_name: str
    target: str
    status: TaskStatus = TaskStatus.PENDING
    result: ModuleResult | None = None
    submitted_at: dt.datetime = dataclasses.field(default_factory=utcnow)


class TaskManager:
    """Submits module runs to a thread pool and tracks their lifecycle."""

    def __init__(self, max_workers: int = 10) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._tasks: dict[str, Task] = {}
        self._futures: dict[str, Future] = {}

    def submit(self, module: ModuleBase, target: str, **options: Any) -> str:
        task_id = str(uuid.uuid4())
        task = Task(task_id=task_id, module_name=module.name, target=target)
        self._tasks[task_id] = task

        def _run() -> ModuleResult:
            task.status = TaskStatus.RUNNING
            result = module.execute(target, **options)
            task.status = TaskStatus.DONE if result.success else TaskStatus.FAILED
            task.result = result
            return result

        self._futures[task_id] = self._executor.submit(_run)
        return task_id

    def wait_for(self, task_id: str, timeout: float | None = None) -> ModuleResult:
        return self._futures[task_id].result(timeout=timeout)

    def wait_all(self, timeout: float | None = None) -> list[ModuleResult]:
        return [future.result(timeout=timeout) for future in self._futures.values()]

    def status(self, task_id: str) -> TaskStatus:
        return self._tasks[task_id].status

    def get_task(self, task_id: str) -> Task | None:
        return self._tasks.get(task_id)

    def shutdown(self, wait: bool = True) -> None:
        self._executor.shutdown(wait=wait)
