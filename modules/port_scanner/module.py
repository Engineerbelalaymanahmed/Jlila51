"""
Jlila51 — Port Scanner Module
==================================
Performs a TCP-connect scan against a host across a configurable list
of ports (a curated set of common ports by default), reporting which
ports are open and a best-guess service name for each.

This module only performs full TCP handshakes (connect scanning) --
no raw sockets, no SYN/stealth techniques, no packet crafting. It is
the same category of operation as `nmap -sT` and is intended purely
for auditing systems you own or are explicitly authorized to test.
"""

from __future__ import annotations

import socket
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from core.exceptions import ValidationError
from core.module_base import ModuleBase, ModuleResult
from utils.validators import is_valid_host, normalize_host_from_url

COMMON_PORTS: dict[int, str] = {
    21: "ftp",
    22: "ssh",
    23: "telnet",
    25: "smtp",
    53: "dns",
    80: "http",
    110: "pop3",
    111: "rpcbind",
    135: "msrpc",
    139: "netbios-ssn",
    143: "imap",
    443: "https",
    445: "microsoft-ds",
    993: "imaps",
    995: "pop3s",
    1433: "mssql",
    3306: "mysql",
    3389: "rdp",
    5432: "postgresql",
    5900: "vnc",
    6379: "redis",
    8080: "http-proxy",
    8443: "https-alt",
    27017: "mongodb",
}

_RISKY_IF_OPEN = {21, 23, 135, 139, 445, 3389, 5900}
_MAX_CONCURRENCY = 100
_MIN_PORT = 1
_MAX_PORT = 65535


class PortScannerModule(ModuleBase):
    name = "port_scanner"
    description = "TCP-connect scan across common ports; reports open ports and likely service."
    version = "1.0.0"
    category = "network"

    def validate_target(self, target: str) -> bool:
        return is_valid_host(normalize_host_from_url(target))

    def run(self, target: str, **options: Any) -> ModuleResult:
        host = normalize_host_from_url(target)
        result = ModuleResult(module_name=self.name, target=target, success=True)

        try:
            ports = self._normalize_ports(options.get("ports"))
        except ValidationError as exc:
            result.success = False
            result.errors.append(str(exc))
            return result

        timeout = float(options.get("timeout", 1.0))
        max_workers = min(int(options.get("concurrency", 50)), _MAX_CONCURRENCY)

        # Resolve once so a bad hostname fails fast with one clear error
        # instead of failing identically on every single port attempt.
        try:
            ip = socket.gethostbyname(host)
        except socket.gaierror as exc:
            result.success = False
            result.errors.append(f"Could not resolve host: {exc}")
            return result

        result.data["resolved_ip"] = ip
        open_ports: dict[int, str] = {}

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {pool.submit(self._check_port, ip, port, timeout): port for port in ports}
            for future in as_completed(futures):
                port = futures[future]
                if future.result():
                    open_ports[port] = COMMON_PORTS.get(port, self._guess_service(port))

        result.data["ports_scanned"] = len(ports)
        result.data["open_ports"] = dict(sorted(open_ports.items()))

        if open_ports:
            for port in open_ports:
                if port in _RISKY_IF_OPEN:
                    result.findings.append(
                        {
                            "title": f"Port {port} ({open_ports[port]}) is open",
                            "risk": "medium",
                            "detail": "Commonly targeted service; confirm it needs to be exposed.",
                        }
                    )
        else:
            result.findings.append(
                {"title": "No open ports found among scanned ports", "risk": "info"}
            )

        return result

    @staticmethod
    def _normalize_ports(raw: Iterable[Any] | None) -> list[int]:
        """
        Validate the requested port list.

        Without this, a bad port was silently swallowed by the per-port
        ``except OSError`` and reported as "closed", so a typo in a port range
        looked like a clean scan result instead of an error.
        """
        if raw is None:
            return sorted(COMMON_PORTS)

        ports: set[int] = set()
        for item in raw:
            try:
                port = int(item)
            except (TypeError, ValueError) as exc:
                raise ValidationError(f"Invalid port value: {item!r}") from exc
            if not _MIN_PORT <= port <= _MAX_PORT:
                raise ValidationError(f"Port out of range ({_MIN_PORT}-{_MAX_PORT}): {port}")
            ports.add(port)

        if not ports:
            raise ValidationError("No ports to scan")
        return sorted(ports)

    @staticmethod
    def _check_port(ip: str, port: int, timeout: float) -> bool:
        try:
            with socket.create_connection((ip, port), timeout=timeout):
                return True
        except OSError:
            return False

    @staticmethod
    def _guess_service(port: int) -> str:
        try:
            return socket.getservbyport(port)
        except OSError:
            return "unknown"
