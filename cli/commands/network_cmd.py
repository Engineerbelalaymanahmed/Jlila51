"""CLI subcommands for the Port Scanner module."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from modules.port_scanner.module import COMMON_PORTS, PortScannerModule

app = typer.Typer(no_args_is_help=True)
console = Console()


def _parse_ports(value: str | None) -> list[int] | None:
    """Parse `--ports "22,80,443"` / `--ports "1-1024"` into a sorted port list."""
    if not value:
        return None
    ports: set[int] = set()
    for chunk in value.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            if "-" in chunk:
                start_text, end_text = chunk.split("-", 1)
                start, end = int(start_text), int(end_text)
                if start > end:
                    raise ValueError(f"range start {start} is greater than end {end}")
                ports.update(range(start, end + 1))
            else:
                ports.add(int(chunk))
        except ValueError as exc:
            # Without this the CLI died with a raw ValueError traceback.
            raise typer.BadParameter(f"invalid port list {value!r}: {exc}") from exc

    invalid = sorted(port for port in ports if not 1 <= port <= 65535)
    if invalid:
        raise typer.BadParameter(f"ports must be between 1 and 65535 (got {invalid[:5]})")
    return sorted(ports) or None


@app.command("scan")
def scan(
    target: str = typer.Argument(..., help="Host, domain, or URL to scan."),
    ports: str = typer.Option(
        None,
        "--ports",
        help='Ports, e.g. "22,80,443" or "1-1024". Defaults to common ports.',
    ),
    timeout: float = typer.Option(1.0, help="Per-port connection timeout in seconds."),
    concurrency: int = typer.Option(50, help="Maximum concurrent port checks."),
    as_json: bool = typer.Option(False, "--json", help="Output raw JSON instead of a table."),
) -> None:
    """TCP-connect scan TARGET across common ports (or a custom list/range)."""
    module = PortScannerModule()
    parsed_ports = _parse_ports(ports) or sorted(COMMON_PORTS)
    result = module.execute(target, ports=parsed_ports, timeout=timeout, concurrency=concurrency)

    if as_json:
        console.print_json(data=result.to_dict())
        raise typer.Exit(code=0 if result.success else 1)

    if not result.success:
        for error in result.errors:
            console.print(f"[bold red]Error:[/bold red] {error}")
        raise typer.Exit(code=1)

    console.print(
        f"[bold]{target}[/bold] ({result.data['resolved_ip']}) - "
        f"{result.data['ports_scanned']} ports scanned"
    )

    table = Table(title="Open Ports")
    table.add_column("Port")
    table.add_column("Service")
    for port, service in result.data["open_ports"].items():
        table.add_row(str(port), service)
    console.print(table)

    for finding in result.findings:
        console.print(f"[yellow]! {finding['title']}[/yellow]")
