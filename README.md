<p align="center">
  <img src="gui/resources/logo.jpg" alt="Jlila51 logo" width="320">
</p>

<h1 align="center">Jlila51</h1>

<p align="center">
  A defensive Python framework for authorized network assessment, OSINT,
  and reporting &mdash; with a CLI, a REST API, and a native desktop GUI
  sharing one core engine.
</p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%20%7C%203.12-blue">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green">
  <img alt="Status: v0.1.1" src="https://img.shields.io/badge/status-v0.1.1-orange">
</p>

---

## Scope and authorized use

Jlila51 is a **defensive** tool. It performs passive public-data lookups and,
when you explicitly ask, a TCP-connect scan against a host you name.

It does **not** include, and will not include: exploitation, malware, keyloggers,
credential theft, evasion of monitoring, password cracking, or internet-wide
scanning. There is no module that runs against a range of hosts on its own.

Run it only against systems you own or have explicit written authorization to
test. Unauthorized scanning or analysis can be a criminal offence in your
jurisdiction. See [SECURITY.md](SECURITY.md) for the full policy, the safe
defaults, and the known limitations.

## What it does

Six built-in modules, each of which returns structured data plus findings with a
risk rating:

| Module | What it reports |
|---|---|
| `dns_lookup` | A, AAAA, MX, TXT, NS, CNAME, SOA records; PTR for an IP target |
| `http_headers` | Response headers, and which security headers are missing |
| `ssl_checker` | Certificate subject/issuer, validity window, days to expiry, SANs, and whether the chain validates |
| `port_scanner` | TCP-connect scan over a chosen port list, with a best-guess service name |
| `whois_lookup` | Registrar, registration/expiry dates, name servers, status |
| `geoip` | Approximate country/region/city, ISP, organisation, ASN |

Around them:

- **One core, three interfaces.** The CLI, REST API and desktop GUI all call the
  same `ModuleLoader`, `PluginManager`, `SessionRepository` and report generator.
  A module written once is usable from all three.
- **Plugin SDK.** Drop a folder with a `plugin.py` under `plugins/` and it is
  loaded at runtime &mdash; no reinstall. Ships with a working example
  (`hash_calculator`).
- **Reporting.** HTML, Markdown and PDF reports from any saved session, with an
  automatic recommendation per finding. All values from the scanned host are
  HTML-escaped.
- **Persistence.** Sessions are stored in SQLite through SQLAlchemy, with
  Alembic migrations, and can be listed, inspected and re-rendered later.
- **REST API.** FastAPI with `X-API-Key` authentication, per-key sliding-window
  rate limiting, pagination, OpenAPI docs at `/docs`, and Prometheus metrics.
- **Desktop GUI.** PySide6, dark/gold theme, background workers so the UI never
  blocks, live console, dashboard and history.
- **Concurrency.** A thread-pool task manager for running one module across many
  targets (`jlila51 batch-scan`).
- **Opt-in caching.** A TTL cache used by the GeoIP module to stay inside its
  provider's rate limit.

## Requirements

- Python **3.11 or newer** (verified on 3.11 and 3.12)
- Linux, macOS or Windows. PDF reports use WeasyPrint, which needs Pango/Cairo
  on minimal Linux images; HTML and Markdown reports need nothing extra.

## Install

```bash
git clone https://github.com/Engineerbelalaymanahmed/Jlila51.git && cd Jlila51
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

On a minimal Debian/Ubuntu image, add the WeasyPrint system libraries:

```bash
sudo apt install libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0
```

## Quick start

```bash
# CLI
jlila51 scan example.com                 # DNS + HTTP headers + TLS, saved to SQLite
jlila51 ssl check example.com --json
jlila51 network scan 127.0.0.1 --ports 22,80,443
jlila51 history list
jlila51 report generate <session-id> --format pdf

# REST API
jlila51 apikey create "my-laptop"        # the key is printed once
jlila51 serve --port 8000
curl -H "X-API-Key: <key>" http://127.0.0.1:8000/api/v1/modules
curl -H "X-API-Key: <key>" -X POST http://127.0.0.1:8000/api/v1/scan \
     -H 'Content-Type: application/json' -d '{"target":"example.com"}'

