"""Browse saved scan sessions and generate HTML/Markdown/PDF reports from them."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.config import ConfigManager
from database.engine import get_engine, get_session_factory, init_db
from database.repository import SessionRepository
from reports.generator import render_html, render_markdown, render_pdf


class HistoryPage(QWidget):
    def __init__(self, notify=None) -> None:
        super().__init__()
        self._notify = notify
        self._session_ids: list[str] = []

        layout = QVBoxLayout(self)

        title = QLabel("Scan History")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Session", "Target", "Created", "Modules"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, 1)

        action_row = QHBoxLayout()
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setObjectName("secondaryButton")
        self.refresh_button.clicked.connect(self.load_sessions)
        self.format_combo = QComboBox()
        self.format_combo.addItems(["html", "md", "pdf"])
        self.report_button = QPushButton("Generate Report")
        self.report_button.clicked.connect(self.generate_report)
        action_row.addWidget(self.refresh_button)
        action_row.addStretch()
        action_row.addWidget(QLabel("Format:"))
        action_row.addWidget(self.format_combo)
        action_row.addWidget(self.report_button)
        layout.addLayout(action_row)

        self.load_sessions()

    def load_sessions(self) -> None:
        config = ConfigManager().config
        engine = get_engine(config.database.url)
        init_db(engine)
        db = get_session_factory(engine)()
        try:
            records = SessionRepository(db).list_recent(limit=50)
            # Extract everything needed while the session is still open --
            # `record.results` is a lazy relationship and would raise
            # DetachedInstanceError if touched after db.close().
            rows = [
                (record.session_uuid, record.target, record.created_at, len(record.results))
                for record in records
            ]
        finally:
            db.close()

        self._session_ids = [row[0] for row in rows]
        self.table.setRowCount(len(rows))
        for row_index, (session_uuid, target, created_at, module_count) in enumerate(rows):
            self.table.setItem(row_index, 0, QTableWidgetItem(session_uuid[:8]))
            self.table.setItem(row_index, 1, QTableWidgetItem(target))
            self.table.setItem(
                row_index, 2, QTableWidgetItem(created_at.isoformat(timespec="seconds"))
            )
            self.table.setItem(row_index, 3, QTableWidgetItem(str(module_count)))

    def generate_report(self) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._session_ids):
            if self._notify:
                self._notify("Select a session first.", "warning")
            return

        session_uuid = self._session_ids[row]
        config = ConfigManager().config
        engine = get_engine(config.database.url)
        db = get_session_factory(engine)()
        try:
            session = SessionRepository(db).get_by_uuid(session_uuid)
        finally:
            db.close()

        if session is None:
            if self._notify:
                self._notify("Session no longer exists.", "error")
            return

        fmt = self.format_combo.currentText()
        output_dir = Path("generated_reports")
        output_dir.mkdir(parents=True, exist_ok=True)
        out_path = output_dir / f"{session_uuid[:8]}.{fmt}"

        if fmt == "pdf":
            out_path.write_bytes(render_pdf(session))
        elif fmt == "md":
            out_path.write_text(render_markdown(session), encoding="utf-8")
        else:
            out_path.write_text(render_html(session), encoding="utf-8")

        if self._notify:
            self._notify(f"Report written to {out_path}", "success")
