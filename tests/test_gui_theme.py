"""Tests for gui/theme.py."""

from __future__ import annotations

from gui.theme import COLORS, RISK_COLORS, build_stylesheet


def test_colors_has_expected_keys():
    for key in ("bg", "gold", "text", "success", "danger", "critical"):
        assert key in COLORS
        assert COLORS[key].startswith("#")


def test_risk_colors_cover_every_risk_level():
    for level in ("critical", "high", "medium", "low", "info"):
        assert level in RISK_COLORS


def test_build_stylesheet_returns_nonempty_css_with_colors_applied():
    sheet = build_stylesheet()
    assert "QMainWindow" in sheet
    assert COLORS["gold"] in sheet
    assert COLORS["bg"] in sheet
