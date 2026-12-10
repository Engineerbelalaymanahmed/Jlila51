"""CLI subcommands for the WHOIS Lookup module."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from modules.whois_lookup.module import WhoisLookupModule

app = typer.Typer(no_args_is_help=True)
console = Console()

_DISPLAY_FIELDS = (
    "registrar",
    "creation_date",
    "expiration_date",
    "updated_date",
    "org",
    "country",
)


@app.command("lookup")
def lookup(
    target: str = typer.Argument(..., help="Domain name to look up."),
    timeout: float = typer.Option(10.0, help="WHOIS query timeout in seconds."),
    as_json: bool = typer.Option(False, "--json", help="Output raw JSON instead of a table."),
) -> None:
    """Retrieve public WHOIS registration data for TARGET."""
    module = WhoisLookupModule()
    result = module.execute(target, timeout=timeout)

    if as_json:
        console.print_json(data=result.to_dict())
        raise typer.Exit(code=0 if result.success else 1)

    if not result.success:
        for error in result.errors:
            console.print(f"[bold red]Error:[/bold red] {error}")
        raise typer.Exit(code=1)

    table = Table(title=f"WHOIS for {target}")
    table.add_column("Field")
    table.add_column("Value")
    for field in _DISPLAY_FIELDS:
        value = result.data.get(field)
        table.add_row(field, str(value) if value is not None else "-")
    console.print(table)

    for finding in result.findings:
        color = "red" if finding["risk"] == "high" else "yellow"
        console.print(f"[{color}]! {finding['title']}[/{color}]")
