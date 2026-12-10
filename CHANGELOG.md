# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

Nothing yet.

## [0.1.1] — 2026-12-10

Follow-up to 0.1.0 covering two points raised during the release verification.
No change to any module, CLI command, REST endpoint, report format or stored
data: existing sessions, API keys and reports keep working as they are.

### Changed

- **No private keys in the repository.** The four PEM files the TLS regression
  tests used to load (`tests/fixtures/*.pem`) are gone. Those tests now generate
  a throwaway localhost certificate in a temporary directory at run time, so
  they still exercise a real self-signed certificate and a real expired one.
  Nothing in the source tree contains a private key.
- **`jlila51 --version`** (`-V`) prints the version and exits without loading
  configuration or logging. The value comes from the installed package metadata
  via `importlib.metadata`, so `pyproject.toml` is the only place a release
  version is written. `core/version.py` keeps a constant fallback for running
  from a source tree that was never installed.

## [0.1.0] — 2026-12-10

First public release: the audited, tested baseline of the framework as it stood
after six internal build phases (core + CLI, network/OSINT modules, database and
reporting, plugin SDK, REST API, desktop GUI). No prior public version exists, so
everything below is the initial feature set plus the fixes made during the
pre-release audit.

### Added

- **Core** — `ModuleBase` contract with `execute()` isolation, `ModuleLoader`
  discovery, `SessionManager`, layered configuration (defaults &rarr;
  `config/config.yaml` &rarr; `JLILA_*` environment variables), loguru logging,
  thread-pool `TaskManager`, opt-in TTL `CacheManager`.
- **Modules** — `dns_lookup`, `http_headers`, `ssl_checker`, `port_scanner`,
  `whois_lookup`, `geoip`, each returning structured data and risk-rated
  findings.
- **Plugin SDK** — runtime loading from `plugins/<name>/plugin.py` with
  validation and crash isolation; working `hash_calculator` example.
- **CLI** — `scan`, per-module commands, `run`, `batch-scan`, `history`,
  `report`, `plugin`, `apikey`, `serve`, `gui`, plus `version`, `banner`,
  `modules`.
- **Persistence** — SQLAlchemy models and `SessionRepository`, Alembic
  migrations, SQLite by default.
- **Reporting** — HTML, Markdown and PDF reports with a recommendation engine
  and risk summary.
- **REST API** — FastAPI app with `X-API-Key` auth, per-key rate limiting,
  pagination, error envelope, OpenAPI docs, Prometheus metrics.
- **Desktop GUI** — PySide6 app: dashboard, scan console, history, plugins,
  settings, with QThread workers.
- **Tooling** — GitHub Actions CI (lint, format, types, bandit, pip-audit, tests
  with coverage on Python 3.11 and 3.12), Dependabot, issue and PR templates,
  `SECURITY.md`, `CONTRIBUTING.md`, `ROADMAP.md`, `CITATION.cff`, and the audit
  and test reports under `docs/`.

### Fixed

- **Generated HTML/PDF reports did not escape host-controlled values.** The Jinja
  environment used `select_autoescape`, which matches on the template's final
  extension; the template is `report.html.jinja2`, so autoescaping was silently
  off. A scanned host could inject script into a saved report through an HTTP
  header value, server banner, WHOIS field or the target string itself. HTML
  rendering now autoescapes explicitly; Markdown output is intentionally plain.
- **A fresh checkout could not open its database.** The default URL points at
  `cache/jlila51.db`, and `cache/` is not tracked by git, so the first `scan`,
  `apikey create` or API start-up failed with "unable to open database file".
  `get_engine()` now creates the parent directory for SQLite URLs.
- **The TLS checker could not inspect a certificate that fails validation.** It
  performed a single verifying handshake, so expired, self-signed, hostname-
  mismatched and incomplete-chain certificates all collapsed into "could not
  retrieve certificate" — which made the "Certificate has expired" finding
  unreachable. The peer certificate is now read in binary form and parsed with
  `cryptography`, and validity is reported separately as `verified` /
  `verification_error`, with a high-risk finding when the chain does not
  validate. Adds `subject.serial_number` and `signature_algorithm` to the data.
- **The TLS checker rejected single-label hostnames** such as `localhost` and
  intranet names. It now accepts them (and IP targets), instead of requiring a
  dotted public domain.
- **Timestamps lost their timezone through SQLite**, so a reloaded session raised
  `TypeError: can't subtract offset-naive and offset-aware datetimes` in
  `ModuleResult.duration_seconds` and mislabelled times. Added a `UTCDateTime`
  column type that round-trips aware UTC (and reads older naive rows correctly).
- **Session ID prefixes were matched as SQL `LIKE` patterns.** `history show %`
  returned an unrelated session. Wildcards are now escaped and matched literally.
- **A failed save poisoned the caller's database session**, leaving it in
  `PendingRollbackError` so every later query on it failed. `save()` now rolls
  back and raises `SessionError`.
- **Invalid port input was silently reported as "closed".** `ports=[70000]`,
  `["abc"]` and `-1` produced a clean-looking scan. Ports are now validated to
  1-65535 and invalid input is an explicit error; the CLI's `--ports` parser
  rejects garbage with a usage message instead of a traceback.
- **The GUI's results view rendered findings as rich text without escaping**
  them, so host-controlled strings could inject markup into the console.
- **Every `PluginManager()` re-executed every plugin file** — once per HTTP
  request on the API. Added `get_plugin_manager()`, a cached accessor used by the
  CLI, API and GUI.
- **The API could be used as an SSRF pivot**: any API key holder could point the
  server at `127.0.0.1`, internal ranges or cloud metadata. See Security below.

### Changed

- **API target policy (behaviour change).** `/api/v1/scan` and
  `/api/v1/modules/{name}/run` now return **403** for targets that resolve to
  loopback, RFC 1918, link-local, reserved, multicast or cloud-metadata
  addresses. Operators who need to scan their own lab over the API set
  `api.allow_private_targets: true` (`JLILA_API__ALLOW_PRIVATE_TARGETS=true`).
  CLI and GUI behaviour is unchanged.
- `api` configuration gained `allow_private_targets` (default `false`).
- New runtime dependency: `cryptography>=42` (X.509 parsing for the TLS checker).
- `core/version.py`'s `PHASE` string was stale ("Phase 1 - Foundation"); it now
  reflects the released state.
- `pyproject.toml` package metadata names the author in full. The `LICENSE`
  file itself is unchanged.
- Python 3.11+ is required (was declared but never enforced by CI; the code uses
  `enum.StrEnum`).

### Security

- Fixed stored XSS in generated HTML/PDF reports (see above).
- Added the API SSRF guard and its configurable opt-out.
- Escaped GUI result rendering.
- Added `bandit` and `pip-audit` to CI; both are clean on this release.

### Known limitations

Documented in [SECURITY.md](SECURITY.md): the SSRF guard is best-effort (no
protection against DNS rebinding or redirect chains), `/metrics` and
`/api/v1/health` are unauthenticated, GeoIP uses the provider's plain-HTTP free
tier, and the API has no per-user accounts or roles.

[Unreleased]: https://github.com/Engineerbelalaymanahmed/Jlila51/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/Engineerbelalaymanahmed/Jlila51/releases/tag/v0.1.1
[0.1.0]: https://github.com/Engineerbelalaymanahmed/Jlila51/releases/tag/v0.1.0
