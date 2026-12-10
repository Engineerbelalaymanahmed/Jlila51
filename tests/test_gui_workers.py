"""
Tests for gui/workers.py using a fast, network-free module
(hash_calculator) so these stay quick and deterministic.
"""

from __future__ import annotations

from PySide6.QtCore import QThread

from core.plugin_manager import PluginManager
from gui.workers import ModuleRunWorker, PipelineWorker


def test_module_run_worker_emits_finished_with_correct_result(qtbot):
    loader = PluginManager().loader
    module = loader.get("hash_calculator")()

    thread = QThread()
    worker = ModuleRunWorker(module, "hello world")
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    worker.finished.connect(thread.quit)

    with qtbot.waitSignal(worker.finished, timeout=5000) as blocker:
        thread.start()

    result = blocker.args[0]
    assert result.success is True
    assert "md5" in result.data["hashes"]
    thread.wait(1000)


def test_module_run_worker_emits_log_messages(qtbot):
    loader = PluginManager().loader
    module = loader.get("hash_calculator")()

    thread = QThread()
    worker = ModuleRunWorker(module, "test")
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    worker.finished.connect(thread.quit)

    messages: list[str] = []
    worker.log_message.connect(messages.append)

    with qtbot.waitSignal(worker.finished, timeout=5000):
        thread.start()

    assert any("Running hash_calculator" in m for m in messages)
    thread.wait(1000)


def test_pipeline_worker_reports_progress_for_each_module(qtbot):
    loader = PluginManager().loader
    modules = [loader.get("hash_calculator")(), loader.get("hash_calculator")()]

    thread = QThread()
    worker = PipelineWorker(modules, "hello")
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    worker.finished.connect(thread.quit)

    progress_updates: list[tuple[int, int]] = []
    worker.progress.connect(lambda done, total: progress_updates.append((done, total)))

    with qtbot.waitSignal(worker.finished, timeout=5000) as blocker:
        thread.start()

    results = blocker.args[0]
    assert len(results) == 2
    assert progress_updates == [(1, 2), (2, 2)]
    thread.wait(1000)
