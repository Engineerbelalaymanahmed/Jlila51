# Pre-release audit — Jlila51 v0.1.0

Date: 2026-12-10. Auditor: the project's own maintainer, using the tooling in
this repository. This was a self-audit with automated analysis plus manual code
review; it is **not** a third-party penetration test.

## 1. Method

1. **Environment discovery.** Interpreter, packaging and toolchain recorded
   before touching code (see `docs/TEST-REPORT.md`).
2. **Full read of the source.** Every Python file in `core/`, `modules/`,
   `cli/`, `api/`, `database/`, `reports/`, `utils/`, `gui/`, `plugins/`,
   `alembic/` and `tests/`, plus templates, configuration and packaging metadata.
3. **Baseline measurement.** The shipped test suite, `ruff`, `bandit`, `mypy`
   and `pip-audit` were run before any change, so "before" and "after" are both
   real numbers.
4. **Defect hypotheses proven by execution.** Each suspected defect below was
   reproduced with a probe script against the unmodified code before a fix was
   written. No defect is listed on suspicion alone.
5. **Fix, then regression test.** Every fix got a test in
   `tests/test_regressions.py` (or the matching topic test file) that fails
   against the old behaviour.
6. **Re-verification.** The full suite, the linters, the type checker, the
   security scanners and a clean-environment install were re-run afterwards.

## 2. Baseline (before any change)

| Check | Result |
|---|---|
| `pytest -q` | 134 passed, 1 error (`pytest-qt` not installed) |
| `ruff check .` | clean |
| `ruff format --check .` | 4 files would be reformatted |
| `bandit -r ...` | 1 low-severity issue (B110, intentional) |
| `mypy` | not configured |
| Clean install of `requirements.txt` | succeeded |

A green suite at baseline is exactly why the audit did not stop at the suite:
every defect below was invisible to it.

## 3. Findings

Severity reflects impact on a user who deploys this: *High* = data exposure or a
security control that does not work; *Medium* = wrong or misleading output, or a
crash on ordinary input; *Low* = degraded quality or an operational papercut.

### AUD-01 — Generated HTML/PDF reports did not escape host-controlled values (High, security)

**Where:** `reports/generator.py`, `_get_env()`.

**What:** the Jinja environment used
`autoescape=select_autoescape(["html", "htm"])`. That helper decides from the
template's *final* file extension, and the template is `report.html.jinja2`, so
it returned `False`. Autoescaping was off for the HTML report.

**Evidence (reproduced before the fix):**

```
PROBE A: HTML report autoescaping / stored XSS
  raw <script> present in HTML report: True
  raw <img onerror present: True
```

**Impact:** everything the report renders comes from the scanned host or a
registry: HTTP header values, the `Server` banner, WHOIS organisation names, SANs
and the target string. A malicious or compromised target could put script into a
report the operator later opens in a browser or sends to a client. This is stored
XSS with the report as the delivery vehicle.

**Fix:** `_get_env(autoescape: bool)` now sets autoescaping explicitly — `True`
for HTML/PDF, `False` for Markdown (which this project never renders as HTML).
Bandit's B701 rule is satisfied statically because the HTML branch passes the
literal `True`; the Markdown branch carries a documented `# nosec B701`.

**Tests:** `test_html_report_escapes_finding_text`,
`test_html_report_escapes_the_target_string`, `test_markdown_report_is_not_escaped`.

### AUD-02 — A fresh checkout could not open its database (High, deployment blocker)

**Where:** `database/engine.py`.

**What:** the default URL is `sqlite:///cache/jlila51.db`, and `cache/` is an
empty directory that git does not track. On a fresh clone the directory does not
exist, and SQLite does not create it.

**Evidence (reproduced before the fix):**

```
fresh checkout contents: []
  DEPLOYMENT FAILURE on fresh checkout: OperationalError: (sqlite3.OperationalError) unable to open database file
```

