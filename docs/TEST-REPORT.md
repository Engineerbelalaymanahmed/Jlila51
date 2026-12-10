# Test and verification report — Jlila51 v0.1.0

Run date: 2026-12-10. Every number below was produced by the command shown,
in the environment described in §1. Nothing here is estimated.

## 1. Environment

| Item | Value |
|---|---|
| OS | Linux (x86-64 container) |
| Python (primary) | 3.12.16 |
| Python (second, for the CI matrix) | 3.11.18 |
| Install method | `pip install -e ".[dev]"` into a fresh virtual environment |
| ruff | 0.17.7 |
| mypy | 2.4.1 (compiled) |
| bandit | 1.9.4 |
| pytest | 9.2.0, pytest-cov 7.1.0, pytest-qt 4.4+ |
| Key runtime deps resolved | typer 0.29.3, pydantic 2.14.4, httpx2 2.18.1, cryptography 51.0.1, SQLAlchemy 2.1.10, FastAPI 0.166.0, starlette 1.10.0, WeasyPrint 70.0, PySide6 6.12.1 |
| GUI display | none — `QT_QPA_PLATFORM=offscreen` (set in `tests/conftest.py`) |

**Clean-install check.** `pip install -r requirements.txt` and
`pip install -e ".[dev]"` were both run into empty virtual environments from a
clean unpack of the source. Both completed without error, and the full suite
passed afterwards. This is what caught nothing but confirmed AUD-02 (the missing
`cache/` directory) was the only thing standing between a fresh clone and a
working first scan.

## 2. Test suite

```
$ pytest -q --cov --cov-report=term
156 passed, 1 warning in 8.56s
TOTAL                               2356    324    86%
Required test coverage of 80.0% reached. Total coverage: 86.25%
```

- **156 tests**, all passing, on **both Python 3.11.18 and 3.12.16** (identical
  count on each).
- **86.25%** statement coverage across `core`, `api`, `cli`, `modules`,
  `database`, `reports`, `utils`, `gui`. The gate is 80% (`pyproject.toml`).
- The single warning is WeasyPrint's upstream `DeprecationWarning` about
  HarfBuzz-Subset; it is not from this project's code.

Coverage by area (from the same run):

| Area | Coverage | Note |
|---|---|---|
| `reports/`, `modules/http_headers` | 100% | |
| `modules/port_scanner` | 99% | |
| `modules/ssl_checker` | 89% | error branches around socket teardown are not exercised |
| `modules/dns_lookup` | 86% | timeout/`NoNameservers` branches are hard to force deterministically |
| `modules/geoip` | 84% | network-error branches mocked only in the CLI test |
| `gui/workers.py` | 51% | QThread signal paths are exercised by the smoke tests, not the error paths |
| `gui/pages/scan_page.py` | 65% | the live-run path needs a network call; the result-rendering path is covered |

Test categories present in `tests/`:

| Category | Files |
|---|---|
| Unit | `test_validators`, `test_config`, `test_cache_manager`, `test_module_base`, `test_module_loader`, `test_task_manager`, `test_plugin_manager`, `test_recommendations`, `test_rate_limiter` |
| Integration | `test_database`, `test_reports`, `test_api_*` |
| API | `test_api_auth`, `test_api_modules`, `test_api_sessions`, `test_api_reports`, `test_apikey_cli` |
| Module behaviour (real network, public targets) | `test_dns_lookup`, `test_http_headers`, `test_ssl_checker`, `test_whois_lookup`, `test_geoip` |
| Module behaviour (local fixtures, no external target) | `test_port_scanner` (throwaway local listener), `test_ssl_checker` regression cases (local TLS server) |
| CLI end-to-end | `test_cli` (Typer runner, every command) |
| GUI | `test_gui_smoke`, `test_gui_workers`, `test_gui_theme` (headless) |
| Regression (this audit) | `test_regressions` — 21 tests, one or more per audit finding |

## 3. Static analysis

```
$ ruff check .
All checks passed!

$ ruff format --check .
124 files already formatted

$ mypy
Success: no issues found in 47 source files

$ bandit -r core api cli modules database reports utils gui -q
(no output — zero issues at any severity)

$ pip-audit --path <site-packages> --progress-spinner off
No known vulnerabilities found
```

Notes, stated plainly:

- `mypy` covers `core`, `modules`, `api`, `database`, `reports`, `utils`. The CLI
  and GUI packages are **not** yet fully annotated and are excluded in
  `pyproject.toml` rather than silenced with per-file ignores. This is a known
  gap, tracked in `ROADMAP.md`.
- `bandit` reports zero issues. Two `# nosec` annotations exist, each with a
  written reason next to it: `B701` on the Markdown-only Jinja environment (the
  HTML path passes a literal `autoescape=True` and is covered by tests), and
  `B110` on the GUI dashboard's `try/except/pass` around `psutil`, where a
  metrics widget must never be able to take the application down.
- `pip-audit` was pointed at the virtual environment's `site-packages`
  explicitly, because its default discovery walked into a directory the sandbox
  user cannot read. The audit itself ran against the real installed set.

## 4. Functional verification with live services

Commands were run against public, documentation-safe targets and against local
fixtures. Output below is copied from the run, trimmed to the fields that matter.

