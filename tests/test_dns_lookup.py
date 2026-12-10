"""Integration tests for the DNS Lookup module (uses real DNS resolution)."""

from __future__ import annotations

from modules.dns_lookup.module import DnsLookupModule


def test_dns_lookup_resolves_a_record():
    module = DnsLookupModule()
    result = module.execute("github.com", record_types=["A"])
    assert result.success is True
    assert result.data["records"]["A"]


def test_dns_lookup_rejects_invalid_target():
    module = DnsLookupModule()
    assert module.validate_target("not a domain!!") is False


def test_dns_lookup_nxdomain_is_reported_as_failure():
    module = DnsLookupModule()
    result = module.execute("this-domain-should-not-exist-jlila51-test.invalid")
    assert result.success is False
    assert result.errors


def test_dns_reverse_lookup_for_ip_returns_list():
    module = DnsLookupModule()
    result = module.execute("1.1.1.1")
    assert result.success is True
    assert isinstance(result.data.get("reverse_dns"), list)
