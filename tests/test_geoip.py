"""
Tests for the GeoIP module.

The free ip-api.com endpoint is not reachable from this project's
sandboxed build/test environment (verified: the host is not in the
network egress allowlist here), so these tests mock the HTTP layer
directly and exercise this module's own parsing and error-handling
logic. Verify live behavior on a machine with normal internet access,
e.g. `jlila51 geoip lookup 8.8.8.8`.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from modules.geoip.module import GeoIpModule


def _fake_response(payload: dict) -> MagicMock:
    response = MagicMock()
    response.json.return_value = payload
    response.raise_for_status = MagicMock()
    return response


_SUCCESS_PAYLOAD = {
    "status": "success",
    "country": "United States",
    "regionName": "Virginia",
    "city": "Ashburn",
    "zip": "20149",
    "lat": 39.03,
    "lon": -77.5,
    "isp": "Example ISP",
    "org": "Example Org",
    "as": "AS0000 Example Network",
    "query": "8.8.8.8",
}


def test_geoip_lookup_parses_successful_response():
    module = GeoIpModule()
    with patch("modules.geoip.module.httpx2.get", return_value=_fake_response(_SUCCESS_PAYLOAD)):
        result = module.execute("8.8.8.8")
    assert result.success is True
    assert result.data["country"] == "United States"
    assert result.data["city"] == "Ashburn"


def test_geoip_lookup_handles_api_level_failure():
    payload = {"status": "fail", "message": "invalid query"}
    module = GeoIpModule()
    with patch("modules.geoip.module.httpx2.get", return_value=_fake_response(payload)):
        result = module.execute("203.0.113.1")
    assert result.success is False
    assert result.errors


def test_geoip_resolves_domain_before_lookup():
    module = GeoIpModule()
    with (
        patch("modules.geoip.module.socket.gethostbyname", return_value="8.8.8.8"),
        patch("modules.geoip.module.httpx2.get", return_value=_fake_response(_SUCCESS_PAYLOAD)),
    ):
        result = module.execute("github.com")
    assert result.success is True
    assert result.data["ip"] == "8.8.8.8"


def test_geoip_rejects_invalid_target():
    module = GeoIpModule()
    assert module.validate_target("not valid host!!") is False


def test_geoip_uses_cache_to_avoid_second_http_call():
    from core.cache_manager import CacheManager

    module = GeoIpModule()
    cache = CacheManager()  # in-memory only
    call_count = {"n": 0}

    def fake_get(*args, **kwargs):
        call_count["n"] += 1
        return _fake_response(_SUCCESS_PAYLOAD)

    with patch("modules.geoip.module.httpx2.get", side_effect=fake_get):
        first = module.execute("8.8.8.8", cache=cache)
        second = module.execute("8.8.8.8", cache=cache)

    assert first.success is True
    assert second.success is True
    assert call_count["n"] == 1


def test_geoip_without_cache_hits_http_every_time():
    module = GeoIpModule()
    call_count = {"n": 0}

    def fake_get(*args, **kwargs):
        call_count["n"] += 1
        return _fake_response(_SUCCESS_PAYLOAD)

    with patch("modules.geoip.module.httpx2.get", side_effect=fake_get):
        module.execute("8.8.8.8")
        module.execute("8.8.8.8")

    assert call_count["n"] == 2
