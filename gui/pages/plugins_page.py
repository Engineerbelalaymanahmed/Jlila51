"""Plugin Store: shows every plugin discovered under plugins/ and successfully registered."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.plugin_manager import get_plugin_manager


class PluginsPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        title = QLabel("Plugin Store")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        subtitle = QLabel("Plugins are loaded from plugins/ -- no reinstall needed to add one.")
        subtitle.setObjectName("sectionLabel")
        layout.addWidget(subtitle)

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget, 1)

        refresh_button = QPushButton("Refresh")
        refresh_button.setObjectName("secondaryButton")
        refresh_button.clicked.connect(self.refresh)
        layout.addWidget(refresh_button)

        self.refresh()

    def refresh(self) -> None:
        self.list_widget.clear()
        manager = get_plugin_manager()
        plugins = manager.list_active()

        if not plugins:
            self.list_widget.addItem("No plugins loaded. Drop a folder under plugins/ to add one.")
            return

        for plugin in plugins:
            meta = plugin.metadata
            item = QListWidgetItem(f"{meta.name}  v{meta.version}  —  {meta.description}")
            item.setToolTip(f"Author: {meta.author}")
            self.list_widget.addItem(item)
