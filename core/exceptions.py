"""
Jlila51 — Core Exceptions
=============================
Defines the exception hierarchy used across the entire framework. All
custom exceptions inherit from JlilaError so callers can catch
framework-specific errors distinctly from unrelated Python exceptions.
"""

from __future__ import annotations


class JlilaError(Exception):
    """Base exception for all Jlila51 framework errors."""

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def __str__(self) -> str:
        if self.details:
            return f"{self.message} | details={self.details}"
        return self.message


class ConfigurationError(JlilaError):
    """Raised when configuration loading or validation fails."""


class ModuleError(JlilaError):
    """Raised when a module fails to execute correctly."""


class ModuleLoadError(JlilaError):
    """Raised when a requested module cannot be located or imported by the loader."""


class ValidationError(JlilaError):
    """Raised when input validation fails (e.g. an invalid target)."""


class TargetAuthorizationError(JlilaError):
    """
    Raised when a target fails an authorization safety check.

    Jlila51 modules are designed for use only against systems the
    operator owns or is explicitly authorized to test. This exception
    exists so calling code has a structured way to enforce that policy.
    """


class SessionError(JlilaError):
    """Raised for session lifecycle problems (create/close/state)."""
