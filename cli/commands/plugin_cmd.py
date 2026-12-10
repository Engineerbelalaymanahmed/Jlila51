"""CLI subcommands for managing plugins."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from core.plugin_manager import get_plugin_manager

app = typer.Typer(no_args_is_help=True)
console = Console()


@app.command("list")
def list_plugins() -> None:
    """List all plugins discovered under plugins/ and successfully registered."""
    manager = get_plugin_manager()
    plugins = manager.list_active()

    if not plugins:
        console.print(
            "[yellow]No plugins loaded. Drop a plugin folder (with plugin.py) "
            "under plugins/ -- see plugins/README.md.[/yellow]"
        )
        return

    table = Table(title="Active Plugins")
    table.add_column("Name")
    table.add_column("Version")
    table.add_column("Author")
    table.add_column("Description")
    for plugin in plugins:
        meta = plugin.metadata
        table.add_row(meta.name, meta.version, meta.author, meta.description)
    console.print(table)
