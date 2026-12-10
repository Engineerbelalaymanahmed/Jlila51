"""
Jlila51 — Target Validators
================================
Shared validation helpers for domains, IP addresses, and URLs. Modules
use these to implement `validate_target` consistently and to keep
input-parsing logic in one place.
"""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlparse

_DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)"
    r"(\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))+$"
)


def is_valid_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def is_valid_domain(value: str) -> bool:
    return bool(_DOMAIN_RE.match(value))


def is_valid_host(value: str) -> bool:
    """Accept either a valid IP address or a valid domain name."""
    return is_valid_ip(value) or is_valid_domain(value)


_HOSTNAME_RE = re.compile(r"^(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))*\.?$")


def is_valid_hostname(value: str) -> bool:
    """
    Accept a dotted *or* single-label hostname.

    `is_valid_domain` deliberately requires a dot because it gates public-DNS
    lookups (WHOIS, DNS, GeoIP). Modules that talk to a host directly -- the
    TLS checker, for example -- also need to work against `localhost` and
    intranet names that never appear in a public zone.
    """
    if not value or len(value) > 253:
        return False
    return bool(_HOSTNAME_RE.match(value))


def is_valid_url(value: str) -> bool:
    try:
        parsed = urlparse(value)
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    except ValueError:
        return False


def normalize_host_from_url(value: str) -> str:
    """Extract the hostname from a URL, or return the value unchanged if it's already a host."""
    if "://" in value:
        return urlparse(value).hostname or value
    return value


def is_valid_host_port(value: str) -> bool:
    """Accept `host` or `host:port` where host is an IP or a hostname."""
    host, separator, port = value.rpartition(":")
    if not separator:
        return is_valid_ip(value) or is_valid_hostname(value)
    return port.isdigit() and (is_valid_ip(host) or is_valid_hostname(host))
