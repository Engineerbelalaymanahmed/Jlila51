"""
Jlila51 — WHOIS Lookup Module
==================================
Queries public domain registration data (registrar, creation/expiry
dates, name servers, status) via the `whois` library, which speaks the
WHOIS protocol (RFC 3912) directly to registry servers -- no system
`whois` binary required.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

import whois as whois_lib

from core.module_base import ModuleBase, ModuleResult
from utils.validators import is_valid_domain


def _to_isoformat(value: Any) -> Any:
    """WHOIS responses may hold a datetime, a list of datetimes, or plain text."""
    if isinstance(value, dt.datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [_to_isoformat(item) for item in value]
    return value


def _first(value: Any) -> Any:
    """Registries sometimes report a field (e.g. expiration_date) as a list."""
    if isinstance(value, list):
        return value[0] if value else None
    return value


class WhoisLookupModule(ModuleBase):
    name = "whois_lookup"
    description = "Retrieves public WHOIS registration data for a domain."
    version = "1.0.0"
    category = "osint"

    def validate_target(self, target: str) -> bool:
        return is_valid_domain(target)

    def run(self, target: str, **options: Any) -> ModuleResult:
        result = ModuleResult(module_name=self.name, target=target, success=True)
        timeout = int(options.get("timeout", 10))

        try:
            entry = whois_lib.whois(target, timeout=timeout)
        except Exception as exc:  # noqa: BLE001 - third-party lookups fail in many shapes
            result.success = False
            result.errors.append(f"WHOIS lookup failed: {exc}")
            return result

        fields = {
            "registrar": entry.get("registrar"),
            "creation_date": _to_isoformat(entry.get("creation_date")),
            "expiration_date": _to_isoformat(entry.get("expiration_date")),
            "updated_date": _to_isoformat(entry.get("updated_date")),
            "name_servers": entry.get("name_servers"),
            "status": entry.get("status"),
            "emails": entry.get("emails"),
            "org": entry.get("org"),
            "country": entry.get("country"),
        }

        if not any(fields.values()):
            result.success = False
            result.errors.append(f"No WHOIS data returned for {target} (domain may not exist)")
            return result

        result.data.update(fields)

        expiration = _first(entry.get("expiration_date"))
        if isinstance(expiration, dt.datetime):
            now = dt.datetime.now(expiration.tzinfo or dt.UTC)
            days_remaining = (expiration - now).days
            result.data["days_until_expiration"] = days_remaining
            if days_remaining < 30:
                result.findings.append(
                    {
                        "title": f"Domain registration expires in {days_remaining} days",
                        "risk": "high" if days_remaining < 7 else "medium",
                    }
                )

        return result