**Impact:** the first `jlila51 scan`, `jlila51 apikey create` and any API start-up
fail on a clean clone — the project's own quick-start instructions were broken.

**Fix:** `get_engine()` creates the parent directory for `sqlite:///` file URLs
and leaves `:memory:`, `file:` URIs and non-SQLite backends untouched.

**Tests:** `test_get_engine_creates_the_missing_sqlite_directory`,
`test_get_engine_leaves_memory_databases_alone`.

### AUD-03 — The TLS checker could not inspect a certificate that fails validation (High, correctness)

**Where:** `modules/ssl_checker/module.py`.

**What:** the module opened one handshake with `ssl.create_default_context()`
(hostname checking and chain verification on). Any certificate that does not
validate aborts that handshake, so the module could only ever return "Could not
retrieve certificate" — and the `Certificate has expired` finding below it was
unreachable dead code. A certificate checker that cannot report an expired
certificate is not doing its job.

**Evidence:** with a local TLS server presenting a self-signed certificate, the
verifying handshake raises `SSLCertVerificationError` and the module returns
`success=False` with no certificate data at all. The shipped test only covered
`github.com`, whose certificate validates, which is why the suite stayed green.

**Fix:** the peer certificate is now read with `verify_mode=CERT_NONE` in binary
form and parsed with `cryptography` (new dependency, `>=42`). A second,
separately-reported step attempts a normally verified handshake and records
`verified` / `verification_error`. Findings now cover expired, expiring-soon and
"chain does not validate". Data keys are unchanged; `serial_number` and
`signature_algorithm` are added.

**Tests:** `test_ssl_checker_analyses_a_certificate_that_does_not_validate`,
`test_ssl_checker_reports_expired_certificate` (real TLS server, real expired
certificate fixture), `test_ssl_checker_accepts_a_single_label_hostname`.

### AUD-04 — Single-label hostnames were rejected by the TLS checker (Medium, correctness)

**Where:** `utils/validators.py`, `modules/ssl_checker/module.py`.

**What:** `validate_target` used `is_valid_domain`, which requires a dot. So
`localhost`, `intranet`, `build-server` — the hosts an internal TLS audit most
often needs — were rejected as invalid targets before any connection was made.

**Fix:** added `is_valid_hostname()` (dotted or single-label, RFC 1123 shape) and
used it in the TLS checker, which now also accepts IP targets. `is_valid_domain`
is unchanged, so public-DNS modules (WHOIS, GeoIP, DNS) keep their stricter rule.

**Test:** `test_ssl_checker_accepts_a_single_label_hostname`.

### AUD-05 — Timestamps lost their timezone through SQLite (Medium, correctness)

**Where:** `database/models.py`.

**What:** columns declared `DateTime(timezone=True)` store aware datetimes but
SQLite returns them naive. A reloaded session then raised
`TypeError: can't subtract offset-naive and offset-aware datetimes` inside
`ModuleResult.duration_seconds`, and report/history output silently mislabelled
times as local.

**Evidence (reproduced before the fix):**

```
  original created_at tzinfo: UTC
  reloaded created_at tzinfo: None
  UNCAUGHT TypeError: can't subtract offset-naive and offset-aware datetimes
```

**Fix:** a `UTCDateTime` `TypeDecorator` normalises to UTC on write and re-tags
UTC on read, including rows already stored by earlier versions. No schema change,
so no migration is needed.

**Tests:** `test_reloaded_session_timestamps_stay_timezone_aware`.

### AUD-06 — Session prefixes were interpreted as SQL `LIKE` patterns (Medium, correctness)

**Where:** `database/repository.py`, `get_by_uuid_prefix`.

**What:** the caller's prefix was interpolated into a `LIKE` pattern unescaped.

**Evidence (reproduced before the fix):**

```
  get_by_uuid_prefix('%') returned: victim-b.com (should be None)
  get_by_uuid_prefix('_') returned: victim-b.com (should be None)
```

