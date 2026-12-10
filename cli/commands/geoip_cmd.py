"""CLI subcommands for the GeoIP module."""

from __future__ import annotations

import typer
from rich.console import Console

from core.cache_manager import CacheManager
from modules.geoip.module import GeoIpModule

app = typer.Typer(no_args_is_help=True)
console = Console()

_CACHE_FILE = "cache/geoip_cache.json"


@app.command("lookup")
def lookup(
    target: str = typer.Argument(..., help="IP address or domain to geolocate."),
    timeout: float = typer.Option(6.0, help="Request timeout in seconds."),
    use_cache: bool = typer.Option(
        True, "--cache/--no-cache", help="Cache results (avoids rate limits)."
    ),
    cache_ttl: float = typer.Option(3600.0, help="Cache TTL in seconds."),
    as_json: bool = typer.Option(False, "--json", help="Output raw JSON instead of text."),
) -> None:
    """Resolve approximate geolocation and network ownership for TARGET."""
    module = GeoIpModule()
    cache = CacheManager(cache_file=_CACHE_FILE) if use_cache else None
    result = module.execute(target, timeout=timeout, cache=cache, cache_ttl=cache_ttl)

    if as_json:
        console.print_json(data=result.to_dict())
        raise typer.Exit(code=0 if result.success else 1)

    if not result.success:
        for error in result.errors:
            console.print(f"[bold red]Error:[/bold red] {error}")
        raise typer.Exit(code=1)

    data = result.data
    console.print(f"[bold]IP:[/bold] {data['ip']}")
    console.print(f"[bold]Location:[/bold] {data['city']}, {data['region']}, {data['country']}")
    console.print(f"[bold]ISP:[/bold] {data['isp']}")
    console.print(f"[bold]Organization:[/bold] {data['organization']}")
    console.print(f"[bold]ASN:[/bold] {data['asn']}")
