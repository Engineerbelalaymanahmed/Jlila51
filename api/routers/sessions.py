"""Scan execution and session history endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session as SqlaSession

from api.dependencies import get_config, get_db
from api.metrics import SCANS_TOTAL
from api.schemas import ModuleResultResponse
from api.security import require_api_key
from core.session import SessionManager
from database.repository import SessionRepository
from modules.dns_lookup.module import DnsLookupModule
from modules.http_headers.module import HttpHeadersModule
from modules.ssl_checker.module import SslCheckerModule
from utils.target_policy import check_target_allowed

router = APIRouter(tags=["sessions"], dependencies=[Depends(require_api_key)])


class ScanRequest(BaseModel):
    target: str
    timeout: float = 6.0


class ScanResponse(BaseModel):
    session_id: str
    target: str
    modules_run: int
    successful: int
    failed: int


class SessionSummary(BaseModel):
    session_id: str
    target: str
    created_at: str
    modules_run: int


class SessionListResponse(BaseModel):
    items: list[SessionSummary]
    total: int
    limit: int
    offset: int


class SessionDetail(BaseModel):
    session_id: str
    target: str
    created_at: str
    results: list[ModuleResultResponse]


@router.post("/scan", response_model=ScanResponse)
def create_scan(payload: ScanRequest, db: SqlaSession = Depends(get_db)) -> ScanResponse:
    """Run DNS + HTTP headers + SSL checks against a target and persist the session."""
    check_target_allowed(payload.target, allow_private=get_config().api.allow_private_targets)
    session = SessionManager().create(target=payload.target)
    pipeline = [DnsLookupModule(), HttpHeadersModule(), SslCheckerModule()]
    for module in pipeline:
        result = module.execute(payload.target, timeout=payload.timeout)
        session.add_result(result)

    SessionRepository(db).save(session)
    SCANS_TOTAL.inc()

    summary = session.summary()
    return ScanResponse(
        session_id=summary["session_id"],
        target=summary["target"],
        modules_run=len(summary["modules_run"]),
        successful=summary["successful"],
        failed=summary["failed"],
    )


@router.get("/sessions", response_model=SessionListResponse)
def list_sessions(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: SqlaSession = Depends(get_db),
) -> SessionListResponse:
    """Paginated list of previously saved sessions, newest first."""
    repo = SessionRepository(db)
    records = repo.list_recent(limit=limit, offset=offset)
    return SessionListResponse(
        items=[
            SessionSummary(
                session_id=r.session_uuid,
                target=r.target,
                created_at=r.created_at.isoformat(timespec="seconds"),
                modules_run=len(r.results),
            )
            for r in records
        ],
        total=repo.count(),
        limit=limit,
        offset=offset,
    )


@router.get("/sessions/{session_id}", response_model=SessionDetail)
def get_session(session_id: str, db: SqlaSession = Depends(get_db)) -> SessionDetail:
    """Full detail (every module result) for one saved session."""
    session = SessionRepository(db).get_by_uuid_prefix(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"No session found matching '{session_id}'")

    return SessionDetail(
        session_id=session.session_id,
        target=session.target,
        created_at=session.created_at.isoformat(timespec="seconds"),
        results=[ModuleResultResponse(**r.to_dict()) for r in session.results],
    )
