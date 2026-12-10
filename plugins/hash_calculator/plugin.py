"""
Example Plugin: Hash Calculator
====================================
Demonstrates the Jlila51 Plugin SDK end-to-end with real, working code
-- not just an abstract description. This file is loaded dynamically
by PluginManager via importlib (not a normal package import), and
notably does NOT live inside the installed `jlila51-framework`
package at all -- it just sits next to it in `plugins/`.

Both the module (the actual capability) and the plugin wrapper (the
registration glue) live in this one file, which keeps a plugin
self-contained and easy to read top to bottom.
"""

from __future__ import annotations

import hashlib
from typing import Any

from core.module_base import ModuleBase, ModuleResult
from core.module_loader import ModuleLoader
from core.plugin_base import PluginBase, PluginMetadata

_ALGORITHMS = ("md5", "sha1", "sha256", "sha512")


class HashCalculatorModule(ModuleBase):
    name = "hash_calculator"
    description = "Computes MD5/SHA1/SHA256/SHA512 hashes of a text string or a local file."
    version = "1.0.0"
    category = "utility"

    def validate_target(self, target: str) -> bool:
        return bool(target)

    def run(self, target: str, **options: Any) -> ModuleResult:
        result = ModuleResult(module_name=self.name, target=target, success=True)
        is_file = bool(options.get("is_file", False))

        try:
            data = self._read_file(target) if is_file else target.encode("utf-8")
        except OSError as exc:
            result.success = False
            result.errors.append(f"Could not read file: {exc}")
            return result

        result.data["source"] = "file" if is_file else "text"
        result.data["hashes"] = {
            algorithm: hashlib.new(algorithm, data).hexdigest() for algorithm in _ALGORITHMS
        }
        return result

    @staticmethod
    def _read_file(path: str) -> bytes:
        with open(path, "rb") as handle:
            return handle.read()


class HashCalculatorPlugin(PluginBase):
    metadata = PluginMetadata(
        name="hash_calculator",
        version="1.0.0",
        author="Jlila51 Examples",
        description="Adds a hash_calculator module (MD5/SHA1/SHA256/SHA512) via the Plugin SDK.",
    )

    def register(self, loader: ModuleLoader) -> None:
        loader.register_module(HashCalculatorModule)

    def unregister(self, loader: ModuleLoader) -> None:
        loader.unregister_module(HashCalculatorModule.name)
