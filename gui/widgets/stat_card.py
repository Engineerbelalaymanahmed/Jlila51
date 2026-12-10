"""A small reusable 'stat' card used on the Dashboard (e.g. 'Modules: 7')."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


class StatCard(QFrame):
    def __init__(self, label: str, value: str = "-") -> None:
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)

        self._value_label = QLabel(value)
        self._value_label.setStyleSheet("font-size: 26px; font-weight: 700; color: #C9A968;")
        layout.addWidget(self._value_label)

        caption = QLabel(label)
        caption.setObjectName("sectionLabel")
        layout.addWidget(caption)

    def set_value(self, value: str) -> None:
        self._value_label.setText(value)
