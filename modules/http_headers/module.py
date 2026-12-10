"""
Jlila51 — HTTP Headers & Security Headers Analyzer
=======================================================
Fetches HTTP response headers for a target URL and evaluates the
presence/quality of common security headers (HSTS, CSP, X-Frame-Options,
etc.), producing findings with a risk rating for each missing header.

HTTP client: httpx2 (the Pydantic-maintained successor to httpx --
see docs/ARCHITECTURE.md for why this project migrated).
"""

from __future__ import annotations

from typing import Any

import httpx2

from core.module_base import ModuleBase, ModuleResult
from utils.validators import is_valid_host, is_valid_url

_SECURITY_HEADERS: dict[str, dict[str, str]] = {
    "strict-transport-security": {"risk": "medium", "title": "Missing HSTS header"},
    "content-security-policy": {"risk": "medium", "title": "Missing Content-Security-Policy"},
    "x-content-type-options": {"risk": "low", "title": "Missing X-Content-Type-Options"},
    "x-frame-options": {"risk": "medium", "title": "Missing X-Frame-Options (clickjacking risk)"},
    "referrer-policy": {"risk": "low", "title": "Missing Referrer-Policy"},
    "permissions-policy": {"risk": "low", "title": "Missing Permissions-Policy"},
}


class HttpHeadersModule(ModuleBase):
    name = "http_headers"
    description = "Fetches response headers and evaluates common security headers."
    version = "1.0.0"
    category = "http"

    def validate_target(self, target: str) -> bool:
        return is_valid_url(target) or is_valid_host(target)

    def run(self, target: str, **options: Any) -> ModuleResult:
        url = target if target.startswith(("http://", "https://")) else f"https://{target}"
        result = ModuleResult(module_name=self.name, target=target, success=True)

        timeout = float(options.get("timeout", 8.0))
        try:
            response = httpx2.get(
                url,
                timeout=timeout,
                follow_redirects=True,
                headers={"User-Agent": options.get("user_agent", "Jlila51-Framework/0.1")},
            )
        except httpx2.HTTPError as exc:
            result.success = False
            result.errors.append(f"Request failed: {exc}")
            return result

        headers_lower = {key.lower(): value for key, value in response.headers.items()}
        result.data["status_code"] = response.status_code
        result.data["final_url"] = str(response.url)
        result.data["headers"] = dict(response.headers)
        result.data["server"] = headers_lower.get("server", "unknown")

        for header, meta in _SECURITY_HEADERS.items():
            if header not in headers_lower:
                result.findings.append(
                    {"title": meta["title"], "risk": meta["risk"], "header": header}
                )

        return result
