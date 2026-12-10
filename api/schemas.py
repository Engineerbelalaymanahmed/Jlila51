"""
Jlila51 API — Shared Schemas
=================================
Pydantic response/request models shared across more than one router.
Router-specific schemas (ScanRequest, SessionDetail, etc.) live in
their own router modules instead of here, to avoid one giant schema
file no one wants to scroll through.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ModuleInfo(BaseModel):
    name: str
    category: str
    version: str
    description: str


class ModuleRunRequest(BaseModel):
    target: str
    options: dict[str, Any] = {}


class ModuleResultResponse(BaseModel):
    module: str
    target: str
    success: bool
    data: dict[str, Any]
    findings: list[dict[str, Any]]
    errors: list[str]
    started_at: str
    finished_at: str | None
    duration_seconds: float | None
