"""Tests for core/plugin_manager.py using temporary plugin directories."""

from __future__ import annotations

import textwrap

from core.module_loader import ModuleLoader
from core.plugin_manager import PluginManager

_VALID_PLUGIN_SOURCE = textwrap.dedent(
    """
    from core.module_base import ModuleBase, ModuleResult
    from core.plugin_base import PluginBase, PluginMetadata


    class _TestModule(ModuleBase):
        name = "test_plugin_module"
        description = "A module contributed by a test plugin."
        category = "test"

        def validate_target(self, target):
            return True

        def run(self, target, **options):
            result = ModuleResult(module_name=self.name, target=target, success=True)
            result.data["echo"] = target
            return result


    class _TestPlugin(PluginBase):
        metadata = PluginMetadata(name="test_plugin", version="1.0.0", author="pytest")

        def register(self, loader):
            loader.register_module(_TestModule)

        def unregister(self, loader):
            loader.unregister_module(_TestModule.name)
    """
)

_BROKEN_PLUGIN_SOURCE = "this is not valid python syntax !!!"

_NO_PLUGIN_CLASS_SOURCE = "x = 1  # a plugin.py with no PluginBase subclass at all\n"


def _write_plugin(plugins_root, folder_name: str, source: str) -> None:
    plugin_dir = plugins_root / folder_name
    plugin_dir.mkdir(parents=True)
    (plugin_dir / "plugin.py").write_text(source)


def test_plugin_manager_loads_valid_plugin(tmp_path):
    _write_plugin(tmp_path, "test_plugin", _VALID_PLUGIN_SOURCE)

    manager = PluginManager(plugins_dir=tmp_path, loader=ModuleLoader())
    active = manager.list_active()

    assert len(active) == 1
    assert active[0].metadata.name == "test_plugin"
    assert "test_plugin_module" in manager.loader


def test_plugin_module_is_actually_runnable(tmp_path):
    _write_plugin(tmp_path, "test_plugin", _VALID_PLUGIN_SOURCE)
    manager = PluginManager(plugins_dir=tmp_path, loader=ModuleLoader())

    module_cls = manager.loader.get("test_plugin_module")
    result = module_cls().execute("hello")
    assert result.success is True
    assert result.data["echo"] == "hello"


def test_plugin_manager_skips_broken_plugin_without_crashing(tmp_path):
    _write_plugin(tmp_path, "broken_plugin", _BROKEN_PLUGIN_SOURCE)

    manager = PluginManager(plugins_dir=tmp_path, loader=ModuleLoader())
    assert manager.list_active() == []


def test_plugin_manager_skips_file_with_no_plugin_class(tmp_path):
    _write_plugin(tmp_path, "empty_plugin", _NO_PLUGIN_CLASS_SOURCE)

    manager = PluginManager(plugins_dir=tmp_path, loader=ModuleLoader())
    assert manager.list_active() == []


def test_plugin_manager_handles_missing_plugins_dir(tmp_path):
    manager = PluginManager(plugins_dir=tmp_path / "does_not_exist", loader=ModuleLoader())
    assert manager.list_active() == []


def test_unload_plugin_removes_its_module(tmp_path):
    _write_plugin(tmp_path, "test_plugin", _VALID_PLUGIN_SOURCE)
    manager = PluginManager(plugins_dir=tmp_path, loader=ModuleLoader())

    assert manager.unload("test_plugin") is True
    assert "test_plugin_module" not in manager.loader
    assert manager.unload("test_plugin") is False


def test_plugin_dependency_validation_rejects_missing_dependency(tmp_path):
    source_with_dependency = _VALID_PLUGIN_SOURCE.replace(
        'PluginMetadata(name="test_plugin", version="1.0.0", author="pytest")',
        'PluginMetadata(name="test_plugin", version="1.0.0", author="pytest", '
        'dependencies=("some_missing_module",))',
    )
    _write_plugin(tmp_path, "test_plugin", source_with_dependency)

    manager = PluginManager(plugins_dir=tmp_path, loader=ModuleLoader())
    assert manager.list_active() == []
