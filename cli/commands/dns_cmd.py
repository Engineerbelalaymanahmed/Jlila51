"""CLI subcommands for the DNS Lookup module."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from modules.dns_lookup.module import DnsLookupModule

app = typer.Typer(no_args_is_help=True)
console = Console()


@app.command("lookup")
def lookup(
    target: str = typer.Argument(..., help="Domain name or IP address."),
    timeout: float = typer.Option(5.0, help="Resolver timeout in seconds."),
    as_json: bool = typer.Option(False, "--json", help="Output raw JSON instead of a table."),
) -> None:
    """Resolve DNS records for TARGET, or reverse DNS if TARGET is an IP."""
    module = DnsLookupModule()
    result = module.execute(target, timeout=timeout)

    if as_json:
        console.print_json(data=result.to_dict())
        raise typer.Exit(code=0 if result.success else 1)

    if not result.success:
        for error in result.errors:
            console.print(f"[bold red]Error:[/bold red] {error}")
        raise typer.Exit(code=1)

    table = Table(title=f"DNS results for {target}")
    table.add_column("Record")
    table.add_column("Values")

    if "reverse_dns" in result.data:
        table.add_row("PTR", ", ".join(result.data["reverse_dns"]) or "-")
    else:
        for record_type, values in result.data.get("records", {}).items():
            table.add_row(record_type, ", ".join(values) or "-")

    console.print(table)
    for finding in result.findings:
        console.print(f"[yellow]! {finding['title']}[/yellow]")
