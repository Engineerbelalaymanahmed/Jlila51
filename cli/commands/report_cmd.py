"""CLI subcommands for generating reports from saved scan sessions."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from core.config import ConfigManager
from database.engine import get_engine, get_session_factory, init_db
from database.repository import SessionRepository
from reports.generator import render_html, render_markdown, render_pdf

app = typer.Typer(no_args_is_help=True)
console = Console()

_TEXT_RENDERERS = {"html": render_html, "md": render_markdown, "markdown": render_markdown}


@app.command("generate")
def generate(
    session_id: str = typer.Argument(..., help="Full or partial saved session ID."),
    output_format: str = typer.Option("html", "--format", help="html, md, or pdf."),
    output: str = typer.Option(None, "--output", help="Output file path (default: auto-named)."),
) -> None:
    """Generate a report file (html/md/pdf) from a previously saved scan session."""
    config = ConfigManager().config
    engine = get_engine(config.database.url)
    init_db(engine)
    db_session = get_session_factory(engine)()

    try:
        repo = SessionRepository(db_session)
        session = repo.get_by_uuid_prefix(session_id)
        if session is None:
            console.print(f"[bold red]No session found matching '{session_id}'.[/bold red]")
            raise typer.Exit(code=1)

        fmt = output_format.lower()
        if fmt not in {"html", "md", "markdown", "pdf"}:
            console.print(
                f"[bold red]Unknown format '{output_format}'. Use html, md, or pdf.[/bold red]"
            )
            raise typer.Exit(code=1)

        default_ext = "md" if fmt in ("md", "markdown") else fmt
        report_name = f"{session.session_id[:8]}.{default_ext}"
        out_path = Path(output) if output else Path("generated_reports") / report_name
        out_path.parent.mkdir(parents=True, exist_ok=True)

        if fmt == "pdf":
            out_path.write_bytes(render_pdf(session))
        else:
            out_path.write_text(_TEXT_RENDERERS[fmt](session), encoding="utf-8")

        console.print(f"[green]Report written to {out_path}[/green]")
    finally:
        db_session.close()