# Desktop GUI
jlila51 gui
```

Full command list:

```bash
jlila51 version | banner | modules
jlila51 scan <target> [--timeout N] [--no-save]
jlila51 dns lookup <target> [--json]
jlila51 http headers <target> [--json]
jlila51 ssl check <target> [--port N] [--json]
jlila51 network scan <target> [--ports "22,80,443"|"1-1024"] [--json]
jlila51 whois lookup <domain> [--json]
jlila51 geoip lookup <ip-or-domain> [--no-cache] [--json]
jlila51 history list | show <id>
jlila51 report generate <id> [--format html|md|pdf] [--output PATH]
jlila51 plugin list
jlila51 run <module> <target> [--json]
jlila51 batch-scan <target...> [--module NAME] [--max-workers N]
jlila51 apikey create|list|revoke
jlila51 serve [--host H] [--port N]
jlila51 gui
```

## Security defaults

These are deliberate and documented; see [SECURITY.md](SECURITY.md).

- **The API refuses private targets by default.** `/api/v1/scan` and
  `/api/v1/modules/{name}/run` reject targets that resolve to loopback, RFC 1918,
  link-local, reserved or cloud-metadata addresses, so an exposed instance
  cannot be used as an SSRF pivot. Set `api.allow_private_targets: true` in
  `config/config.yaml` (or `JLILA_API__ALLOW_PRIVATE_TARGETS=true`) to scan your
  own lab over the API.
- **API keys are only minted from the CLI.** There is no endpoint that creates
  credentials. Only a SHA-256 hash is stored; the plaintext is shown once.
- **`/api/v1/health` and `/metrics` are unauthenticated** on purpose, matching how
  health checks and Prometheus scrapers are normally deployed. Do not expose the
  API directly to the internet without a reverse proxy and TLS.
- **The port scanner is a TCP-connect scan** (`nmap -sT` equivalent): full
  handshakes, no raw sockets, no packet crafting, no SYN/stealth techniques.
- **Configuration is layered**: built-in defaults, then `config/config.yaml`, then
  `JLILA_*` environment variables (for example `JLILA_LOGGING__LEVEL=DEBUG`).

## Configuration

`config/config.yaml`:

```yaml
environment: development
logging:  { level: INFO, log_dir: logs, json_logs: false, rotation: "10 MB", retention: "14 days" }
network:  { timeout_seconds: 5.0, max_concurrent_tasks: 10, user_agent: "Jlila51-Framework/0.1" }
database: { url: "sqlite:///cache/jlila51.db" }
api:      { rate_limit_per_minute: 60, allow_private_targets: false }
```

Any key can be overridden with an environment variable using `__` for nesting,
for example `JLILA_DATABASE__URL=postgresql://...`.

## Project layout

```
Jlila51/
├── core/       # config, logging, module contract, loader, sessions, plugin SDK, tasks, cache
├── modules/    # the six built-in analysis modules
├── plugins/    # runtime-loaded plugins (ships with hash_calculator)
├── cli/        # Typer CLI
├── api/        # FastAPI app: auth, rate limiting, metrics, routers
├── gui/        # PySide6 desktop app
├── database/   # SQLAlchemy models + repository
├── reports/    # HTML/Markdown/PDF generator + recommendations
├── utils/      # validators, target policy, time helpers
├── tests/      # unit, integration, API, security, regression and GUI tests
├── docs/       # architecture, audit, test report, release notes
└── alembic/    # database migrations
```

## Development

```bash
pip install -e ".[dev]"

pytest -q                                        # full suite (GUI runs headless)
pytest -q --cov --cov-report=term-missing        # with coverage
ruff check . && ruff format --check .            # lint and formatting
mypy                                             # static types (core, modules, api, database, reports, utils)
bandit -r core api cli modules database reports utils gui -q   # static security analysis
pip-audit                                        # dependency vulnerabilities
```

The test suite covers unit, integration, API, security, regression and GUI
tests. `tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen`, so the PySide6
tests run without a display.

Start here for context:

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) &mdash; every design decision, and why
- [docs/AUDIT.md](docs/AUDIT.md) &mdash; the pre-release audit: what was found and fixed
- [docs/TEST-REPORT.md](docs/TEST-REPORT.md) &mdash; the exact verification run behind v0.1.0
- [docs/RELEASE-NOTES-v0.1.1.md](docs/RELEASE-NOTES-v0.1.1.md) &mdash; what changed in the current release
- [CONTRIBUTING.md](CONTRIBUTING.md) &mdash; how to add a module or a plugin
- [ROADMAP.md](ROADMAP.md) &mdash; what is implemented, what is planned, what is out of scope

## Status

**v0.1.1 &mdash; current release** (v0.1.0 was the first public release). All six
modules, the API, the GUI, the plugin SDK, persistence and reporting are
implemented and covered by tests. It is a pre-1.0 project: the CLI and module
data keys are stable, but the Python package layout may still change.

## License

MIT &mdash; see [LICENSE](LICENSE).