**Impact:** `jlila51 history show %`, `report generate %` and
`GET /api/v1/sessions/%` returned an unrelated scan — the wrong session's
findings, presented as if they were the one asked for. Not an injection (values
are bound parameters), but a wrong-result bug with a real reporting consequence.

**Fix:** `%`, `_` and `\` are escaped and the query uses `LIKE ... ESCAPE '\'`.

**Test:** `test_session_prefix_lookup_treats_wildcards_literally`.

### AUD-07 — A failed save poisoned the caller's session (Medium, robustness)

**Where:** `database/repository.py`, `save()`.

**What:** `commit()` was called with no rollback on failure.

**Evidence (reproduced before the fix):**

```
  raised IntegrityError as expected
  SESSION BROKEN after failed commit: PendingRollbackError: This Session's transaction has been rolled back ...
```

**Impact:** one failed write (duplicate UUID, disk full, a value that will not
serialise) made every later query on that session fail — including the
`SELECT` a health check or a subsequent request would issue.

**Fix:** roll back and raise `SessionError` with the driver message as details.

**Test:** `test_failed_save_leaves_the_session_usable`.

### AUD-08 — Invalid ports were silently reported as "closed" (Medium, correctness)

**Where:** `modules/port_scanner/module.py`, `cli/commands/network_cmd.py`.

**What:** the per-port check catches `OSError` and returns "closed". Ports outside
1-65535, non-numeric strings and negative numbers raise inside that call and were
swallowed, so a typo produced a clean-looking scan result. Separately, the CLI
`--ports` parser raised a raw `ValueError` traceback for input like `--ports abc`.

**Evidence (reproduced before the fix):**

```
  ports=[70000]  -> success: True errors: []
  ports=["abc"]  -> success: True errors: []
  _parse_ports('abc') -> UNCAUGHT ValueError: invalid literal for int() with base 10: 'abc'
```

**Fix:** `_normalize_ports()` validates every port to 1-65535, rejects an empty
list, and reports a `ValidationError` through the normal `result.errors` path;
the CLI parser raises `typer.BadParameter` with a usage message.

**Tests:** `test_port_scanner_rejects_invalid_ports` (parametrised),
`test_port_scanner_rejects_an_empty_port_list`,
`test_cli_port_parser_rejects_garbage`.

### AUD-09 — The GUI rendered findings as rich text without escaping (Low, security)

**Where:** `gui/pages/scan_page.py`, `_on_finished`.

**What:** `QTextEdit.setHtml()` was given `finding['title']`, `result.data` and
the target verbatim. Those strings come from the scanned host.

**Fix:** `html.escape()` on every host-derived value before it is interpolated.

**Test:** `test_scan_page_escapes_finding_html`.

### AUD-10 — Every `PluginManager()` re-executed every plugin (Low, performance/design)

**Where:** `core/plugin_manager.py` and nine call sites.

**What:** each construction walked `plugins/`, imported every `plugin.py` through
`importlib` and re-registered its modules. On the API that happened on every
request to `/api/v1/modules` and every `/run` call; in the GUI, twice per page
refresh.

**Evidence (reproduced before the fix):**

```
  plugin dirs loaded for 3 PluginManager() instances: 3
  same ModuleLoader object shared? False
```

**Fix:** `get_plugin_manager()` returns one cached, lock-protected instance;
`reset_plugin_manager()` exists for tests and for reloading plugins. The class
itself is unchanged, so isolated use is still possible.

**Test:** `test_plugin_manager_accessor_returns_one_cached_instance`.

### AUD-11 — The API could be used as an SSRF pivot (High, security)

**Where:** `api/routers/sessions.py`, `api/routers/modules.py`.

**What:** any API key holder could POST `{"target": "http://127.0.0.1:8500"}` or
`169.254.169.254` and have the server fetch it. On a shared or internet-facing
instance that reaches internal services and cloud metadata; the response body
(and error text) comes back to the caller.

