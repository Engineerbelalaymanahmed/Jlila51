"""
Jlila51 — Command Line Interface
=====================================
Entry point registered as the `jlila51` console script. Subcommands
live in cli/commands/ and each wraps exactly one ModuleBase module, so
the CLI itself never contains scanning/analysis logic -- only
presentation.
"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from cli.commands import (
    apikey_cmd,
    dns_cmd,
    geoip_cmd,
    history_cmd,
    http_cmd,
    network_cmd,
    plugin_cmd,
    report_cmd,
    ssl_cmd,
    whois_cmd,
)
from core.config import ConfigManager
from core.logging_manager import setup_logging
from core.plugin_manager import get_plugin_manager
from core.session import SessionManager
from core.task_manager import TaskManager
from core.version import FRAMEWORK_NAME, FRAMEWORK_TAGLINE, __version__
from database.engine import get_engine, get_session_factory, init_db
from database.repository import SessionRepository
from modules.dns_lookup.module import DnsLookupModule
from modules.http_headers.module import HttpHeadersModule
from modules.ssl_checker.module import SslCheckerModule

_APP_HELP = (
    f"{FRAMEWORK_NAME} - {FRAMEWORK_TAGLINE}: "
    "defensive network assessment, auditing & OSINT toolkit."
)

app = typer.Typer(name="jlila51", help=_APP_HELP, no_args_is_help=True)
console = Console()

app.add_typer(dns_cmd.app, name="dns", help="DNS record & reverse DNS lookups.")
app.add_typer(http_cmd.app, name="http", help="HTTP headers & security header analysis.")
app.add_typer(ssl_cmd.app, name="ssl", help="SSL/TLS certificate inspection.")
app.add_typer(network_cmd.app, name="network", help="TCP-connect port scanning.")
app.add_typer(whois_cmd.app, name="whois", help="WHOIS domain registration lookups.")
app.add_typer(geoip_cmd.app, name="geoip", help="IP/domain geolocation & ownership lookups.")
app.add_typer(history_cmd.app, name="history", help="Browse previously saved scan sessions.")
app.add_typer(report_cmd.app, name="report", help="Generate HTML/Markdown/PDF reports.")
app.add_typer(plugin_cmd.app, name="plugin", help="Manage plugins loaded from plugins/.")
app.add_typer(apikey_cmd.app, name="apikey", help="Manage REST API keys.")


def _print_version(value: bool) -> None:
    """Handle --version before anything else, so it never needs a config file."""
    if value:
        console.print(f"{FRAMEWORK_NAME} v{__version__}")
        raise typer.Exit()


@app.callback()
def bootstrap(
    ctx: typer.Context,
    show_version: bool = typer.Option(
        False,
        "--version",
        "-V",
        help="Show the framework version and exit.",
        is_eager=True,
        callback=_print_version,
    ),
) -> None:
    """Load configuration and initialize logging before any subcommand runs."""
    config = ConfigManager().config
    setup_logging(config.logging)
    ctx.obj = config


@app.command()
def version() -> None:
    """Show the Jlila51 framework version."""
    console.print(f"[bold cyan]{FRAMEWORK_NAME}[/bold cyan] - {FRAMEWORK_TAGLINE} v{__version__}")


@app.command()
def banner() -> None:
    """Show the legal & ethical use notice."""
    console.print(
        f"[bold yellow]{FRAMEWORK_NAME} is for authorized security testing, "
        "auditing, and OSINT only.[/bold yellow]\n"
        "Only run it against systems you own or have explicit written "
        "permission to test. Unauthorized scanning may be illegal in "
        "your jurisdiction."
    )


@app.command("modules")
def list_modules() -> None:
    """List every module currently registered with the framework (built-in + plugins)."""
    loader = get_plugin_manager().loader
    table = Table(title="Registered Jlila51 Modules")
    table.add_column("Name")
    table.add_column("Category")
    table.add_column("Version")
    table.add_column("Description")
    for module_cls in loader.list_modules():
        table.add_row(
            module_cls.name,
            module_cls.category,
            module_cls.version,
            module_cls.description,
        )
    console.print(table)


@app.command()
def run(
    module_name: str = typer.Argument(..., help="Registered module name (see `jlila51 modules`)."),
    target: str = typer.Argument(..., help="Target to run the module against."),
    as_json: bool = typer.Option(False, "--json", help="Output raw JSON instead of a summary."),
) -> None:
    """Run any registered module -- built-in or plugin-provided -- by name against TARGET."""
    loader = get_plugin_manager().loader

    if module_name not in loader:
        console.print(f"[bold red]No module registered as '{module_name}'.[/bold red]")
        console.print("Run `jlila51 modules` to see what's available.")
        raise typer.Exit(code=1)

    module = loader.get(module_name)()
    result = module.execute(target)

    if as_json:
        console.print_json(data=result.to_dict())
        raise typer.Exit(code=0 if result.success else 1)

    if not result.success:
        for error in result.errors:
            console.print(f"[bold red]Error:[/bold red] {error}")
        raise typer.Exit(code=1)

    console.print(f"[bold]{module_name}[/bold] on {target}:")
    console.print(result.data)
    for finding in result.findings:
        console.print(f"[yellow]! {finding['title']}[/yellow]")


@app.command("batch-scan")
def batch_scan(
    targets: list[str] = typer.Argument(..., help="Targets to scan concurrently."),  # noqa: B008
    module_name: str = typer.Option("dns_lookup", "--module", help="Module to run per target."),
    max_workers: int = typer.Option(10, help="Maximum concurrent tasks."),
) -> None:
    """Run one module against many targets concurrently via the Task Manager."""
    loader = get_plugin_manager().loader
    if module_name not in loader:
        console.print(f"[bold red]No module registered as '{module_name}'.[/bold red]")
        raise typer.Exit(code=1)

    module_cls = loader.get(module_name)
    manager = TaskManager(max_workers=max_workers)

    for target in targets:
        manager.submit(module_cls(), target)
    results = manager.wait_all()
    manager.shutdown()

    table = Table(title=f"Batch: {module_name}")
    table.add_column("Target")
    table.add_column("Success")
    table.add_column("Findings")
    for target, result in zip(targets, results, strict=True):
        table.add_row(target, "yes" if result.success else "no", str(len(result.findings)))
    console.print(table)


@app.command()
def scan(
    target: str = typer.Argument(..., help="Domain, host, or URL to assess."),
    timeout: float = typer.Option(6.0, help="Per-module timeout in seconds."),
    save: bool = typer.Option(True, help="Persist this session for `history`/`report` commands."),
) -> None:
    """Run DNS, HTTP headers, and SSL checks against TARGET in a single pass."""
    session = SessionManager().create(target=target)
    pipeline = [DnsLookupModule(), HttpHeadersModule(), SslCheckerModule()]

    for module in pipeline:
        console.print(f"\n[bold cyan]Running {module.name}...[/bold cyan]")
        result = module.execute(target, timeout=timeout)
        session.add_result(result)
        if result.success:
            console.print(f"[green]OK {module.name} completed[/green]")
        else:
            console.print(f"[red]FAILED {module.name}: {result.errors}[/red]")
        for finding in result.findings:
            console.print(f"   [yellow]! {finding['title']}[/yellow]")

    summary = session.summary()
    console.print(
        f"\n[bold]Session {summary['session_id'][:8]}[/bold] - "
        f"{summary['successful']} succeeded, {summary['failed']} failed."
    )

    if save:
        config = ConfigManager().config
        engine = get_engine(config.database.url)
        init_db(engine)
        db_session = get_session_factory(engine)()
        try:
            db_id = SessionRepository(db_session).save(session)
            short_id = summary["session_id"][:8]
            console.print(
                f"[dim]Saved as session {short_id} (db row {db_id}). "
                f"Use `jlila51 report generate {short_id}` to build a report.[/dim]"
            )
        finally:
            db_session.close()


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", help="Host to bind the API server to."),
    port: int = typer.Option(8000, help="Port to bind the API server to."),
    reload: bool = typer.Option(False, help="Auto-reload on code changes (development only)."),
) -> None:
    """Start the API server (FastAPI + Uvicorn). Requires a key -- see `jlila51 apikey`."""
    import uvicorn

    console.print(f"[bold cyan]Starting {FRAMEWORK_NAME} API on http://{host}:{port}[/bold cyan]")
    console.print(f"[dim]Interactive docs: http://{host}:{port}/docs[/dim]")
    uvicorn.run("api.main:app", host=host, port=port, reload=reload)


@app.command()
def gui() -> None:
    """Launch the Jlila51 desktop GUI (PySide6)."""
    from gui.app import main as run_gui

    raise typer.Exit(code=run_gui())


def main() -> None:
    app()


if __name__ == "__main__":
    main()
