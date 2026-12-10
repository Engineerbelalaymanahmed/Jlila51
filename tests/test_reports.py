"""Tests for the report generator (Markdown, HTML, PDF)."""

from __future__ import annotations

from core.module_base import ModuleResult
from core.session import Session
from reports.generator import render_html, render_markdown, render_pdf


def _sample_session() -> Session:
    session = Session(target="example.com")

    ok_result = ModuleResult(module_name="dns_lookup", target="example.com", success=True)
    ok_result.data["records"] = {"A": ["93.184.216.34"]}
    ok_result.mark_finished()
    session.add_result(ok_result)

    flagged_result = ModuleResult(module_name="http_headers", target="example.com", success=True)
    flagged_result.findings.append(
        {"title": "Missing HSTS header", "risk": "medium", "header": "strict-transport-security"}
    )
    flagged_result.mark_finished()
    session.add_result(flagged_result)

    return session


def test_render_markdown_includes_key_sections():
    output = render_markdown(_sample_session())
    assert "example.com" in output
    assert "Missing HSTS header" in output
    assert "Executive Summary" in output


def test_render_html_includes_findings_and_is_valid_shape():
    output = render_html(_sample_session())
    assert "<html" in output.lower()
    assert "Missing HSTS header" in output
    assert "example.com" in output


def test_render_pdf_produces_valid_pdf_bytes():
    pdf_bytes = render_pdf(_sample_session())
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 500


def test_render_handles_session_with_no_findings():
    session = Session(target="clean.example.com")
    result = ModuleResult(module_name="dns_lookup", target="clean.example.com", success=True)
    result.mark_finished()
    session.add_result(result)

    markdown = render_markdown(session)
    assert "No findings" in markdown
