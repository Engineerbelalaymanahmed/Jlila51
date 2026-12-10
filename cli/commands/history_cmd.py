"""CLI subcommands for browsing persisted scan sessions."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table
from sqlalchemy.orm import Session as SqlaSession

from core.config import ConfigManager
from database.engine import get_engine, get_session_factory, init_db
from database.repository import SessionRepository

app = typer.Typer(no_args_is_help=True)
console = Console()


def _open_repository() -> tuple[SessionRepository, SqlaSession]:
    config = ConfigManager().config
    engine = get_engine(config.database.url)
    init_db(engine)
    db_session = get_session_factory(engine)()
    return SessionRepository(db_session), db_session


@app.command("list")
def list_sessions(
    limit: int = typer.Option(20, help="Maximum number of sessions to show."),
) -> None:
    """List recently saved scan sessions."""
    repo, db_session = _open_repository()
    try:
        records = repo.list_recent(limit=limit)
        if not records:
            console.print(
                "[yellow]No saved sessions yet. Run `jlila51 scan <target>` first.[/yellow]"
            )
            return

        table = Table(title="Recent Sessions")
        table.add_column("Session ID")
        table.add_column("Target")
        table.add_column("Created At")
        table.add_column("Modules")
        for record in records:
            table.add_row(
                record.session_uuid[:8],
                record.target,
                record.created_at.isoformat(timespec="seconds"),
                str(len(record.results)),
            )
        console.print(table)
    finally:
        db_session.close()


@app.command("show")
def show_session(
    session_id: str = typer.Argument(..., help="Full or partial (e.g. 8-char) session ID."),
) -> None:
    """Show module-by-module details for one saved session."""
    repo, db_session = _open_repository()
    try:
        session = repo.get_by_uuid_prefix(session_id)
        if session is None:
            console.print(f"[bold red]No session found matching '{session_id}'.[/bold red]")
            raise typer.Exit(code=1)

        console.print(f"[bold]Session:[/bold] {session.session_id}")
        console.print(f"[bold]Target:[/bold] {session.target}")
        console.print(f"[bold]Created:[/bold] {session.created_at.isoformat(timespec='seconds')}")

        table = Table(title="Module Results")
        table.add_column("Module")
        table.add_column("Success")
        table.add_column("Findings")
        for result in session.results:
            table.add_row(
                result.module_name,
                "yes" if result.success else "no",
                str(len(result.findings)),
            )
        console.print(table)
    finally:
        db_session.close()
