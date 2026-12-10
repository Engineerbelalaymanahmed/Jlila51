"""Settings: current configuration at a glance, plus quick access to key folders."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from core.config import ConfigManager


class SettingsPage(QWidget):
    def __init__(self, notify=None) -> None:
        super().__init__()
        self._notify = notify
        layout = QVBoxLayout(self)

        title = QLabel("Settings")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        config = ConfigManager().config

        self._add_row(layout, "Environment", config.environment)
        self._add_row(layout, "Log level", config.logging.level)
        self._add_row(layout, "Database URL", config.database.url)
        self._add_row(layout, "Network timeout (s)", str(config.network.timeout_seconds))
        self._add_row(layout, "API rate limit (per minute)", str(config.api.rate_limit_per_minute))

        layout.addSpacing(16)
        note = QLabel(
            "Edit config/config.yaml (or JLILA_* environment variables) to change these, "
            "then restart. API keys are managed via `jlila51 apikey`, not from here."
        )
        note.setWordWrap(True)
        note.setObjectName("sectionLabel")
        layout.addWidget(note)

        layout.addSpacing(16)
        shortcuts_row = QHBoxLayout()
        open_logs_btn = QPushButton("Open Logs Folder")
        open_logs_btn.setObjectName("secondaryButton")
        open_logs_btn.clicked.connect(lambda: self._reveal(Path("logs")))
        open_reports_btn = QPushButton("Open Reports Folder")
        open_reports_btn.setObjectName("secondaryButton")
        open_reports_btn.clicked.connect(lambda: self._reveal(Path("generated_reports")))
        shortcuts_row.addWidget(open_logs_btn)
        shortcuts_row.addWidget(open_reports_btn)
        shortcuts_row.addStretch()
        layout.addLayout(shortcuts_row)

        layout.addStretch()

    def _add_row(self, layout: QVBoxLayout, label: str, value: str) -> None:
        row = QFrame()
        row.setObjectName("card")
        row_layout = QHBoxLayout(row)
        key_label = QLabel(label)
        key_label.setObjectName("sectionLabel")
        row_layout.addWidget(key_label)
        row_layout.addStretch()
        row_layout.addWidget(QLabel(value))
        layout.addWidget(row)

    def _reveal(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)
        if self._notify:
            self._notify(f"{path.resolve()}", "info")
