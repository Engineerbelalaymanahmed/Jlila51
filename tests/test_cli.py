"""End-to-end tests for the Jlila51 CLI using Typer's test runner."""

from __future__ import annotations

import re
from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

from cli.main import app

runner = CliRunner()


def test_version_command():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "Jlila51" in result.stdout


def test_version_flag_reports_the_installed_package_version():
    """--version must print the version from the package metadata, not a copy."""
    from importlib import metadata

    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert metadata.version("jlila51-framework") in result.stdout


def test_modules_command_lists_known_modules():
    result = runner.invoke(app, ["modules"])
    assert result.exit_code == 0
    for expected in (
        "dns_lookup",
        "http_headers",
        "ssl_checker",
        "port_scanner",
        "whois_lookup",
        "geoip",
    ):
        assert expected in result.stdout


def test_dns_lookup_command_json():
    result = runner.invoke(app, ["dns", "lookup", "github.com", "--json"])
    assert result.exit_code == 0


def test_http_headers_command_json():
    result = runner.invoke(app, ["http", "headers", "github.com", "--json"])
    assert result.exit_code == 0


def test_ssl_check_command_json():
    result = runner.invoke(app, ["ssl", "check", "github.com", "--json"])
    assert result.exit_code == 0


def test_scan_command_runs_full_pipeline():
    result = runner.invoke(app, ["scan", "github.com"])
    assert result.exit_code == 0
    assert "Session" in result.stdout


def test_network_scan_command_smoke():
    # Port 1 on localhost resolves instantly (refused), so this stays fast
    # and needs no external network access.
    result = runner.invoke(app, ["network", "scan", "127.0.0.1", "--ports", "1"])
    assert result.exit_code == 0


def test_whois_command_json_with_mock():
    fake_entry = {"registrar": "Example Registrar", "org": "Example Org", "country": "US"}
    with patch("modules.whois_lookup.module.whois_lib.whois", return_value=fake_entry):
        result = runner.invoke(app, ["whois", "lookup", "example.com", "--json"])
    assert result.exit_code == 0


def test_geoip_command_json_with_mock():
    payload = {
        "status": "success",
        "country": "US",
        "regionName": "CA",
        "city": "SF",
        "zip": "",
        "lat": 0,
        "lon": 0,
        "isp": "x",
        "org": "x",
        "as": "x",
        "query": "8.8.8.8",
    }
    response = MagicMock()
    response.json.return_value = payload
    response.raise_for_status = MagicMock()
    with patch("modules.geoip.module.httpx2.get", return_value=response):
        result = runner.invoke(app, ["geoip", "lookup", "8.8.8.8", "--json"])
    assert result.exit_code == 0


def test_scan_command_persists_and_history_shows_it(tmp_path, monkeypatch):
    monkeypatch.setenv("JLILA_DATABASE__URL", f"sqlite:///{tmp_path}/history_test.db")

    scan_result = runner.invoke(app, ["scan", "github.com"])
    assert scan_result.exit_code == 0
    assert "Saved as session" in scan_result.stdout

    history_result = runner.invoke(app, ["history", "list"])
    assert history_result.exit_code == 0
    assert "github.com" in history_result.stdout


def test_scan_no_save_skips_persistence(tmp_path, monkeypatch):
    monkeypatch.setenv("JLILA_DATABASE__URL", f"sqlite:///{tmp_path}/no_save_test.db")

    result = runner.invoke(app, ["scan", "github.com", "--no-save"])
    assert result.exit_code == 0
    assert "Saved as session" not in result.stdout


def test_report_generate_command(tmp_path, monkeypatch):
    monkeypatch.setenv("JLILA_DATABASE__URL", f"sqlite:///{tmp_path}/report_test.db")

    scan_result = runner.invoke(app, ["scan", "github.com"])
    assert scan_result.exit_code == 0

    match = re.search(r"Session ([0-9a-f]{8})", scan_result.stdout)
    assert match
    session_id = match.group(1)

    output_path = tmp_path / "report.md"
    report_result = runner.invoke(
        app, ["report", "generate", session_id, "--format", "md", "--output", str(output_path)]
    )
    assert report_result.exit_code == 0
    assert output_path.exists()
    assert "github.com" in output_path.read_text()


def test_history_show_command(tmp_path, monkeypatch):
    monkeypatch.setenv("JLILA_DATABASE__URL", f"sqlite:///{tmp_path}/history_show_test.db")

    scan_result = runner.invoke(app, ["scan", "github.com"])
    match = re.search(r"Session ([0-9a-f]{8})", scan_result.stdout)
    assert match
    session_id = match.group(1)

    show_result = runner.invoke(app, ["history", "show", session_id])
    assert show_result.exit_code == 0
    assert "github.com" in show_result.stdout


def test_modules_command_includes_plugin_provided_module():
    result = runner.invoke(app, ["modules"])
    assert result.exit_code == 0
    assert "hash_calculator" in result.stdout


def test_plugin_list_command_shows_hash_calculator():
    result = runner.invoke(app, ["plugin", "list"])
    assert result.exit_code == 0
    assert "hash_calculator" in result.stdout


def test_run_command_with_builtin_module():
    result = runner.invoke(app, ["run", "dns_lookup", "github.com", "--json"])
    assert result.exit_code == 0


def test_run_command_with_plugin_provided_module():
    result = runner.invoke(app, ["run", "hash_calculator", "hello world", "--json"])
    assert result.exit_code == 0


def test_run_command_unknown_module():
    result = runner.invoke(app, ["run", "totally_unknown_module", "target"])
    assert result.exit_code == 1


def test_batch_scan_command_runs_multiple_targets_concurrently():
    result = runner.invoke(app, ["batch-scan", "github.com", "pypi.org", "--module", "dns_lookup"])
    assert result.exit_code == 0
    assert "github.com" in result.stdout
    assert "pypi.org" in result.stdout
