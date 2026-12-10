"""
Smoke tests for the Jlila51 GUI, run headlessly (QT_QPA_PLATFORM=offscreen,
set in conftest.py) via pytest-qt's `qtbot` fixture -- no real display needed.
"""

from __future__ import annotations

from gui.main_window import MainWindow
from gui.widgets.sidebar import NAV_ITEMS


def test_main_window_creates_without_crashing(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.windowTitle().startswith("Jlila51")


def test_main_window_has_all_five_pages(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.pages.count() == len(NAV_ITEMS)


def test_sidebar_navigation_switches_pages(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)

    window.sidebar.buttons[2].click()
    assert window.pages.currentIndex() == 2
    assert window.pages.currentWidget() is window.history_page


def test_dashboard_shows_registered_module_count(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    value = window.dashboard_page.modules_card._value_label.text()
    assert value.isdigit()
    assert int(value) >= 6  # at least the 6 built-in modules


def test_scan_page_module_combo_is_populated(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    combo = window.scan_page.module_combo
    names = [combo.itemText(i) for i in range(combo.count())]
    assert "dns_lookup" in names
    assert "hash_calculator" in names


def test_notification_center_shows_and_hides(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()  # a child's isVisible() depends on the parent window being shown

    window.notify("test message", "info")
    assert window.notification_center.isVisible()
    assert window.notification_center._layout.count() == 1


def test_scan_page_escapes_finding_html(qtbot):
    """AUD-10: findings come from remote hosts, so the results view must not render raw HTML."""
    from core.module_base import ModuleResult
    from gui.pages.scan_page import ScanPage

    page = ScanPage()
    qtbot.addWidget(page)

    result = ModuleResult(module_name="http_headers", target="<b>host</b>", success=True)
    result.findings.append({"title": "<script>alert(1)</script>", "risk": "medium"})
    page._on_finished(result)

    rendered = page.results_view.toHtml()
    assert "<script>alert(1)</script>" not in rendered
    assert "alert(1)" in page.results_view.toPlainText()
