"""
Jlila51 — Plugin SDK Base
==============================
The contract every external plugin implements. Unlike ModuleBase
(Phase 1), which covers built-in analysis modules shipped inside the
installed `modules/` package, PluginBase covers third-party extensions
loaded from an external `plugins/` directory at runtime -- no
reinstall of the framework required to add one.

A plugin's job is typically to hand the framework one or more
ModuleBase-derived modules via `register()`, so once registered, a
plugin's modules are indistinguishable from built-in ones to the CLI
(and, in later phases, the GUI/API).
"""

from __future__ import annotations

import abc
import dataclasses

from core.module_loader import ModuleLoader


@dataclasses.dataclass(frozen=True, slots=True)
class PluginMetadata:
    name: str
    version: str
    author: str = "unknown"
    description: str = ""
    dependencies: tuple[str, ...] = ()


class PluginBase(abc.ABC):
    """Abstract base class every Jlila51 plugin must implement."""

    metadata: PluginMetadata

    def validate(self, loader: ModuleLoader) -> tuple[bool, str | None]:
        """
        Return (True, None) if this plugin should be registered, or
        (False, reason) to have PluginManager skip it. Default: confirm
        every declared dependency (a module name) is already present
        in `loader`. Override for custom checks (e.g. a required
        system binary or environment variable).
        """
        for dependency in self.metadata.dependencies:
            if dependency not in loader:
                return False, f"missing dependency: '{dependency}'"
        return True, None

    @abc.abstractmethod
    def register(self, loader: ModuleLoader) -> None:
        """Called once when the plugin is loaded; typically registers modules."""

    def unregister(self, loader: ModuleLoader) -> None:  # noqa: B027 - intentional optional hook
        """Called when the plugin is unloaded. Default: no-op."""

    def cleanup(self) -> None:  # noqa: B027 - intentional optional hook
        """Release any resources (files, connections) the plugin opened. Default: no-op."""
