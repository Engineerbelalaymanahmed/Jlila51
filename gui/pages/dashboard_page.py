"""Dashboard: registered-module/session/plugin counts, and a live system monitor."""

from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget

from core.config import ConfigManager
from core.plugin_manager import get_plugin_manager
from database.engine import get_engine, get_session_factory, init_db
from database.repository import SessionRepository
from gui.widgets.stat_card import StatCard


class DashboardPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        title = QLabel("Dashboard")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        subtitle = QLabel("Jlila51 — Cybersecurity Toolkit. Build \u00b7 Analyze \u00b7 Secure.")
        subtitle.setObjectName("sectionLabel")
        layout.addWidget(subtitle)
        layout.addSpacing(12)

        stats_row = QHBoxLayout()
        self.modules_card = StatCard("Registered Modules")
        self.sessions_card = StatCard("Saved Sessions")
        self.plugins_card = StatCard("Active Plugins")
        for card in (self.modules_card, self.sessions_card, self.plugins_card):
            stats_row.addWidget(card)
        layout.addLayout(stats_row)

        layout.addSpacing(16)
        monitor_label = QLabel("System Monitor")
        monitor_label.setObjectName("sectionLabel")
        layout.addWidget(monitor_label)

        self.cpu_bar = QProgressBar()
        self.cpu_bar.setFormat("CPU  %p%")
        self.mem_bar = QProgressBar()
        self.mem_bar.setFormat("Memory  %p%")
        layout.addWidget(self.cpu_bar)
        layout.addWidget(self.mem_bar)

        layout.addStretch()

        self._monitor_timer = QTimer(self)
        self._monitor_timer.timeout.connect(self.refresh_system_monitor)
        self._monitor_timer.start(2000)

        self.refresh_stats()
        self.refresh_system_monitor()

    def refresh_stats(self) -> None:
        loader = get_plugin_manager().loader
        self.modules_card.set_value(str(len(list(loader.list_modules()))))
        self.plugins_card.set_value(str(len(get_plugin_manager().list_active())))

        try:
            config = ConfigManager().config
            engine = get_engine(config.database.url)
            init_db(engine)
            db = get_session_factory(engine)()
            try:
                self.sessions_card.set_value(str(SessionRepository(db).count()))
            finally:
                db.close()
        except Exception:  # noqa: BLE001 - dashboard must never crash on a DB hiccup
            self.sessions_card.set_value("-")

    def refresh_system_monitor(self) -> None:
        try:
            import psutil

            self.cpu_bar.setValue(int(psutil.cpu_percent()))
            self.mem_bar.setValue(int(psutil.virtual_memory().percent))
        except Exception:  # noqa: BLE001 - psutil hiccups should never crash the dashboard
            # A metrics widget must never take the GUI down with it.
            pass  # nosec B110
