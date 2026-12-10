"""Tests for core/task_manager.py."""

from __future__ import annotations

import time
from typing import Any

from core.module_base import ModuleBase, ModuleResult
from core.task_manager import TaskManager, TaskStatus


class _SlowEchoModule(ModuleBase):
    name = "slow_echo"

    def validate_target(self, target: str) -> bool:
        return True

    def run(self, target: str, **options: Any) -> ModuleResult:
        time.sleep(options.get("delay", 0.05))
        result = ModuleResult(module_name=self.name, target=target, success=True)
        result.data["echo"] = target
        return result


def test_submit_and_wait_for_single_task():
    manager = TaskManager(max_workers=2)
    task_id = manager.submit(_SlowEchoModule(), "hello")
    result = manager.wait_for(task_id)
    assert result.success is True
    assert result.data["echo"] == "hello"
    assert manager.status(task_id) == TaskStatus.DONE
    manager.shutdown()


def test_concurrent_tasks_run_faster_than_sequential():
    manager = TaskManager(max_workers=5)
    start = time.monotonic()
    for i in range(5):
        manager.submit(_SlowEchoModule(), str(i), delay=0.2)
    results = manager.wait_all()
    elapsed = time.monotonic() - start
    manager.shutdown()

    assert len(results) == 5
    assert all(r.success for r in results)
    # Sequentially this would take >= 1.0s; concurrently it should be well under that.
    assert elapsed < 0.8


def test_wait_all_preserves_submission_order():
    manager = TaskManager(max_workers=5)
    for i in range(5):
        manager.submit(_SlowEchoModule(), str(i), delay=0.01 * (5 - i))  # reverse completion order
    results = manager.wait_all()
    manager.shutdown()
    assert [r.data["echo"] for r in results] == ["0", "1", "2", "3", "4"]


def test_get_task_returns_none_for_unknown_id():
    manager = TaskManager()
    assert manager.get_task("nonexistent") is None
    manager.shutdown()
