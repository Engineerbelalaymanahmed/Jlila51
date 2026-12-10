"""Tests for API authentication and rate limiting at the HTTP layer."""

from __future__ import annotations

from api.security import RateLimiter


def test_missing_api_key_returns_401(api_client):
    response = api_client.get("/api/v1/modules")
    assert response.status_code == 401


def test_invalid_api_key_returns_401(api_client):
    response = api_client.get("/api/v1/modules", headers={"X-API-Key": "wrong-key"})
    assert response.status_code == 401


def test_valid_api_key_succeeds(api_client, auth_headers):
    response = api_client.get("/api/v1/modules", headers=auth_headers)
    assert response.status_code == 200


def test_error_response_shape(api_client):
    response = api_client.get("/api/v1/modules")
    body = response.json()
    assert "error" in body
    assert body["error"]["code"] == 401


def test_rate_limit_returns_429(api_client, auth_headers, monkeypatch):
    import api.security as security_module

    monkeypatch.setattr(
        security_module, "_rate_limiter", RateLimiter(max_requests=2, window_seconds=60)
    )

    assert api_client.get("/api/v1/modules", headers=auth_headers).status_code == 200
    assert api_client.get("/api/v1/modules", headers=auth_headers).status_code == 200
    response = api_client.get("/api/v1/modules", headers=auth_headers)
    assert response.status_code == 429
    assert "Retry-After" in response.headers


def test_health_and_metrics_are_unauthenticated(api_client):
    assert api_client.get("/api/v1/health").status_code == 200
    assert api_client.get("/metrics").status_code == 200
