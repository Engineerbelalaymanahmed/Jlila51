"""Module listing and generic module-execution endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies import get_config
from api.schemas import ModuleInfo, ModuleResultResponse, ModuleRunRequest
from api.security import require_api_key
from core.plugin_manager import get_plugin_manager
from utils.target_policy import check_target_allowed

router = APIRouter(prefix="/modules", tags=["modules"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=list[ModuleInfo])
def list_modules() -> list[ModuleInfo]:
    """List every module currently registered (built-in + plugins)."""
    loader = get_plugin_manager().loader
    return [
        ModuleInfo(name=m.name, category=m.category, version=m.version, description=m.description)
        for m in loader.list_modules()
    ]


@router.post("/{module_name}/run", response_model=ModuleResultResponse)
def run_module(module_name: str, payload: ModuleRunRequest) -> ModuleResultResponse:
    """Run a registered module (built-in or plugin-provided) by name against a target."""
    loader = get_plugin_manager().loader
    if module_name not in loader:
        raise HTTPException(status_code=404, detail=f"No module registered as '{module_name}'")

    check_target_allowed(payload.target, allow_private=get_config().api.allow_private_targets)
    module = loader.get(module_name)()
    result = module.execute(payload.target, **payload.options)
    return ModuleResultResponse(**result.to_dict())
