"""
CLI subcommands for managing REST API keys.

Keys are created ONLY here, never through the API itself -- see
docs/ARCHITECTURE.md for why.
"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from api.security import generate_api_key
from core.config import ConfigManager
from database.engine import get_engine, get_session_factory, init_db
from database.models import ApiKeyRecord
from utils.time_utils import utcnow

app = typer.Typer(no_args_is_help=True)
console = Console()


def _open_db_session():
    config = ConfigManager().config
    engine = get_engine(config.database.url)
    init_db(engine)
    return get_session_factory(engine)()


@app.command("create")
def create_key(name: str = typer.Argument(..., help="A label to remember this key by.")) -> None:
    """Generate a new API key. The plaintext key is shown ONCE -- store it safely."""
    plaintext, key_hash = generate_api_key()
    db = _open_db_session()
    try:
        record = ApiKeyRecord(key_hash=key_hash, name=name, created_at=utcnow())
        db.add(record)
        db.commit()
        db.refresh(record)
        console.print(f"[green]API key created (id {record.id}).[/green]")
        console.print(f"[bold]{plaintext}[/bold]")
        console.print(
            "[dim]This is shown once. Store it now -- it cannot be retrieved again.[/dim]"
        )
    finally:
        db.close()


@app.command("list")
def list_keys() -> None:
    """List API keys (hashes only -- plaintext keys are never stored)."""
    db = _open_db_session()
    try:
        records = db.query(ApiKeyRecord).order_by(ApiKeyRecord.created_at.desc()).all()
        if not records:
            console.print("[yellow]No API keys yet. Run `jlila51 apikey create <name>`.[/yellow]")
            return

        table = Table(title="API Keys")
        table.add_column("ID")
        table.add_column("Name")
        table.add_column("Created")
        table.add_column("Last Used")
        table.add_column("Revoked")
        for record in records:
            table.add_row(
                str(record.id),
                record.name,
                record.created_at.isoformat(timespec="seconds"),
                record.last_used_at.isoformat(timespec="seconds") if record.last_used_at else "-",
                "yes" if record.revoked else "no",
            )
        console.print(table)
    finally:
        db.close()


@app.command("revoke")
def revoke_key(
    key_id: int = typer.Argument(..., help="The numeric ID shown by `apikey list`."),
) -> None:
    """Revoke an API key so it can no longer authenticate."""
    db = _open_db_session()
    try:
        record = db.get(ApiKeyRecord, key_id)
        if record is None:
            console.print(f"[bold red]No API key with id {key_id}.[/bold red]")
            raise typer.Exit(code=1)
        record.revoked = True
        db.commit()
        console.print(f"[green]API key {key_id} ('{record.name}') revoked.[/green]")
    finally:
        db.close()
