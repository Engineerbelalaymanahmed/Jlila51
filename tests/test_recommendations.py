"""Unit tests for reports/recommendations.py."""

from __future__ import annotations

from reports.recommendations import recommend_for


def test_recommend_for_known_header():
    finding = {
        "title": "Missing HSTS header",
        "risk": "medium",
        "header": "strict-transport-security",
    }
    assert "https" in recommend_for(finding).lower()


def test_recommend_for_expired_certificate():
    finding = {"title": "Certificate has expired", "risk": "critical"}
    assert "renew" in recommend_for(finding).lower()


def test_recommend_for_expiring_certificate():
    finding = {"title": "Certificate expires in under 15 days", "risk": "high"}
    assert "renew" in recommend_for(finding).lower()


def test_recommend_for_expiring_domain():
    finding = {"title": "Domain registration expires in 5 days", "risk": "high"}
    assert "renew" in recommend_for(finding).lower()


def test_recommend_for_open_port():
    finding = {"title": "Port 23 (telnet) is open", "risk": "medium"}
    recommendation = recommend_for(finding).lower()
    assert "firewall" in recommendation or "close" in recommendation


def test_recommend_for_unknown_finding_has_nonempty_fallback():
    finding = {"title": "Some totally new finding type", "risk": "info"}
    assert recommend_for(finding)
