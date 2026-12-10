"""Health check and Prometheus metrics endpoints (intentionally unauthenticated)."""

from __future__ import annotations

from fastapi import APIRouter, Response
from sqlalchemy import text

from api.dependencies import get_engine_instance
from api.metrics import render_metrics
from core.version import __version__

router = APIRouter(tags=["meta"])


@router.get("/api/v1/health")
def health_check() -> dict:
    """Report API version and database connectivity. Used by load balancers/orchestrators."""
    db_status = "ok"
    try:
        with get_engine_instance().connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - a health check must never itself raise
        db_status = "error"

    return {"status": "ok", "version": __version__, "database": db_status}


@router.get("/metrics")
def metrics() -> Response:
    """Prometheus text-exposition metrics."""
    payload, content_type = render_metrics()
    return Response(content=payload, media_type=content_type)
