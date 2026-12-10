# Roadmap

This file separates what is **implemented and tested today** from what is
**planned** and what is **out of scope**. Nothing in the "planned" section is
claimed as a feature anywhere else in the documentation.

## Implemented (v0.1.0)

- Six built-in modules: `dns_lookup`, `http_headers`, `ssl_checker`,
  `port_scanner` (TCP-connect), `whois_lookup`, `geoip`.
- Module contract with target validation and crash isolation (`ModuleBase.execute`).
- CLI (Typer) covering every module, sessions, reports, plugins and API keys.
- REST API (FastAPI): API-key auth, per-key rate limiting, pagination, error
  envelope, OpenAPI docs, Prometheus metrics, SSRF guard for private targets.
- Desktop GUI (PySide6): dashboard, scan console, history, plugins, settings.
- Plugin SDK with runtime loading and a working example.
- Persistence (SQLAlchemy + Alembic, SQLite by default) and session reload.
- Reporting: HTML, Markdown, PDF, with a recommendation engine.
- Concurrency (`TaskManager`) and an opt-in TTL cache (`CacheManager`).
- CI on Python 3.11 and 3.12: ruff, mypy, bandit, pip-audit, pytest with
  coverage; Dependabot for pip and GitHub Actions.

## Planned, in rough priority order

These are intentions, not commitments, and none of them are implemented yet.

1. **Full annotations for the CLI and GUI layers**, so `mypy` can cover them
   instead of excluding them.
2. **Normalised `findings` table**, so findings can be queried across sessions
   ("show me every host missing HSTS this month") instead of living inside a
   JSON column.
3. **Offline GeoIP** (MaxMind GeoLite2 or DB-IP), removing the plain-HTTP
   third-party call and its rate limit.
4. **SARIF export**, so results can be uploaded to a code-scanning dashboard or
   a CI security tab.
5. **API surface for the port scanner and batch scans**, which are CLI-only today.
6. **Pipeline and multi-target runs from the GUI**, which today runs one module
   against one target at a time.
7. **Banner grabbing** for the port scanner (read the service greeting, not just
   whether the port accepted a connection).
8. **Signed releases** (Sigstore / `pip-audit`-verified wheels) once there is a
   packaging pipeline worth signing.
9. **Role-scoped API keys** (read-only vs scan vs admin) for shared instances.

## Out of scope, permanently

- Exploitation, payloads, malware, RATs, keyloggers.
- Credential theft, hash cracking, password spraying.
- Evasion of monitoring or logging, anti-forensics.
- Internet-wide or address-range scanning.
- Anything destructive against a target.

Requests for these are closed with a pointer to [SECURITY.md](SECURITY.md).
