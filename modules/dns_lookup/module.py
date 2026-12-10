"""
Jlila51 — DNS Lookup Module
================================
Resolves DNS records (A, AAAA, MX, TXT, NS, CNAME, SOA) for a domain,
and performs reverse DNS (PTR) lookups when the target is an IP address.
"""

from __future__ import annotations

from typing import Any

import dns.exception
import dns.resolver
import dns.reversename

from core.module_base import ModuleBase, ModuleResult
from utils.validators import is_valid_domain, is_valid_ip

_RECORD_TYPES = ("A", "AAAA", "MX", "TXT", "NS", "CNAME", "SOA")


class DnsLookupModule(ModuleBase):
    name = "dns_lookup"
    description = "Resolves DNS records for a domain and performs reverse DNS for IPs."
    version = "1.0.0"
    category = "dns"

    def validate_target(self, target: str) -> bool:
        return is_valid_domain(target) or is_valid_ip(target)

    def run(self, target: str, **options: Any) -> ModuleResult:
        result = ModuleResult(module_name=self.name, target=target, success=True)

        if is_valid_ip(target):
            result.data["reverse_dns"] = self._reverse_lookup(target)
            return result

        resolver = dns.resolver.Resolver()
        timeout = float(options.get("timeout", 5.0))
        resolver.timeout = timeout
        resolver.lifetime = timeout

        record_types = options.get("record_types", _RECORD_TYPES)
        records: dict[str, list[str]] = {}

        for record_type in record_types:
            try:
                answer = resolver.resolve(target, record_type)
                records[record_type] = [rdata.to_text() for rdata in answer]
            except dns.resolver.NoAnswer:
                records[record_type] = []
            except dns.resolver.NXDOMAIN:
                result.success = False
                result.errors.append(f"Domain does not exist: {target}")
                return result
            except dns.exception.Timeout:
                result.errors.append(f"Timeout resolving {record_type} for {target}")
            except dns.exception.DNSException as exc:
                result.errors.append(f"{record_type} lookup failed: {exc}")

        result.data["records"] = records

        if not records.get("A") and not records.get("AAAA"):
            result.findings.append(
                {
                    "title": "No address records found",
                    "risk": "info",
                    "detail": (
                        "Domain resolves without A/AAAA records; check for a "
                        "misconfigured or delegation-only zone."
                    ),
                }
            )

        return result

    def _reverse_lookup(self, ip: str) -> list[str]:
        try:
            rev_name = dns.reversename.from_address(ip)
            answer = dns.resolver.resolve(rev_name, "PTR")
            return [rdata.to_text() for rdata in answer]
        except dns.exception.DNSException:
            return []
