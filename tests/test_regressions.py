"""
Regression tests for defects found during the pre-release audit.

Each test names the audit item it locks down (see docs/AUDIT.md). They exist so
these specific failures cannot come back silently: every one of them was
reproduced against the pre-audit code before the fix was written.
"""

from __future__ import annotations

import datetime as dt
import socket
import ssl
import threading
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from core.exceptions import SessionError
from core.module_base import ModuleResult
from core.session import Session
from database.engine import get_engine, get_session_factory, init_db
from database.repository import SessionRepository
from reports.generator import render_html, render_markdown

# ---------------------------------------------------------------------------
# AUD-01 — HTML/PDF report did not escape attacker-controlled values
# ---------------------------------------------------------------------------


def _session_with_payload(title: str, detail: str, target: str = "example.com") -> Session:
    session = Session(target=target)
    result = ModuleResult(module_name="http_headers", target=target, success=True)
    result.findings.append({"title": title, "risk": "medium", "detail": detail})
    result.mark_finished()
    session.add_result(result)
    return session


def test_html_report_escapes_finding_text():
    session = _session_with_payload("<script>alert('xss')</script>", "<img src=x onerror=alert(1)>")
    html = render_html(session)

    assert "<script>alert('xss')</script>" not in html
    assert "&lt;script&gt;alert(&#39;xss&#39;)&lt;/script&gt;" in html
    assert "<img src=x onerror=alert(1)>" not in html


def test_html_report_escapes_the_target_string():
    html = render_html(_session_with_payload("Missing HSTS header", "d", target="<b>host</b>"))
    assert "<b>host</b>" not in html
    assert "&lt;b&gt;host&lt;/b&gt;" in html


def test_markdown_report_is_not_escaped():
    # Markdown is not rendered as HTML by this project, so escaping would only
    # make the raw file harder to read.
    markdown = render_markdown(_session_with_payload("<script>x</script>", "d"))
    assert "<script>x</script>" in markdown


# ---------------------------------------------------------------------------
# AUD-02 — a fresh checkout could not open its SQLite database
# ---------------------------------------------------------------------------


def test_get_engine_creates_the_missing_sqlite_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert not (tmp_path / "cache").exists()

    engine = get_engine("sqlite:///cache/jlila51.db")
    init_db(engine)

    assert (tmp_path / "cache" / "jlila51.db").exists()


def test_get_engine_leaves_memory_databases_alone():
    engine = get_engine("sqlite:///:memory:")
    init_db(engine)  # must not raise


# ---------------------------------------------------------------------------
# AUD-03 — the TLS checker could not inspect a certificate that fails validation
# ---------------------------------------------------------------------------


def _write_test_certificate(directory: Path, *, expired: bool) -> tuple[Path, Path]:
    """Write a throwaway self-signed localhost certificate into ``directory``.

    The key pair is generated per test run and never stored in the repository: a
    public source tree should not carry private keys, not even test ones.
    """
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Jlila51 Test"),
        ]
    )
    now = dt.datetime.now(dt.UTC)
    if expired:
        not_before = now - dt.timedelta(days=800)
        not_after = now - dt.timedelta(days=400)
    else:
        not_before = now - dt.timedelta(days=1)
        not_after = now + dt.timedelta(days=365)

    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )

    cert_file = directory / "test_cert.pem"
    key_file = directory / "test_key.pem"
    cert_file.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    return cert_file, key_file


@pytest.fixture
def tls_server(tmp_path: Path) -> Iterator[Callable[..., int]]:
    """Start local TLS servers on demand; yields a factory that returns the port."""
    servers: list[socket.socket] = []

    def _start(*, expired: bool = False) -> int:
        cert_file, key_file = _write_test_certificate(tmp_path, expired=expired)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(str(cert_file), str(key_file))

        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("127.0.0.1", 0))
        server.listen(5)
        servers.append(server)

        def _accept_loop() -> None:
            while True:
                try:
                    connection, _ = server.accept()
                except OSError:
                    return
                try:
                    wrapped = context.wrap_socket(connection, server_side=True)
                    wrapped.close()
                except (OSError, ssl.SSLError):
                    connection.close()

        threading.Thread(target=_accept_loop, daemon=True).start()
        return int(server.getsockname()[1])

    yield _start
    for server in servers:
        server.close()


def test_ssl_checker_analyses_a_certificate_that_does_not_validate(tls_server):
    from modules.ssl_checker.module import SslCheckerModule

    result = SslCheckerModule().execute("localhost", port=tls_server(), timeout=3)

    assert result.success is True
    assert result.data["verified"] is False
    assert result.data["verification_error"]
    assert result.data["subject"]["commonName"] == "localhost"
    assert "days_remaining" in result.data
    assert any(f["title"] == "Certificate chain does not validate" for f in result.findings)


def test_ssl_checker_accepts_a_single_label_hostname():
    from modules.ssl_checker.module import SslCheckerModule

    module = SslCheckerModule()
    assert module.validate_target("localhost") is True
    assert module.validate_target("https://localhost:8443") is True
    assert module.validate_target("not valid host!!") is False


def test_ssl_checker_reports_expired_certificate(tls_server):
    """An expired certificate must produce the critical finding, not a fetch error."""
    from modules.ssl_checker.module import SslCheckerModule

    result = SslCheckerModule().execute("localhost", port=tls_server(expired=True), timeout=3)

    assert result.success is True
    assert result.data["days_remaining"] < 0
    assert any(f["title"] == "Certificate has expired" for f in result.findings)


