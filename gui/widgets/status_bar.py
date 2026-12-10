"""Custom status bar: current status text + a live task-queue counter."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QStatusBar, QWidget


class JlilaStatusBar(QStatusBar):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._status_label = QLabel("Ready")
        self.addWidget(self._status_label)

        self._task_label = QLabel("Tasks: 0")
        self.addPermanentWidget(self._task_label)

        self._active_tasks = 0

    def set_status(self, text: str) -> None:
        self._status_label.setText(text)

    def task_started(self) -> None:
        self._active_tasks += 1
        self._task_label.setText(f"Tasks: {self._active_tasks}")

    def task_finished(self) -> None:
        self._active_tasks = max(0, self._active_tasks - 1)
        self._task_label.setText(f"Tasks: {self._active_tasks}")
        if self._active_tasks == 0:
            self.set_status("Ready")
