"""
Jlila51 — Target Policy
============================
A best-effort guard for work the framework initiates on a caller's behalf.

The CLI and the desktop GUI are driven by a person sitting in front of the
tool. The REST API is not: whoever holds an API key can ask the server to make
outbound requests, which turns an exposed instance into an SSRF pivot
(``http://127.0.0.1:...``, cloud metadata at ``169.254.169.254``, internal
RFC 1918 ranges). `check_target_allowed` refuses targets that resolve to
loopback, private, link-local, reserved or multicast addresses unless the
operator opts in with ``api.allow_private_targets: true``.

This is a speed bump, not a sandbox. It resolves the host once and the module
resolves it again, so a DNS-rebinding attack can still race it, and redirects
are not inspected. It raises the cost of the obvious attacks and it is
documented as a limitation in SECURITY.md rather than presented as a
guarantee.
"""

from __future__ import annotations

import ipaddress
import socket

from core.exceptions import TargetAuthorizationError
from utils.validators import normalize_host_from_url

# Cloud metadata services live on link-local addresses, but list the well-known
# ones explicitly so the reason for the block is obvious in the error message.
_METADATA_ADDRESSES = frozenset({"169.254.169.254", "fd00:ec2::254", "100.100.100.200"})


def _is_restricted(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        address.is_loopback
        or address.is_private
        or address.is_link_local
        or address.is_reserved
        or address.is_multicast
        or address.is_unspecified
        or str(address) in _METADATA_ADDRESSES
    )


def check_target_allowed(target: str, *, allow_private: bool = False) -> None:
    """
    Raise TargetAuthorizationError if `target` must not be fetched by the API.

    Unresolvable hosts are allowed through on purpose: the module itself then
    reports "could not resolve host", which is the useful error for the caller.
    """
    if allow_private:
        return

    host = normalize_host_from_url(target)
    try:
        resolved = {str(info[4][0]) for info in socket.getaddrinfo(host, None)}
    except (socket.gaierror, UnicodeError):
        return

    for raw_address in resolved:
        try:
            address = ipaddress.ip_address(raw_address.split("%", 1)[0])
        except ValueError:
            continue
        if _is_restricted(address):
            raise TargetAuthorizationError(
                f"Target {host!r} resolves to the restricted address {address}. "
                "The API refuses loopback, private, link-local and reserved "
                "targets unless api.allow_private_targets is enabled.",
                details={"host": host, "address": str(address)},
            )
