"""Tests for the /api/v1/sessions/{id}/report endpoint."""

from __future__ import annotations


def _create_session(api_client, auth_headers) -> str:
    response = api_client.post("/api/v1/scan", json={"target": "github.com"}, headers=auth_headers)
    return response.json()["session_id"][:8]


def test_generate_markdown_report(api_client, auth_headers):
    session_id = _create_session(api_client, auth_headers)
    response = api_client.get(
        f"/api/v1/sessions/{session_id}/report?format=md", headers=auth_headers
    )
    assert response.status_code == 200
    assert "github.com" in response.text


def test_generate_html_report(api_client, auth_headers):
    session_id = _create_session(api_client, auth_headers)
    response = api_client.get(
        f"/api/v1/sessions/{session_id}/report?format=html", headers=auth_headers
    )
    assert response.status_code == 200
    assert "<html" in response.text.lower()


def test_generate_pdf_report(api_client, auth_headers):
    session_id = _create_session(api_client, auth_headers)
    response = api_client.get(
        f"/api/v1/sessions/{session_id}/report?format=pdf", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")


def test_report_for_unknown_session_returns_404(api_client, auth_headers):
    response = api_client.get(
        "/api/v1/sessions/nonexistent/report?format=html", headers=auth_headers
    )
    assert response.status_code == 404


def test_report_invalid_format_returns_422(api_client, auth_headers):
    session_id = _create_session(api_client, auth_headers)
    response = api_client.get(
        f"/api/v1/sessions/{session_id}/report?format=exe", headers=auth_headers
    )
    assert response.status_code == 422
