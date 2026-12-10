"""Unit tests for core/module_base.py using dummy module implementations."""

from __future__ import annotations

from core.module_base import ModuleBase, ModuleResult


class _DummyModule(ModuleBase):
    name = "dummy"

    def validate_target(self, target: str) -> bool:
        return target == "valid"

    def run(self, target: str, **options) -> ModuleResult:
        result = ModuleResult(module_name=self.name, target=target, success=True)
        result.data["echo"] = target
        return result


class _ExplodingModule(ModuleBase):
    name = "exploding"

    def validate_target(self, target: str) -> bool:
        return True

    def run(self, target: str, **options) -> ModuleResult:
        raise RuntimeError("boom")


def test_execute_rejects_invalid_target():
    result = _DummyModule().execute("invalid")
    assert result.success is False
    assert result.finished_at is not None


def test_execute_runs_valid_target():
    result = _DummyModule().execute("valid")
    assert result.success is True
    assert result.data["echo"] == "valid"


def test_execute_catches_exceptions():
    result = _ExplodingModule().execute("anything")
    assert result.success is False
    assert "boom" in result.errors[0]


def test_result_to_dict_is_json_safe_shape():
    result = _DummyModule().execute("valid")
    payload = result.to_dict()
    assert payload["module"] == "dummy"
    assert payload["success"] is True
    assert isinstance(payload["started_at"], str)
