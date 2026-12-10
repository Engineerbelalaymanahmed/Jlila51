"""
Jlila51 GUI — Main Window
==============================
Wires the sidebar, the five pages, the status bar, and the
notification center together. Every page reuses the exact same core
(ModuleLoader/PluginManager/SessionRepository/reports.generator) that
the CLI and REST API already use -- the GUI is a third interface on
one framework, not a separate implementation.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QStackedWidget, QWidget

from core.version import FRAMEWORK_NAME, FRAMEWORK_TAGLINE
from gui.pages.dashboard_page import DashboardPage
from gui.pages.history_page import HistoryPage
from gui.pages.plugins_page import PluginsPage
from gui.pages.scan_page import ScanPage
from gui.pages.settings_page import SettingsPage
from gui.widgets.notification import NotificationCenter
from gui.widgets.sidebar import Sidebar
from gui.widgets.status_bar import JlilaStatusBar

_LOGO_PATH = Path(__file__).resolve().parent / "resources" / "logo.jpg"


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{FRAMEWORK_NAME} \u2014 {FRAMEWORK_TAGLINE}")
        if _LOGO_PATH.exists():
            self.setWindowIcon(QIcon(str(_LOGO_PATH)))
        self.resize(1180, 780)
        self.setMinimumSize(900, 600)

        self.status_bar = JlilaStatusBar()
        self.setStatusBar(self.status_bar)

        self.notification_center = NotificationCenter(self)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.sidebar = Sidebar()
        self.pages = QStackedWidget()

        self.dashboard_page = DashboardPage()
        self.scan_page = ScanPage(notify=self.notify, status_bar=self.status_bar)
        self.history_page = HistoryPage(notify=self.notify)
        self.plugins_page = PluginsPage()
        self.settings_page = SettingsPage(notify=self.notify)

        for page in (
            self.dashboard_page,
            self.scan_page,
            self.history_page,
            self.plugins_page,
            self.settings_page,
        ):
            self.pages.addWidget(page)

        layout.addWidget(self.sidebar)
        layout.addWidget(self.pages, 1)
        self.setCentralWidget(central)

        self.sidebar.navigate.connect(self._on_navigate)

    def _on_navigate(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        if index == 0:
            self.dashboard_page.refresh_stats()
        elif index == 2:
            self.history_page.load_sessions()
        elif index == 3:
            self.plugins_page.refresh()

    def notify(self, message: str, level: str = "info") -> None:
        self.notification_center.notify(message, level)
        self.notification_center.reposition()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt's overridden method name
        super().resizeEvent(event)
        self.notification_center.reposition()