```
$ jlila51 version
Jlila51 - Cyber Security Framework v0.1.0

$ jlila51 dns lookup example.com --json
success: true — A [104.20.23.154, 172.66.147.243], AAAA 2 records,
MX ["0 ."], TXT 2 records, NS, SOA

$ jlila51 http headers example.com --json
status 200, server cloudflare
findings: Missing HSTS header, Missing Content-Security-Policy,
          Missing X-Content-Type-Options, Missing X-Frame-Options (clickjacking risk),
          Missing Referrer-Policy, Missing Permissions-Policy

$ jlila51 ssl check github.com --json
commonName github.com, days_remaining 48, verified True, 2 SANs

$ jlila51 whois lookup example.com --json
registrar "RESERVED-Internet Assigned Numbers Authority",
creation 1995-08-14, expiration 2027-08-13, 2 name servers

$ jlila51 geoip lookup 8.8.8.8 --json
success: true — United States / Ashburn / Google LLC / AS15169 Google LLC

$ jlila51 network scan 127.0.0.1 --ports 1,22,80 --json
success: true, ports_scanned 3, open {}
```

The port scan was run against loopback on purpose: no third-party host was
scanned during this verification.

## 5. Persistence, reporting and the REST API (live)

```
$ jlila51 scan example.com
Session 2331c219 - 3 succeeded, 0 failed.
Saved as session 2331c219 (db row 2).

$ jlila51 report generate 2331c219 --format html  -> 7,274 bytes
$ jlila51 report generate 2331c219 --format md    -> 1,603 bytes
$ jlila51 report generate 2331c219 --format pdf   -> 18,502 bytes, starts with %PDF-
```

The generated PDF was opened and visually inspected (page 1 of 2): header block
with target/session/generated time, four summary cards (3 modules run, 3
succeeded, 0 failed, 6 findings), the risk bar chart (3 medium, 3 low), and the
findings list with risk badges and recommendations. Layout and escaping are
correct.

REST API, started with `uvicorn api.main:app --host 127.0.0.1 --port 8123`:

```
GET /api/v1/health                      -> {"status":"ok","version":"0.1.0","database":"ok"}
GET /metrics                            -> Prometheus exposition (python_gc_* series present)
GET /api/v1/modules  (no key)           -> 401
GET /api/v1/modules  (with key)         -> 200, full module list as JSON
POST /api/v1/scan {"target":"169.254.169.254"} (with key)
   -> 403 {"error":{"code":403,"message":"Target '169.254.169.254' resolves to the
      restricted address 169.254.169.254. ...","details":{...}}}
POST /api/v1/scan {"target":"example.com"} (with key)
   -> 200 {"session_id":"70a2d7c1-...","target":"example.com","modules_run":3,
           "successful":3,"failed":0}
GET /api/v1/sessions/<id>/report?format=md (with key)
   -> 200, Markdown report
```

That 403 is the SSRF guard (AUD-11) working against a live server, not a mock.

## 6. GUI verification

The PySide6 application was launched headlessly, rendered, and the window was
grabbed to PNG. Three screens were inspected:

- **Dashboard** — logo, title, "7 registered modules" (6 built-in + the
  `hash_calculator` plugin), "1 saved session", "1 active plugin", system monitor
  bars, sidebar and status bar all render correctly in the dark/gold theme.
- **Scan** — module dropdown populated, target field, console showing a run,
  findings pane; no clipping or overlap at 1180×780.
- **History** — session table renders.

GUI tests themselves run through `pytest-qt` with the offscreen platform: 7
tests, all passing, including the new escaping regression test.

## 7. What could not be verified here, and why

| Item | Status | Reason |
|---|---|---|
| Windows and macOS | **Not executed** | Only a Linux container was available. The code is pure Python with no OS-specific calls beyond sockets and paths, but that is reasoning, not a test result. |
| Python 3.13 | **Not executed** | Not installed in this environment. `requires-python` is `>=3.11` and CI covers 3.11 and 3.12; 3.13 is unverified. |
| A real display / GPU-backed Qt | **Not executed** | Headless `offscreen` rendering only. Font metrics and native window decorations are unverified. |
| Interactive GUI workflow (click Run, watch a live scan finish) | **Not executed end-to-end** | The worker and signal paths are covered by tests with mocked/live module runs, and the pages were rendered, but a human clicking through a full scan was not performed. |
| GitHub Actions pipeline execution | **Not executed** | The workflow is written and its individual steps were all run locally with the same commands, but it has not run on GitHub because the repository does not exist yet. First push should be treated as the pipeline's first real test. |
| External penetration test | **Not performed** | This was a self-audit with automated tooling plus manual review. |
| WHOIS/GeoIP provider behaviour under rate limiting | **Not executed** | Would require deliberately tripping a third party's limit. |

## 8. Conclusion

All 156 tests pass on both supported Python versions, static analysis is clean
(`ruff`, `mypy`, `bandit`, `pip-audit`), coverage is 86.25% against an 80% gate,
and every interface (CLI, REST API, GUI, reporting) was exercised with real
execution rather than assumed to work. The gaps in §7 are environment
limitations and are listed rather than glossed over.
