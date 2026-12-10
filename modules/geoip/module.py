"""
Jlila51 — GeoIP Lookup Module
==================================
Resolves a domain (if needed) to an IP address, then queries a free
GeoIP HTTP API for approximate geographic and network ownership data
(country, region, city, ISP/organization, ASN).

Provider: ip-api.com (free tier, no API key required, rate-limited to
45 requests/minute per source IP). The endpoint is isolated in one
constant rather than buried in logic, so swapping to a paid provider
or an offline database (e.g. MaxMind GeoLite2) in a later phase is a
small, localized change -- see docs/ARCHITECTURE.md.

Caching (Phase 4): pass a `cache=CacheManager(...)` option to avoid
re-querying the same IP within `cache_ttl` seconds (default 3600) --
useful given the provider's rate limit. Caching is opt-in: omit
`cache` and behavior is identical to Phase 2.

HTTP client: httpx2 (the Pydantic-maintained successor to httpx --
see docs/ARCHITECTURE.md for why this project migrated).
"""

from __future__ import annotations

import socket
from typing import Any

import httpx2

from core.cache_manager import CacheManager
from core.module_base import ModuleBase, ModuleResult
from utils.validators import is_valid_domain, is_valid_ip, normalize_host_from_url

_API_URL = "http://ip-api.com/json/{ip}"
_FIELDS = "status,message,country,regionName,city,zip,lat,lon,isp,org,as,query"


class GeoIpModule(ModuleBase):
    name = "geoip"
    description = "Resolves approximate geolocation and network ownership for an IP or domain."
    version = "1.0.0"
    category = "osint"

    def validate_target(self, target: str) -> bool:
        host = normalize_host_from_url(target)
        return is_valid_ip(host) or is_valid_domain(host)

    def run(self, target: str, **options: Any) -> ModuleResult:
        host = normalize_host_from_url(target)
        result = ModuleResult(module_name=self.name, target=target, success=True)

        ip = host
        if not is_valid_ip(host):
            try:
                ip = socket.gethostbyname(host)
            except socket.gaierror as exc:
                result.success = False
                result.errors.append(f"Could not resolve host: {exc}")
                return result

        cache: CacheManager | None = options.get("cache")
        cache_key = f"geoip:{ip}"
        payload = cache.get(cache_key) if cache else None

        if payload is None:
            timeout = float(options.get("timeout", 6.0))
            url = f"{_API_URL.format(ip=ip)}?fields={_FIELDS}"
            try:
                response = httpx2.get(url, timeout=timeout)
                response.raise_for_status()
                payload = response.json()
            except httpx2.HTTPError as exc:
                result.success = False
                result.errors.append(f"GeoIP request failed: {exc}")
                return result

            if cache and payload.get("status") == "success":
                cache.set(cache_key, payload, ttl_seconds=float(options.get("cache_ttl", 3600)))

        if payload.get("status") != "success":
            result.success = False
            result.errors.append(payload.get("message", "GeoIP lookup failed"))
            return result

        result.data.update(
            {
                "ip": payload.get("query", ip),
                "country": payload.get("country"),
                "region": payload.get("regionName"),
                "city": payload.get("city"),
                "postal_code": payload.get("zip"),
                "latitude": payload.get("lat"),
                "longitude": payload.get("lon"),
                "isp": payload.get("isp"),
                "organization": payload.get("org"),
                "asn": payload.get("as"),
            }
        )

        return result
