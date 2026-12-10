"""Run any registered module (built-in or plugin) against a target, in the background."""

from __future__ import annotations

import html

from PySide6.QtCore import QThread
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.module_base import ModuleResult
from core.plugin_manager import get_plugin_manager
from gui.theme import RISK_COLORS
from gui.workers import ModuleRunWorker


class ScanPage(QWidget):
    def __init__(self, notify=None, status_bar=None) -> None:
        super().__init__()
        self._notify = notify
        self._status_bar = status_bar
        self._thread: QThread | None = None
        self._worker: ModuleRunWorker | None = None

        layout = QVBoxLayout(self)

        title = QLabel("Run a Module")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        form_row = QHBoxLayout()
        self.module_combo = QComboBox()
        self.target_input = QLineEdit()
        self.target_input.setPlaceholderText("Target, e.g. github.com")
        self.target_input.returnPressed.connect(self.run_module)
        self.run_button = QPushButton("Run")
        self.run_button.clicked.connect(self.run_module)
        form_row.addWidget(self.module_combo)
        form_row.addWidget(self.target_input, 1)
        form_row.addWidget(self.run_button)
        layout.addLayout(form_row)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        console_label = QLabel("Console")
        console_label.setObjectName("sectionLabel")
        layout.addWidget(console_label)
        self.console = QTextEdit()
        self.console.setObjectName("console")
        self.console.setReadOnly(True)
        self.console.setFixedHeight(120)
        layout.addWidget(self.console)

        results_label = QLabel("Findings")
        results_label.setObjectName("sectionLabel")
        layout.addWidget(results_label)
        self.results_view = QTextEdit()
        self.results_view.setReadOnly(True)
        layout.addWidget(self.results_view, 1)

        self.refresh_modules()

    def refresh_modules(self) -> None:
        self.module_combo.clear()
        loader = get_plugin_manager().loader
        for module_cls in loader.list_modules():
            self.module_combo.addItem(module_cls.name)

    def run_module(self) -> None:
        target = self.target_input.text().strip()
        module_name = self.module_combo.currentText()
        if not target or not module_name:
            return

        loader = get_plugin_manager().loader
        if module_name not in loader:
            self.console.append(f"No module registered as '{module_name}'.")
            return

        self.run_button.setEnabled(False)
        self.progress.setVisible(True)
        self.results_view.clear()
        if self._status_bar:
            self._status_bar.task_started()
            self._status_bar.set_status(f"Running {module_name}...")

        module = loader.get(module_name)()
        self._thread = QThread(self)
        self._worker = ModuleRunWorker(module, target)
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.log_message.connect(self.console.append)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.start()

    def _on_finished(self, result: ModuleResult) -> None:
        self.run_button.setEnabled(True)
        self.progress.setVisible(False)
        if self._status_bar:
            self._status_bar.task_finished()

        lines = [
            f"Target: {html.escape(str(result.target))}",
            f"Success: {result.success}",
            "",
        ]
        if result.errors:
            lines.append("Errors:")
            lines.extend(f"  - {html.escape(str(error))}" for error in result.errors)
            lines.append("")
        if result.findings:
            lines.append("Findings:")
            for finding in result.findings:
                risk = finding.get("risk", "info")
                color = RISK_COLORS.get(risk, RISK_COLORS["info"])
                badge = f'<span style="color:{color}">[{risk.upper()}]</span>'
                # Escaped: finding titles and data carry values returned by the
                # scanned host, and this view renders rich text.
                lines.append(f"{badge} {html.escape(str(finding['title']))}")
        else:
            lines.append("No findings.")
        lines.append("")
        lines.append(f"Data: {html.escape(str(result.data))}")
        self.results_view.setHtml("<br>".join(lines))

        if self._notify:
            level = "success" if result.success else "error"
            status = "OK" if result.success else "failed"
            self._notify(f"{result.module_name} finished ({status})", level)

    def _on_failed(self, message: str) -> None:
        self.run_button.setEnabled(True)
        self.progress.setVisible(False)
        if self._status_bar:
            self._status_bar.task_finished()
        self.console.append(f"Error: {message}")
        if self._notify:
            self._notify(f"Module run failed: {message}", "error")
