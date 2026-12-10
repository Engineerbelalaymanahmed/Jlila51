"""Integration tests for the HTTP Headers module (uses a real HTTP request)."""

from __future__ import annotations

from modules.http_headers.module import HttpHeadersModule


def test_http_headers_fetches_github():
    module = HttpHeadersModule()
    result = module.execute("github.com")
    assert result.success is True
    assert result.data["status_code"] == 200
    assert "headers" in result.data


def test_http_headers_invalid_target():
    module = HttpHeadersModule()
    assert module.validate_target("::::not a url::::") is False


def test_http_headers_unreachable_host_reports_failure():
    module = HttpHeadersModule()
    result = module.execute("this-domain-should-not-exist-jlila51-test.invalid", timeout=3)
    assert result.success is False
    assert result.errors
