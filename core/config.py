"""
Jlila51 — Configuration Manager
====================================
Loads, validates, and exposes framework configuration from (in order
of increasing precedence): built-in defaults -> config/config.yaml ->
environment variables prefixed with JLILA_.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field
from pydantic import ValidationError as PydanticValidationError

from core.exceptions import ConfigurationError


class LoggingConfig(BaseModel):
    level: str = Field(default="INFO")
    log_dir: str = Field(default="logs")
    json_logs: bool = Field(default=False)
    rotation: str = Field(default="10 MB")
    retention: str = Field(default="14 days")


class NetworkConfig(BaseModel):
    timeout_seconds: float = Field(default=5.0, gt=0)
    max_concurrent_tasks: int = Field(default=10, gt=0)
    user_agent: str = Field(default="Jlila51-Framework/0.1")


class DatabaseConfig(BaseModel):
    url: str = Field(default="sqlite:///cache/jlila51.db")


class ApiConfig(BaseModel):
    rate_limit_per_minute: int = Field(default=60, gt=0)
    #: Allow API callers to target loopback/RFC 1918/link-local addresses.
    #: Default False: an exposed instance must not become an SSRF pivot.
    allow_private_targets: bool = Field(default=False)


class JlilaConfig(BaseModel):
    environment: str = Field(default="development")
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    network: NetworkConfig = Field(default_factory=NetworkConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    api: ApiConfig = Field(default_factory=ApiConfig)


class ConfigManager:
    """Loads and provides access to framework-wide configuration."""

    _ENV_PREFIX = "JLILA_"

    def __init__(self, config_path: str | Path | None = None) -> None:
        self._config_path = Path(config_path) if config_path else Path("config/config.yaml")
        self._config: JlilaConfig = self._load()

    def _load(self) -> JlilaConfig:
        raw: dict[str, Any] = {}
        if self._config_path.exists():
            try:
                with self._config_path.open("r", encoding="utf-8") as handle:
                    raw = yaml.safe_load(handle) or {}
            except yaml.YAMLError as exc:
                raise ConfigurationError(
                    f"Failed to parse YAML configuration at {self._config_path}",
                    details={"error": str(exc)},
                ) from exc

        raw = self._apply_env_overrides(raw)

        try:
            return JlilaConfig(**raw)
        except PydanticValidationError as exc:
            raise ConfigurationError(
                "Configuration validation failed", details={"errors": exc.errors()}
            ) from exc

    def _apply_env_overrides(self, raw: dict[str, Any]) -> dict[str, Any]:
        # Example: JLILA_LOGGING__LEVEL=DEBUG overrides logging.level
        for key, value in os.environ.items():
            if not key.startswith(self._ENV_PREFIX):
                continue
            path = key[len(self._ENV_PREFIX) :].lower().split("__")
            self._set_nested(raw, path, value)
        return raw

    @staticmethod
    def _set_nested(target: dict[str, Any], path: list[str], value: str) -> None:
        cursor = target
        for part in path[:-1]:
            cursor = cursor.setdefault(part, {})
        cursor[path[-1]] = value

    @property
    def config(self) -> JlilaConfig:
        return self._config

    def reload(self) -> None:
        self._config = self._load()
