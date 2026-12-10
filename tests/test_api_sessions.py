"""Tests for the /api/v1/scan and /api/v1/sessions endpoints."""

from __future__ import annotations


def test_create_scan(api_client, auth_headers):
    response = api_client.post("/api/v1/scan", json={"target": "github.com"}, headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["target"] == "github.com"
    assert body["modules_run"] == 3


def test_list_sessions_after_scan(api_client, auth_headers):
    api_client.post("/api/v1/scan", json={"target": "github.com"}, headers=auth_headers)
    response = api_client.get("/api/v1/sessions", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 1
    assert body["items"][0]["target"] == "github.com"


def test_get_session_detail(api_client, auth_headers):
    scan_response = api_client.post(
        "/api/v1/scan", json={"target": "github.com"}, headers=auth_headers
    )
    session_id = scan_response.json()["session_id"]

    response = api_client.get(f"/api/v1/sessions/{session_id[:8]}", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["target"] == "github.com"
    assert len(body["results"]) == 3


def test_get_unknown_session_returns_404(api_client, auth_headers):
    response = api_client.get("/api/v1/sessions/nonexistent", headers=auth_headers)
    assert response.status_code == 404


def test_sessions_pagination(api_client, auth_headers):
    for _ in range(3):
        api_client.post("/api/v1/scan", json={"target": "github.com"}, headers=auth_headers)

    response = api_client.get("/api/v1/sessions?limit=2&offset=0", headers=auth_headers)
    body = response.json()
    assert len(body["items"]) == 2
    assert body["total"] >= 3
    assert body["limit"] == 2
    assert body["offset"] == 0
