"""Tests for the `jlila51 apikey` CLI commands."""

from __future__ import annotations

from typer.testing import CliRunner

from cli.main import app

runner = CliRunner()


def test_apikey_create_and_list(tmp_path, monkeypatch):
    monkeypatch.setenv("JLILA_DATABASE__URL", f"sqlite:///{tmp_path}/apikey_test.db")

    create_result = runner.invoke(app, ["apikey", "create", "my-test-key"])
    assert create_result.exit_code == 0
    assert "jlila51_" in create_result.stdout

    list_result = runner.invoke(app, ["apikey", "list"])
    assert list_result.exit_code == 0
    assert "my-test-key" in list_result.stdout


def test_apikey_revoke(tmp_path, monkeypatch):
    monkeypatch.setenv("JLILA_DATABASE__URL", f"sqlite:///{tmp_path}/apikey_revoke_test.db")

    runner.invoke(app, ["apikey", "create", "to-revoke"])
    revoke_result = runner.invoke(app, ["apikey", "revoke", "1"])
    assert revoke_result.exit_code == 0
    assert "revoked" in revoke_result.stdout.lower()

    list_result = runner.invoke(app, ["apikey", "list"])
    assert "yes" in list_result.stdout


def test_apikey_revoke_unknown_id(tmp_path, monkeypatch):
    monkeypatch.setenv("JLILA_DATABASE__URL", f"sqlite:///{tmp_path}/apikey_unknown_test.db")

    result = runner.invoke(app, ["apikey", "revoke", "999"])
    assert result.exit_code == 1


def test_apikey_list_empty(tmp_path, monkeypatch):
    monkeypatch.setenv("JLILA_DATABASE__URL", f"sqlite:///{tmp_path}/apikey_empty_test.db")

    result = runner.invoke(app, ["apikey", "list"])
    assert result.exit_code == 0
    assert "No API keys yet" in result.stdout
