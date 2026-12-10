"""A small toast-notification overlay (the framework's 'Notification Center')."""

from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from gui.theme import COLORS

_LEVEL_COLORS = {
    "info": COLORS["info"],
    "success": COLORS["success"],
    "warning": COLORS["warning"],
    "error": COLORS["danger"],
}


class NotificationCenter(QWidget):
    """Floating toast stack, anchored to the top-right corner of its parent."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("notificationCenter")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(8)
        self.setFixedWidth(280)
        self.hide()

    def notify(self, message: str, level: str = "info", duration_ms: int = 4000) -> None:
        color = _LEVEL_COLORS.get(level, COLORS["info"])
        toast = QLabel(message)
        toast.setWordWrap(True)
        toast.setStyleSheet(
            f"background-color: {COLORS['bg_panel']}; color: {COLORS['text']};"
            f"border-left: 3px solid {color}; border-radius: 6px; padding: 10px 12px;"
        )
        self._layout.addWidget(toast)
        self.show()
        self.raise_()
        QTimer.singleShot(duration_ms, lambda: self._remove(toast))

    def _remove(self, toast: QLabel) -> None:
        self._layout.removeWidget(toast)
        toast.deleteLater()
        if self._layout.count() == 0:
            self.hide()

    def reposition(self) -> None:
        """Call after the parent window resizes to keep the toasts pinned top-right."""
        parent = self.parentWidget()
        if parent is None:
            return
        margin = 20
        self.move(parent.width() - self.width() - margin, margin)
