"""Integration tests for the SSL Certificate Checker module (real TLS handshake)."""

from __future__ import annotations

from modules.ssl_checker.module import SslCheckerModule


def test_ssl_checker_retrieves_certificate():
    module = SslCheckerModule()
    result = module.execute("github.com")
    assert result.success is True
    assert result.data["days_remaining"] > 0
    assert result.data["subject_alt_names"]


def test_ssl_checker_invalid_target():
    module = SslCheckerModule()
    assert module.validate_target("not valid host!!") is False


def test_ssl_checker_unreachable_host_reports_failure():
    module = SslCheckerModule()
    result = module.execute("this-domain-should-not-exist-jlila51-test.invalid", timeout=3)
    assert result.success is False
    assert result.errors
