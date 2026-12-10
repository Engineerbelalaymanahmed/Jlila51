"""
Jlila51 — Module Loader
============================
Discovers and provides ModuleBase subclasses living under the
`modules/` package. This keeps the CLI, GUI, and API decoupled from
the concrete list of available modules: dropping a new module folder
under `modules/` is enough for it to become available everywhere.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from collections.abc import Iterator

from core.exceptions import ModuleLoadError
from core.logging_manager import get_logger
from core.module_base import ModuleBase

_logger = get_logger("module_loader")


class ModuleLoader:
    """Discovers and provides Jlila51 modules by name or category."""

    def __init__(self, package: str = "modules") -> None:
        self._package = package
        self._registry: dict[str, type[ModuleBase]] = {}
        self._discover()

    def _discover(self) -> None:
        try:
            package = importlib.import_module(self._package)
        except ImportError as exc:
            raise ModuleLoadError(f"Could not import modules package '{self._package}'") from exc

        for _, module_name, is_pkg in pkgutil.iter_modules(
            package.__path__, prefix=f"{self._package}."
        ):
            if not is_pkg:
                continue

            submodule_path = f"{module_name}.module"
            try:
                submodule = importlib.import_module(submodule_path)
            except ImportError:
                _logger.warning(f"Skipping {module_name}: no module.py found")
                continue

            for _, obj in inspect.getmembers(submodule, inspect.isclass):
                if obj is ModuleBase or not issubclass(obj, ModuleBase):
                    continue
                if obj.__module__ != submodule.__name__:
                    continue  # imported symbol, not defined in this submodule
                self._registry[obj.name] = obj
                _logger.debug(f"Registered module '{obj.name}' from {submodule_path}")

    def list_modules(self) -> Iterator[type[ModuleBase]]:
        return iter(self._registry.values())

    def get(self, name: str) -> type[ModuleBase]:
        try:
            return self._registry[name]
        except KeyError as exc:
            raise ModuleLoadError(f"No module registered under name '{name}'") from exc

    def register_module(self, module_cls: type[ModuleBase]) -> None:
        """Register a module class directly -- how the Plugin SDK adds externally-loaded modules."""
        self._registry[module_cls.name] = module_cls
        _logger.debug(f"Registered module '{module_cls.name}' directly")

    def unregister_module(self, name: str) -> bool:
        """Remove a previously registered module by name. Returns True if it was present."""
        return self._registry.pop(name, None) is not None

    def __contains__(self, name: str) -> bool:
        return name in self._registry