# ---------------------------------------------------------------------------
# AUD-04 — timestamps came back from SQLite without a timezone
# ---------------------------------------------------------------------------


def _repo(tmp_path) -> tuple[SessionRepository, object]:
    engine = get_engine(f"sqlite:///{tmp_path}/tz.db")
    init_db(engine)
    return SessionRepository(get_session_factory(engine)()), None


def test_reloaded_session_timestamps_stay_timezone_aware(tmp_path):
    repo, db = _repo(tmp_path)
    try:
        original = Session(target="example.com")
        result = ModuleResult(module_name="dns_lookup", target="example.com", success=True)
        result.mark_finished()
        original.add_result(result)
        repo.save(original)

        reloaded = repo.get_by_uuid(original.session_id)
        assert reloaded is not None
        assert reloaded.created_at.tzinfo is not None
        assert reloaded.created_at == original.created_at
        # This subtraction raised TypeError before the fix.
        assert reloaded.created_at - original.created_at == dt.timedelta(0)
        assert reloaded.results[0].duration_seconds is not None
        assert reloaded.results[0].duration_seconds >= 0
    finally:
        db_session = getattr(repo, "_db", None)
        if db_session is not None:
            db_session.close()


# ---------------------------------------------------------------------------
# AUD-05 — session ID prefixes were matched as SQL LIKE patterns
# ---------------------------------------------------------------------------


def test_session_prefix_lookup_treats_wildcards_literally(tmp_path):
    repo, db = _repo(tmp_path)
    try:
        repo.save(Session(target="victim-a.com"))
        repo.save(Session(target="victim-b.com"))

        assert repo.get_by_uuid_prefix("%") is None
        assert repo.get_by_uuid_prefix("_") is None
        assert repo.get_by_uuid_prefix("") is not None  # empty prefix still lists newest
    finally:
        repo._db.close()


# ---------------------------------------------------------------------------
# AUD-06 — a failed commit poisoned the caller's session
# ---------------------------------------------------------------------------


def test_failed_save_leaves_the_session_usable(tmp_path):
    repo, db = _repo(tmp_path)
    try:
        good = Session(target="dup.example")
        repo.save(good)

        with pytest.raises(SessionError):
            repo.save(Session(session_id=good.session_id, target="dup.example"))

        # Before the fix this raised PendingRollbackError instead of counting.
        assert repo.count() == 1
    finally:
        repo._db.close()


# ---------------------------------------------------------------------------
# AUD-07 — invalid port input was silently reported as "closed"
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_ports", [[70000], [0], ["abc"], [-1]])
def test_port_scanner_rejects_invalid_ports(bad_ports):
    from modules.port_scanner.module import PortScannerModule

    result = PortScannerModule().execute("127.0.0.1", ports=bad_ports, timeout=0.1)
    assert result.success is False
    assert result.errors


def test_port_scanner_rejects_an_empty_port_list():
    from modules.port_scanner.module import PortScannerModule

    result = PortScannerModule().execute("127.0.0.1", ports=[], timeout=0.1)
    assert result.success is False


def test_cli_port_parser_rejects_garbage():
    import typer

    from cli.commands.network_cmd import _parse_ports

    with pytest.raises(typer.BadParameter):
        _parse_ports("abc")
    with pytest.raises(typer.BadParameter):
        _parse_ports("70000")
    with pytest.raises(typer.BadParameter):
        _parse_ports("443-80")
    assert _parse_ports("22,80,443") == [22, 80, 443]
    assert _parse_ports("80-82") == [80, 81, 82]


# ---------------------------------------------------------------------------
# AUD-08 — the API would happily fetch loopback / private / metadata addresses
# ---------------------------------------------------------------------------


def test_api_refuses_private_and_loopback_targets(api_client, auth_headers):
    response = api_client.post("/api/v1/scan", json={"target": "127.0.0.1"}, headers=auth_headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == 403

    response = api_client.post(
        "/api/v1/modules/dns_lookup/run",
        json={"target": "169.254.169.254"},
        headers=auth_headers,
    )
    assert response.status_code == 403


def test_api_allows_private_targets_when_the_operator_opts_in(
    api_client, auth_headers, monkeypatch
):
    import api.dependencies as dependencies

    monkeypatch.setattr(dependencies._config.api, "allow_private_targets", True)

    response = api_client.post("/api/v1/scan", json={"target": "127.0.0.1"}, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["target"] == "127.0.0.1"


def test_target_policy_helper_allows_public_names():
    from utils.target_policy import check_target_allowed

    check_target_allowed("8.8.8.8")  # public IP: no raise
    check_target_allowed("this-domain-should-not-exist-jlila51-test.invalid")  # unresolvable


# ---------------------------------------------------------------------------
# AUD-09 — every PluginManager() re-executed every plugin
# ---------------------------------------------------------------------------


def test_plugin_manager_accessor_returns_one_cached_instance(monkeypatch):
    import core.plugin_manager as plugin_manager_module

    monkeypatch.setattr(plugin_manager_module, "_DEFAULT_MANAGER", None)

    first = plugin_manager_module.get_plugin_manager()
    second = plugin_manager_module.get_plugin_manager()
    assert first is second
    assert "hash_calculator" in first.loader

    plugin_manager_module.reset_plugin_manager()
    assert plugin_manager_module.get_plugin_manager() is not first
