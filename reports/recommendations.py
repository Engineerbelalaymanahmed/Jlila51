"""
Jlila51 — Recommendation Engine
====================================
Maps a finding (the same dict shape every module already produces) to
a short, actionable recommendation. Matching is pattern-based against
fields already present on findings (`header`, `title`) rather than
tied to any one module's internals, so it keeps working unmodified as
new modules are added in later phases.
"""

from __future__ import annotations

from typing import Any

_HEADER_RECOMMENDATIONS: dict[str, str] = {
    "strict-transport-security": "Enable HSTS so browsers only ever connect over HTTPS.",
    "content-security-policy": (
        "Define a Content-Security-Policy to reduce XSS/data-injection risk."
    ),
    "x-content-type-options": "Set X-Content-Type-Options: nosniff to stop MIME-sniffing attacks.",
    "x-frame-options": "Set X-Frame-Options (or frame-ancestors in CSP) to prevent clickjacking.",
    "referrer-policy": "Set a Referrer-Policy to avoid leaking full URLs to third parties.",
    "permissions-policy": "Define a Permissions-Policy to restrict unneeded browser features.",
}

_RISKY_PORT_RECOMMENDATION = (
    "If this service does not need to be reachable from outside, close it or "
    "restrict access with a firewall, VPN, or IP allowlist."
)

_FALLBACK_RECOMMENDATION = "Review this finding and confirm it matches your intended configuration."


def recommend_for(finding: dict[str, Any]) -> str:
    """Return a short, actionable recommendation string for a finding."""
    header = finding.get("header")
    if header and header in _HEADER_RECOMMENDATIONS:
        return _HEADER_RECOMMENDATIONS[header]

    title = str(finding.get("title", "")).lower()

    if "certificate has expired" in title:
        return "Renew the TLS certificate immediately; browsers will actively block visitors."
    if "certificate expires" in title:
        return "Renew the TLS certificate before it expires to avoid an outage."
    if "domain registration expires" in title:
        return "Renew the domain registration; expired domains can be re-registered by others."
    if title.startswith("port ") and "is open" in title:
        return _RISKY_PORT_RECOMMENDATION
    if "no address records found" in title:
        return "Verify the DNS zone is configured correctly; the domain may be misconfigured."

    return _FALLBACK_RECOMMENDATION
