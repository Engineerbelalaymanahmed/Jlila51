"""
Jlila51 — Plugin Manager
=============================
Discovers plugins from an external `plugins/` directory -- one that
does NOT have to be part of the installed Python package, it can be
dropped in by anyone -- validates them, and registers the module(s)
they contribute into the shared ModuleLoader registry.

A broken or malicious-looking plugin.py is never allowed to crash the
rest of the framework: import errors, missing PluginBase subclasses,
instantiation failures, and failed validation are all logged and
skipped rather than raised.
"""

from __future__ import annotations

import importlib.util
import inspect
import sys
import threading
from pathlib import Path

from core.logging_manager import get_logger
from core.module_loader import ModuleLoader
from core.plugin_base import PluginBase

_logger = get_logger("plugin_manager")


class PluginManager:
    def __init__(
        self,
        plugins_dir: str | Path = "plugins",
        loader: ModuleLoader | None = None,
    ) -> None:
        self._plugins_dir = Path(plugins_dir)
        self.loader = loader or ModuleLoader()
        self._active: dict[str, PluginBase] = {}
        self.load_all()

    def load_all(self) -> None:
        if not self._plugins_dir.exists():
            return
        for entry in sorted(self._plugins_dir.iterdir()):
            if entry.is_dir() and (entry / "plugin.py").exists():
                self._load_one(entry)

    def _load_one(self, plugin_dir: Path) -> None:
        plugin_file = plugin_dir / "plugin.py"
        module_name = f"jlila51_plugin_{plugin_dir.name}"

        try:
            spec = importlib.util.spec_from_file_location(module_name, plugin_file)
            if spec is None or spec.loader is None:
                raise ImportError(f"Could not build an import spec for {plugin_file}")
            plugin_module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = plugin_module
            spec.loader.exec_module(plugin_module)
        except Exception as exc:  # noqa: BLE001 - a broken plugin must not crash the framework
            _logger.warning(f"Failed to import plugin '{plugin_dir.name}': {exc}")
            return

        plugin_cls = self._find_plugin_class(plugin_module)
        if plugin_cls is None:
            _logger.warning(f"No PluginBase subclass found in {plugin_dir.name}/plugin.py")
            return

        try:
            plugin = plugin_cls()
        except Exception as exc:  # noqa: BLE001 - same rationale as above
            _logger.warning(f"Failed to instantiate plugin '{plugin_dir.name}': {exc}")
            return

        ok, reason = plugin.validate(self.loader)
        if not ok:
            _logger.warning(f"Plugin '{plugin.metadata.name}' failed validation: {reason}")
            return

        plugin.register(self.loader)
        self._active[plugin.metadata.name] = plugin
        _logger.info(f"Registered plugin '{plugin.metadata.name}' v{plugin.metadata.version}")

    @staticmethod
    def _find_plugin_class(plugin_module) -> type[PluginBase] | None:
        for _, obj in inspect.getmembers(plugin_module, inspect.isclass):
            if obj is PluginBase or not issubclass(obj, PluginBase):
                continue
            if obj.__module__ != plugin_module.__name__:
                continue
            return obj
        return None

    def list_active(self) -> list[PluginBase]:
        return list(self._active.values())

    def unload(self, name: str) -> bool:
        plugin = self._active.pop(name, None)
        if plugin is None:
            return False
        plugin.unregister(self.loader)
        plugin.cleanup()
        return True


_DEFAULT_MANAGER: PluginManager | None = None
_DEFAULT_MANAGER_LOCK = threading.Lock()


def get_plugin_manager() -> PluginManager:
    """
    Return the process-wide PluginManager, creating it on first use.

    Every CLI/GUI/API call site used to build its own `PluginManager()`, and
    each construction re-executes every `plugins/*/plugin.py` through
    importlib -- once per HTTP request on the API, and twice per module-list
    refresh in the GUI. A single cached instance keeps plugin state and skips
    that repeated import. Tests and tools that need isolation still construct
    `PluginManager(...)` directly.
    """
    global _DEFAULT_MANAGER
    if _DEFAULT_MANAGER is not None:
        return _DEFAULT_MANAGER
    with _DEFAULT_MANAGER_LOCK:
        if _DEFAULT_MANAGER is None:
            _DEFAULT_MANAGER = PluginManager()
        return _DEFAULT_MANAGER


def reset_plugin_manager() -> None:
    """Forget the cached manager, so the next `get_plugin_manager()` reloads plugins."""
    global _DEFAULT_MANAGER
    with _DEFAULT_MANAGER_LOCK:
        _DEFAULT_MANAGER = None
