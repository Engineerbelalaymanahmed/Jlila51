"""
Jlila51 — Report Generator
===============================
Builds Markdown, HTML, and PDF reports from a core.session.Session
(whether freshly produced by a live scan, or reconstructed from the
database via SessionRepository -- both are the exact same object
shape, so one code path serves both).

PDF is produced by rendering the HTML template and converting it with
WeasyPrint, so there is exactly one visual design to maintain instead
of two -- see docs/ARCHITECTURE.md for why WeasyPrint was chosen over
a separate canvas-based PDF library.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader

from core.session import Session
from core.version import FRAMEWORK_NAME, FRAMEWORK_TAGLINE, __version__
from reports.recommendations import recommend_for

_TEMPLATES_DIR = Path(__file__).parent / "templates"
_RISK_ORDER = ("critical", "high", "medium", "low", "info")


def _build_context(session: Session) -> dict[str, Any]:
    all_findings: list[dict[str, Any]] = []
    for result in session.results:
        for finding in result.findings:
            enriched = dict(finding)
            enriched.setdefault("risk", "info")
            enriched["module"] = result.module_name
            enriched["recommendation"] = recommend_for(finding)
            all_findings.append(enriched)

    risk_counts = dict.fromkeys(_RISK_ORDER, 0)
    for finding in all_findings:
        risk_counts[finding["risk"]] = risk_counts.get(finding["risk"], 0) + 1

    def _risk_rank(finding: dict[str, Any]) -> int:
        risk = finding.get("risk", "info")
        return _RISK_ORDER.index(risk) if risk in _RISK_ORDER else len(_RISK_ORDER)

    all_findings.sort(key=_risk_rank)

    return {
        "framework_name": FRAMEWORK_NAME,
        "framework_tagline": FRAMEWORK_TAGLINE,
        "framework_version": __version__,
        "generated_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "session_id": session.session_id,
        "target": session.target,
        "created_at": session.created_at.isoformat(timespec="seconds"),
        "modules": [
            {
                "name": r.module_name,
                "success": r.success,
                "duration_seconds": r.duration_seconds,
                "errors": r.errors,
            }
            for r in session.results
        ],
        "findings": all_findings,
        "risk_counts": risk_counts,
        "total_findings": len(all_findings),
        "modules_run": len(session.results),
        "modules_succeeded": sum(1 for r in session.results if r.success),
        "modules_failed": sum(1 for r in session.results if not r.success),
    }


def _get_env(*, autoescape: bool) -> Environment:
    """
    Build a Jinja environment for one output format.

    ``autoescape`` is set explicitly instead of using ``select_autoescape``:
    that helper decides from the template's *final* file extension, and these
    templates are named ``report.html.jinja2``, so it silently left HTML
    autoescaping off. Everything the report renders (HTTP header values and
    server banners from the scanned host, WHOIS organisation names, the target
    string itself) is attacker-influenced, which made the saved HTML/PDF report
    a stored-XSS delivery vehicle. Markdown is intentionally not escaped -- it
    is not rendered as HTML by this project.
    """
    if autoescape:
        return Environment(
            loader=FileSystemLoader(str(_TEMPLATES_DIR)),
            autoescape=True,
            trim_blocks=True,
            lstrip_blocks=True,
        )
    # Markdown is never rendered as HTML by this project, so escaping would only
    # make the raw file harder to read. The HTML path above is statically
    # autoescaped, and tests/test_regressions.py pins the escaping behaviour.
    # Reason documented above; bandit cannot see through the branch.
    return Environment(  # nosec B701
        loader=FileSystemLoader(str(_TEMPLATES_DIR)),
        autoescape=False,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def render_markdown(session: Session) -> str:
    template = _get_env(autoescape=False).get_template("report.md.jinja2")
    return template.render(**_build_context(session))


def render_html(session: Session) -> str:
    template = _get_env(autoescape=True).get_template("report.html.jinja2")
    return template.render(**_build_context(session))


def render_pdf(session: Session) -> bytes:
    from weasyprint import HTML  # imported lazily: heaviest dependency, only needed for PDF

    html = render_html(session)
    return HTML(string=html).write_pdf()
