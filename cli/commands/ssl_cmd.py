"""CLI subcommands for the SSL/TLS certificate checker module."""

from __future__ import annotations

import typer
from rich.console import Console

from modules.ssl_checker.module import SslCheckerModule

app = typer.Typer(no_args_is_help=True)
console = Console()

_RISK_COLORS = {"medium": "yellow", "high": "red", "critical": "bold red"}


@app.command("check")
def check(
    target: str = typer.Argument(..., help="Hostname or URL to inspect."),
    port: int = typer.Option(443, help="TCP port to connect to."),
    timeout: float = typer.Option(6.0, help="Connection timeout in seconds."),
    as_json: bool = typer.Option(False, "--json", help="Output raw JSON instead of text."),
) -> None:
    """Retrieve and analyze the SSL/TLS certificate presented by TARGET."""
    module = SslCheckerModule()
    result = module.execute(target, port=port, timeout=timeout)

    if as_json:
        console.print_json(data=result.to_dict())
        raise typer.Exit(code=0 if result.success else 1)

    if not result.success:
        for error in result.errors:
            console.print(f"[bold red]Error:[/bold red] {error}")
        raise typer.Exit(code=1)

    data = result.data
    console.print(f"[bold]Subject:[/bold] {data['subject'].get('commonName', '-')}")
    console.print(f"[bold]Issuer:[/bold] {data['issuer'].get('commonName', '-')}")
    console.print(f"[bold]Valid:[/bold] {data['not_before']} -> {data['not_after']}")
    console.print(f"[bold]Days remaining:[/bold] {data['days_remaining']}")
    if data["subject_alt_names"]:
        console.print(f"[bold]SANs:[/bold] {', '.join(data['subject_alt_names'])}")

    for finding in result.findings:
        color = _RISK_COLORS.get(finding["risk"], "white")
        console.print(f"[{color}]! [{finding['risk'].upper()}] {finding['title']}[/{color}]")
