"""Report generation endpoints -- HTML/Markdown/PDF from a saved session."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session as SqlaSession

from api.dependencies import get_db
from api.security import require_api_key
from database.repository import SessionRepository
from reports.generator import render_html, render_markdown, render_pdf

router = APIRouter(prefix="/sessions", tags=["reports"], dependencies=[Depends(require_api_key)])

_MEDIA_TYPES = {"html": "text/html", "md": "text/markdown", "pdf": "application/pdf"}


@router.get("/{session_id}/report")
def get_report(
    session_id: str,
    report_format: str = Query("html", alias="format", pattern="^(html|md|pdf)$"),
    db: SqlaSession = Depends(get_db),
) -> Response:
    """Generate a report (html/md/pdf) for a saved session."""
    session = SessionRepository(db).get_by_uuid_prefix(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"No session found matching '{session_id}'")

    if report_format == "pdf":
        content = render_pdf(session)
    elif report_format == "md":
        content = render_markdown(session).encode("utf-8")
    else:
        content = render_html(session).encode("utf-8")

    return Response(content=content, media_type=_MEDIA_TYPES[report_format])
