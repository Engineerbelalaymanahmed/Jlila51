"""Navigation sidebar: logo header + page buttons."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QButtonGroup, QLabel, QPushButton, QVBoxLayout, QWidget

from core.version import __version__

_LOGO_PATH = Path(__file__).resolve().parent.parent / "resources" / "logo.jpg"

NAV_ITEMS = ("Dashboard", "Scan", "History", "Plugins", "Settings")


class Sidebar(QWidget):
    """Emits `navigate(index)` whenever the user picks a different page."""

    navigate = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(220)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 24, 0, 16)
        layout.setSpacing(4)

        logo_label = QLabel()
        if _LOGO_PATH.exists():
            pixmap = QPixmap(str(_LOGO_PATH)).scaledToWidth(
                170, Qt.TransformationMode.SmoothTransformation
            )
            logo_label.setPixmap(pixmap)
        else:
            logo_label.setText("Jlila51")
        layout.addWidget(logo_label, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(20)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self.buttons: list[QPushButton] = []
        for index, name in enumerate(NAV_ITEMS):
            button = QPushButton(name)
            button.setCheckable(True)
            button.clicked.connect(lambda _checked=False, i=index: self.navigate.emit(i))
            layout.addWidget(button)
            self._group.addButton(button, index)
            self.buttons.append(button)
        self.buttons[0].setChecked(True)

        layout.addStretch()

        version_label = QLabel(f"v{__version__}")
        version_label.setObjectName("sectionLabel")
        layout.addWidget(version_label, alignment=Qt.AlignmentFlag.AlignCenter)

    def set_active(self, index: int) -> None:
        if 0 <= index < len(self.buttons):
            self.buttons[index].setChecked(True)
