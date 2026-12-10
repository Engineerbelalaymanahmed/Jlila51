"""CLI subcommands for the HTTP Headers module."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from modules.http_headers.module import HttpHeadersModule

app = typer.Typer(no_args_is_help=True)
console = Console()

_RISK_COLORS = {"low": "yellow", "medium": "yellow", "high": "red", "critical": "bold red"}


@app.command("headers")
def headers(
    target: str = typer.Argument(..., help="URL or hostname to inspect."),
    timeout: float = typer.Option(8.0, help="Request timeout in seconds."),
    as_json: bool = typer.Option(False, "--json", help="Output raw JSON instead of a table."),
) -> None:
    """Fetch response headers for TARGET and flag missing security headers."""
    module = HttpHeadersModule()
    result = module.execute(target, timeout=timeout)

    if as_json:
        console.print_json(data=result.to_dict())
        raise typer.Exit(code=0 if result.success else 1)

    if not result.success:
        for error in result.errors:
            console.print(f"[bold red]Error:[/bold red] {error}")
        raise typer.Exit(code=1)

    console.print(f"[bold]{result.data['status_code']}[/bold] {result.data['final_url']}")

    table = Table(title="Response Headers")
    table.add_column("Header")
    table.add_column("Value")
    for key, value in result.data["headers"].items():
        table.add_row(key, value)
    console.print(table)

    if result.findings:
        console.print("\n[bold]Security Header Findings:[/bold]")
        for finding in result.findings:
            color = _RISK_COLORS.get(finding["risk"], "white")
            console.print(f"  [{color}]! [{finding['risk'].upper()}] {finding['title']}[/{color}]")
    else:
        console.print("[green]All checked security headers are present.[/green]")
