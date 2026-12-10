"""
Jlila51 GUI — Theme
========================
Colors here are not arbitrary -- they were sampled directly from the
project's own logo (gui/resources/logo.jpg) so the desktop app and the
brand mark always match exactly. See docs/ARCHITECTURE.md for how the
palette was extracted.
"""

from __future__ import annotations

COLORS: dict[str, str] = {
    "bg": "#0A0A0F",
    "bg_panel": "#13131A",
    "bg_input": "#1C1C24",
    "border": "#2A2A33",
    "gold": "#C9A968",
    "gold_bright": "#E0C088",
    "gold_dim": "#8A7245",
    "text": "#F2F2F2",
    "text_dim": "#9A9AA5",
    "success": "#4ADE80",
    "warning": "#FBBF24",
    "danger": "#F87171",
    "critical": "#DC2626",
    "info": "#60A5FA",
}

RISK_COLORS: dict[str, str] = {
    "critical": COLORS["critical"],
    "high": COLORS["danger"],
    "medium": COLORS["warning"],
    "low": COLORS["info"],
    "info": COLORS["text_dim"],
}


def build_stylesheet() -> str:
    c = COLORS
    return f"""
    QMainWindow, QWidget {{
        background-color: {c["bg"]};
        color: {c["text"]};
        font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
        font-size: 13px;
    }}

    QWidget#sidebar {{
        background-color: {c["bg_panel"]};
        border-right: 1px solid {c["border"]};
    }}

    QWidget#sidebar QPushButton {{
        text-align: left;
        padding: 10px 16px;
        border: none;
        border-radius: 6px;
        color: {c["text_dim"]};
        background: transparent;
        font-size: 13px;
        margin: 2px 10px;
    }}

    QWidget#sidebar QPushButton:hover {{
        background-color: {c["bg_input"]};
        color: {c["text"]};
    }}

    QWidget#sidebar QPushButton:checked {{
        background-color: rgba(201, 169, 104, 40);
        color: {c["gold"]};
        font-weight: 600;
    }}

    QLabel#pageTitle {{
        font-size: 21px;
        font-weight: 700;
        color: {c["gold"]};
        padding: 4px 0 12px 0;
    }}

    QLabel#sectionLabel {{
        color: {c["text_dim"]};
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 1px;
        text-transform: uppercase;
    }}

    QFrame#card {{
        background-color: {c["bg_panel"]};
        border: 1px solid {c["border"]};
        border-radius: 10px;
    }}

    QPushButton {{
        background-color: {c["gold"]};
        color: #0A0A0F;
        border: none;
        border-radius: 6px;
        padding: 8px 18px;
        font-weight: 600;
    }}

    QPushButton:hover {{
        background-color: {c["gold_bright"]};
    }}

    QPushButton:disabled {{
        background-color: {c["border"]};
        color: {c["text_dim"]};
    }}

    QPushButton#secondaryButton {{
        background-color: {c["bg_input"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
    }}

    QPushButton#secondaryButton:hover {{
        border-color: {c["gold"]};
        color: {c["gold"]};
    }}

    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
        background-color: {c["bg_input"]};
        border: 1px solid {c["border"]};
        border-radius: 6px;
        padding: 7px;
        color: {c["text"]};
        selection-background-color: {c["gold_dim"]};
    }}

    QLineEdit:focus, QComboBox:focus {{
        border: 1px solid {c["gold"]};
    }}

    QTextEdit, QListWidget, QTableWidget {{
        background-color: {c["bg_input"]};
        border: 1px solid {c["border"]};
        border-radius: 6px;
        color: {c["text"]};
        gridline-color: {c["border"]};
    }}

    QHeaderView::section {{
        background-color: {c["bg_panel"]};
        color: {c["text_dim"]};
        padding: 6px;
        border: none;
        border-bottom: 1px solid {c["border"]};
        font-weight: 600;
    }}

    QProgressBar {{
        border: 1px solid {c["border"]};
        border-radius: 6px;
        text-align: center;
        background-color: {c["bg_input"]};
        color: {c["text"]};
        height: 16px;
    }}

    QProgressBar::chunk {{
        background-color: {c["gold"]};
        border-radius: 5px;
    }}

    QTextEdit#console {{
        font-family: "Consolas", "Monaco", monospace;
        background-color: #050507;
        color: {c["gold_bright"]};
        border: 1px solid {c["border"]};
    }}

    QStatusBar {{
        background-color: {c["bg_panel"]};
        color: {c["text_dim"]};
        border-top: 1px solid {c["border"]};
    }}

    QScrollBar:vertical {{
        background: {c["bg"]};
        width: 10px;
    }}

    QScrollBar::handle:vertical {{
        background: {c["border"]};
        border-radius: 5px;
        min-height: 20px;
    }}

    QScrollBar::handle:vertical:hover {{
        background: {c["gold_dim"]};
    }}
    """
