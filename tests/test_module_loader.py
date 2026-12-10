"""Unit tests for core/module_loader.py."""

from __future__ import annotations

from core.module_loader import ModuleLoader


def test_module_loader_discovers_known_modules():
    loader = ModuleLoader()
    names = {m.name for m in loader.list_modules()}
    assert {"dns_lookup", "http_headers", "ssl_checker"}.issubset(names)


def test_module_loader_get_by_name():
    loader = ModuleLoader()
    module_cls = loader.get("dns_lookup")
    assert module_cls.name == "dns_lookup"


def test_module_loader_contains():
    loader = ModuleLoader()
    assert "ssl_checker" in loader
    assert "nonexistent_module" not in loader


def test_register_module_adds_new_entry():
    from core.module_base import ModuleBase, ModuleResult

    class _AdHocModule(ModuleBase):
        name = "ad_hoc_test_module"

        def validate_target(self, target: str) -> bool:
            return True

        def run(self, target: str, **options) -> ModuleResult:
            return ModuleResult(module_name=self.name, target=target, success=True)

    loader = ModuleLoader()
    loader.register_module(_AdHocModule)
    assert "ad_hoc_test_module" in loader
    assert loader.get("ad_hoc_test_module") is _AdHocModule


def test_unregister_module_removes_entry():
    loader = ModuleLoader()
    assert loader.unregister_module("dns_lookup") is True
    assert "dns_lookup" not in loader
    assert loader.unregister_module("dns_lookup") is False
