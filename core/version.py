"""Jlila51 — Cyber Security Framework: version information."""

from __future__ import annotations

from importlib import metadata

DISTRIBUTION_NAME = "jlila51-framework"

# Only used when the package is run straight from a source tree that was never
# installed, where importlib.metadata has no distribution to read. When the
# package is installed (pip install -e ., pip install ., a wheel), the version
# always comes from the package metadata, so pyproject.toml is the one place
# that has to be bumped.
_SOURCE_TREE_FALLBACK = "0.1.1"


def _resolve_version() -> str:
    try:
        return metadata.version(DISTRIBUTION_NAME)
    except metadata.PackageNotFoundError:
        return _SOURCE_TREE_FALLBACK


__version__ = _resolve_version()
FRAMEWORK_NAME = "Jlila51"
FRAMEWORK_TAGLINE = "Cyber Security Framework"
PHASE = "Phase 5 - Interfaces, Hardening & Release"
