# Release notes — Jlila51 v0.1.0

Released 2026-12-10. First public release.

## What this is

Jlila51 is a defensive Python framework for authorized security assessment. It
gives you six analysis modules behind one core, reachable three ways — a CLI, a
REST API and a desktop GUI — plus persistence, report generation and a plugin
SDK.

This is a pre-1.0 release. The CLI, module names and `ModuleResult.data` keys are
stable; the Python package layout may still change before 1.0.

## Highlights

- **Six modules:** DNS, HTTP security headers, TLS certificate, TCP-connect port
  scan, WHOIS, GeoIP. Each returns structured data plus findings with a risk
  rating.
- **One core, three interfaces.** The same `ModuleLoader`, `SessionRepository`
  and report generator serve the CLI, the API and the GUI. Nothing is
  reimplemented per interface.
- **Reports** in HTML, Markdown and PDF, with a recommendation attached to each
  finding.
- **REST API** with API-key auth, per-key rate limiting, OpenAPI docs and
  Prometheus metrics.
- **Desktop GUI** in PySide6 with background workers, so a slow scan never
  freezes the window.
- **Plugin SDK** that loads a `plugin.py` from `plugins/` at runtime, with a
  working example included.

## What changed during the pre-release audit

Eleven defects were found and fixed before this release; each has a regression
test. Three were security-relevant:

1. **Stored XSS in generated reports.** HTML autoescaping was silently off
   because the template's name ends in `.jinja2`, so a scanned host could inject
   script into a report you later opened or shared.
2. **SSRF through the API.** Any API key holder could make the server fetch
   `127.0.0.1`, internal ranges or cloud metadata. The API now refuses
   loopback/private/link-local/reserved targets by default.
3. **GUI results view** rendered host-controlled strings as rich text without
   escaping.

Correctness and deployment fixes: a fresh clone could not open its SQLite
database at all (the `cache/` folder does not exist until something creates it);
the TLS checker could not inspect an expired, self-signed or mismatched
certificate — the exact case it exists for; timestamps lost their timezone through
SQLite; session-ID prefixes were matched as SQL `LIKE` patterns and could return
the wrong session; a failed save poisoned the caller's database session; invalid
port input was reported as "closed" instead of as an error.

Full detail, with reproduction evidence, is in [`AUDIT.md`](AUDIT.md).

## Upgrade notes

Nothing to upgrade from — this is the first release. Two things to know if you
are coming from the private build:

- **API behaviour change:** `/api/v1/scan` and `/api/v1/modules/{name}/run` return
  **403** for private/loopback targets unless you set
  `api.allow_private_targets: true`.
- **New dependency:** `cryptography>=42`, used to parse X.509 certificates.
  `pip install -e .` picks it up.

## Verification

- 156 tests passing on Python 3.11.18 and 3.12.16.
- 86.25% statement coverage (gate: 80%).
- `ruff`, `ruff format`, `mypy`, `bandit` and `pip-audit` all clean.
- Clean-environment install verified from an empty virtual environment.
- CLI, REST API, GUI, report generation and persistence exercised with real
  execution, not mocks alone.

The exact commands and their output are in [`TEST-REPORT.md`](TEST-REPORT.md).

## Known limitations

See [SECURITY.md](../SECURITY.md) for the full list. The ones that matter most:

- The SSRF guard is best-effort: no protection against DNS rebinding or
  redirect chains.
- `/metrics` and `/api/v1/health` are unauthenticated by design.
- GeoIP uses its provider's plain-HTTP free tier.
- The API has no per-user accounts or roles — one key grants everything.
- `mypy` covers the framework core; the CLI and GUI layers are not fully
  annotated yet.

## Installation

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
jlila51 version
jlila51 scan example.com
```

## Authorized use

Run this only against systems you own or have explicit written permission to
test. The port scanner has no scope allow-list: it scans exactly the host you
name, and choosing that host responsibly is yours.
