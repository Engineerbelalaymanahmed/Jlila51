"""Unit tests for core/config.py."""

from __future__ import annotations

import textwrap

from core.config import ConfigManager


def test_config_loads_defaults_when_file_missing(tmp_path):
    manager = ConfigManager(config_path=tmp_path / "missing.yaml")
    assert manager.config.logging.level == "INFO"
    assert manager.config.network.timeout_seconds == 5.0


def test_config_loads_from_yaml(tmp_path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        textwrap.dedent(
            """
            logging:
              level: DEBUG
            network:
              timeout_seconds: 10
            """
        )
    )
    manager = ConfigManager(config_path=config_file)
    assert manager.config.logging.level == "DEBUG"
    assert manager.config.network.timeout_seconds == 10
