"""Unit tests for utils/validators.py."""

from __future__ import annotations

from utils.validators import (
    is_valid_domain,
    is_valid_host,
    is_valid_ip,
    is_valid_url,
    normalize_host_from_url,
)


def test_valid_domains():
    assert is_valid_domain("github.com")
    assert is_valid_domain("sub.example.co.uk")


def test_invalid_domains():
    assert not is_valid_domain("not a domain")
    assert not is_valid_domain("-badstart.com")


def test_valid_ips():
    assert is_valid_ip("8.8.8.8")
    assert is_valid_ip("::1")


def test_invalid_ips():
    assert not is_valid_ip("999.999.999.999")


def test_is_valid_host():
    assert is_valid_host("github.com")
    assert is_valid_host("1.1.1.1")
    assert not is_valid_host("not valid!!")


def test_url_validation_and_normalization():
    assert is_valid_url("https://github.com/anthropics")
    assert normalize_host_from_url("https://github.com/anthropics") == "github.com"
    assert normalize_host_from_url("github.com") == "github.com"
