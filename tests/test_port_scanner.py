"""
Tests for the Port Scanner module.

These use a throwaway local TCP listener on 127.0.0.1 instead of an
external target, so the test suite is fast, deterministic, and never
depends on network egress policy.
"""

from __future__ import annotations

import socket
import threading

import pytest

from modules.port_scanner.module import PortScannerModule


@pytest.fixture
def open_port():
    """Spin up a throwaway TCP listener on localhost and yield its port."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    server.listen(5)
    port = server.getsockname()[1]

    def _accept_loop() -> None:
        while True:
            try:
                conn, _ = server.accept()
                conn.close()
            except OSError:
                break

    thread = threading.Thread(target=_accept_loop, daemon=True)
    thread.start()
    try:
        yield port
    finally:
        server.close()


def test_port_scanner_detects_open_port(open_port):
    module = PortScannerModule()
    result = module.execute("127.0.0.1", ports=[open_port], timeout=1.0)
    assert result.success is True
    assert open_port in result.data["open_ports"]


def test_port_scanner_detects_closed_port():
    module = PortScannerModule()
    # Port 1 (tcpmux) is essentially never listening on a normal host.
    result = module.execute("127.0.0.1", ports=[1], timeout=1.0)
    assert result.success is True
    assert 1 not in result.data["open_ports"]


def test_port_scanner_flags_risky_open_port(open_port, monkeypatch):
    # Force the throwaway open port to be treated as a "risky" one so we can
    # exercise the findings path without depending on which port the OS handed us.
    import modules.port_scanner.module as port_scanner_module

    monkeypatch.setattr(port_scanner_module, "_RISKY_IF_OPEN", {open_port})
    module = PortScannerModule()
    result = module.execute("127.0.0.1", ports=[open_port], timeout=1.0)
    assert result.findings
    assert result.findings[0]["risk"] == "medium"


def test_port_scanner_invalid_target():
    module = PortScannerModule()
    assert module.validate_target("not a host!!") is False


def test_port_scanner_unresolvable_host_reports_failure():
    module = PortScannerModule()
    result = module.execute("this-domain-should-not-exist-jlila51-test.invalid", ports=[80])
    assert result.success is False
    assert result.errors
