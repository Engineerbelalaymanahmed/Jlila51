"""
Jlila51 API — Prometheus Metrics
=====================================
Standard Prometheus text-exposition metrics for the API: request
counts and latencies (labeled by method/path/status), plus a
framework-specific counter for scans actually run through the API.
Scraped at GET /metrics (intentionally unauthenticated, matching how
Prometheus scrapers and health checks are normally deployed).
"""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUEST_COUNT = Counter(
    "jlila51_api_requests_total", "Total API requests", ["method", "path", "status"]
)
REQUEST_DURATION = Histogram(
    "jlila51_api_request_duration_seconds", "API request duration in seconds", ["method", "path"]
)
SCANS_TOTAL = Counter("jlila51_scans_total", "Total scans run via the API")


def record_request_metric(method: str, path: str, status_code: int, duration: float) -> None:
    REQUEST_COUNT.labels(method=method, path=path, status=str(status_code)).inc()
    REQUEST_DURATION.labels(method=method, path=path).observe(duration)


def render_metrics() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
