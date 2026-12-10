"""
Jlila51 GUI — Entry Point
==============================
Launched via `jlila51 gui`. Creates the QApplication, applies the
brand theme (gui/theme.py), and shows the MainWindow.
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from core.config import ConfigManager
from core.logging_manager import setup_logging
from gui.main_window import MainWindow
from gui.theme import build_stylesheet


def main() -> int:
    config = ConfigManager().config
    setup_logging(config.logging)

    app = QApplication(sys.argv)
    app.setStyleSheet(build_stylesheet())
    app.setApplicationName("Jlila51")

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