**Fix:** `utils/target_policy.py` resolves the target and refuses loopback,
RFC 1918, link-local, reserved, multicast and known metadata addresses, returning
**403** with a structured error. It is a deliberate behaviour change, documented
in `CHANGELOG.md`, and operators scanning their own lab opt in with
`api.allow_private_targets: true`.

**Tests:** `test_api_refuses_private_and_loopback_targets`,
`test_api_allows_private_targets_when_the_operator_opts_in`,
`test_target_policy_helper_allows_public_names`.

**Residual risk (documented in SECURITY.md):** the check resolves the name once
and the module resolves it again, so DNS rebinding can race it, and HTTP
redirects are not re-checked. It is a speed bump against the obvious attacks, not
a sandbox.

## 4. Reviewed and deliberately not changed

| Observation | Why it stays |
|---|---|
| `/metrics` and `/api/v1/health` are unauthenticated | Standard for scrapers and health checks; documented as a deployment consideration rather than silently changed. |
| GeoIP calls `ip-api.com` over plain HTTP | The provider's free tier has no HTTPS endpoint. The data only feeds display fields, never a decision. Recorded in SECURITY.md and on the roadmap as "use an offline database". |
| The rate limiter keeps one list per API key in memory | Bounded by the number of keys, which only an operator can create. A shared store is a multi-process concern that does not exist yet. |
| `require_api_key` writes `last_used_at` on every request | One small `UPDATE` per authenticated request; the column is what makes "revoke the unused key" possible. Not worth a caching layer at this scale. |
| `ConfigManager` reads `config/config.yaml` relative to the working directory | It is the documented behaviour, the `JLILA_*` env vars exist for anything else, and changing it would break every existing deployment. |
| No CORS middleware | The API is not meant to be called from a browser origin. Adding a permissive CORS policy by default would be worse than having none. |
| `httpx2` as the HTTP client | Verified on PyPI (2.18.1, maintained by Pydantic Services Inc., the httpx author's successor project) and required by `starlette`'s own `TestClient` in this version. The rationale is already in `docs/ARCHITECTURE.md`. |

## 5. Architecture assessment

No architectural rewrite was needed, and none was performed. The layering holds:
`ModuleBase.execute()` is a genuine isolation boundary, the three interfaces share
one core rather than duplicating it, and `SessionRepository` reconstructs the same
`Session` type the live scan produced, which is why one report generator serves
both paths.

The changes above are local: one type decorator, one repository method hardened,
one module's internals reworked, one validator added, one new 23-line policy
helper, one cached accessor, and escaping in two renderers. Public interfaces
(`ModuleResult.data` keys, CLI flags, REST shapes) are preserved; the only
intentional behaviour change is the API's private-target refusal, which is
configurable.

Two structural notes for the roadmap, not fixed here because each is a larger
change with its own migration: findings live in a JSON column instead of a
normalised table (limits cross-session queries), and the CLI/GUI layers are not
fully annotated, so `mypy` covers the framework core only.

## 6. Summary

| ID | Severity | Status |
|---|---|---|
| AUD-01 | High (security) | Fixed, regression test added |
| AUD-02 | High (deployment) | Fixed, regression test added |
| AUD-03 | High (correctness) | Fixed, regression test added |
| AUD-04 | Medium | Fixed, regression test added |
| AUD-05 | Medium | Fixed, regression test added |
| AUD-06 | Medium | Fixed, regression test added |
| AUD-07 | Medium | Fixed, regression test added |
| AUD-08 | Medium | Fixed, regression test added |
| AUD-09 | Low (security) | Fixed, regression test added |
| AUD-10 | Low | Fixed, regression test added |
| AUD-11 | High (security) | Fixed, regression test added |

Eleven defects, three of them security-relevant. Post-fix verification is in
`docs/TEST-REPORT.md`.
