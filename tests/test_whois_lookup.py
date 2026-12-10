"""
Tests for the WHOIS Lookup module.

Live WHOIS queries (RFC 3912, port 43) are not reachable from this
project's sandboxed build/test environment (verified: connections to
WHOIS registry servers are blocked here), so these tests mock the
`whois` library directly and exercise this module's own parsing and
error-handling logic. Verify live behavior on a machine with normal
internet access, e.g. `jlila51 whois lookup github.com`.
"""

from __future__ import annotations

import datetime as dt
from unittest.mock import patch

from modules.whois_lookup.module import WhoisLookupModule


def _fake_entry(**overrides):
    base = {
        "registrar": "Example Registrar, Inc.",
        "creation_date": dt.datetime(2015, 1, 1, tzinfo=dt.UTC),
        "expiration_date": dt.datetime(2099, 1, 1, tzinfo=dt.UTC),
        "updated_date": dt.datetime(2024, 1, 1, tzinfo=dt.UTC),
        "name_servers": ["ns1.example.com", "ns2.example.com"],
        "status": ["clientTransferProhibited"],
        "emails": ["abuse@example.com"],
        "org": "Example Org",
        "country": "US",
    }
    base.update(overrides)
    return base


def test_whois_lookup_parses_successful_response():
    module = WhoisLookupModule()
    with patch("modules.whois_lookup.module.whois_lib.whois", return_value=_fake_entry()):
        result = module.execute("example.com")
    assert result.success is True
    assert result.data["registrar"] == "Example Registrar, Inc."
    assert result.data["days_until_expiration"] > 0


def test_whois_lookup_flags_domain_expiring_soon():
    soon = dt.datetime.now(dt.UTC) + dt.timedelta(days=5)
    module = WhoisLookupModule()
    with patch(
        "modules.whois_lookup.module.whois_lib.whois",
        return_value=_fake_entry(expiration_date=soon),
    ):
        result = module.execute("example.com")
    assert result.success is True
    assert any(f["risk"] == "high" for f in result.findings)


def test_whois_lookup_handles_lookup_exception():
    module = WhoisLookupModule()
    with patch(
        "modules.whois_lookup.module.whois_lib.whois",
        side_effect=TimeoutError("timed out"),
    ):
        result = module.execute("example.com")
    assert result.success is False
    assert result.errors


def test_whois_lookup_handles_empty_response_as_not_found():
    module = WhoisLookupModule()
    with patch("modules.whois_lookup.module.whois_lib.whois", return_value={}):
        result = module.execute("this-domain-should-not-exist-jlila51-test.invalid")
    assert result.success is False


def test_whois_lookup_rejects_invalid_target():
    module = WhoisLookupModule()
    assert module.validate_target("not a domain!!") is False
