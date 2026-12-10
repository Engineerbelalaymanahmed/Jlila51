"""Tests for the /api/v1/modules endpoints."""

from __future__ import annotations


def test_list_modules(api_client, auth_headers):
    response = api_client.get("/api/v1/modules", headers=auth_headers)
    assert response.status_code == 200
    names = [m["name"] for m in response.json()]
    assert "dns_lookup" in names
    assert "hash_calculator" in names  # plugin-provided module shows up too


def test_run_module(api_client, auth_headers):
    response = api_client.post(
        "/api/v1/modules/dns_lookup/run",
        json={"target": "github.com"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["module"] == "dns_lookup"


def test_run_plugin_provided_module(api_client, auth_headers):
    response = api_client.post(
        "/api/v1/modules/hash_calculator/run",
        json={"target": "hello world"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert "md5" in response.json()["data"]["hashes"]


def test_run_unknown_module_returns_404(api_client, auth_headers):
    response = api_client.post(
        "/api/v1/modules/totally_unknown/run",
        json={"target": "github.com"},
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_run_module_validation_error_on_missing_target(api_client, auth_headers):
    response = api_client.post("/api/v1/modules/dns_lookup/run", json={}, headers=auth_headers)
    assert response.status_code == 422
    assert "error" in response.json()
