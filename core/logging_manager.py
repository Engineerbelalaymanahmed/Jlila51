"""
Jlila51 — Logging Manager
=============================
Centralized logging configuration built on top of loguru, providing:
  * Colored console output
  * Rotating file logs
  * Optional structured JSON logs
  * A single get_logger() accessor used across the framework
"""

from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger as _logger

from core.config import LoggingConfig

_CONFIGURED = False


def setup_logging(config: LoggingConfig) -> None:
    """Configure loguru sinks exactly once per process."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    _logger.remove()  # drop the default handler so we control formatting

    _logger.add(
        sys.stderr,
        level=config.level,
        colorize=True,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>"
        ),
    )

    log_dir = Path(config.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    _logger.add(
        log_dir / "jlila51.log",
        level=config.level,
        rotation=config.rotation,
        retention=config.retention,
        encoding="utf-8",
    )

    if config.json_logs:
        _logger.add(
            log_dir / "jlila51.json.log",
            level=config.level,
            rotation=config.rotation,
            retention=config.retention,
            serialize=True,
        )

    _CONFIGURED = True


def get_logger(name: str):
    """Return a loguru logger bound with a module name for context."""
    return _logger.bind(module=name)
