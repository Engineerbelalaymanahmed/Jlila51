# Architecture Decisions — Jlila51

This document explains *why* the framework was built the way it was, not just *what* was built. It's organized phase by phase, in the order things were actually built.

---

# Phase 1 — Foundation

## 1. Why Typer instead of Click or raw argparse?

| Option | Pros | Cons |
|---|---|---|
| `argparse` | Standard library, zero dependencies | Nested subcommands get long and repetitive fast |
| `Click` | Very mature, flexible | More boilerplate; doesn't use type hints as the source of truth |
| **Typer** ✅ | Built on Click, uses type hints as the single source of truth for validation *and* help text, autocomplete included | One extra (light, mature) dependency |

Since the project is committed to type hints everywhere, Typer is the natural fit: the type hints themselves become the CLI's validation and help schema, so there's no duplication between the code and the CLI's shape.

## 2. Why loguru instead of the standard `logging` module?

Standard `logging` needs a fair amount of manual setup to reach the same result loguru gives in two lines (colored console + rotation + JSON serialization). Since professional logging was wanted from Phase 1 onward, loguru was used directly, behind a thin `get_logger()` interface so the backend could be swapped later without touching any module's code.

## 3. Why Pydantic for configuration?

Pydantic (over manual validation or plain `dataclasses`) was chosen because it:
- Ships ready-made validation with clear error messages
- Supports nested models (`LoggingConfig`, `NetworkConfig`, ...) naturally
- Integrates automatically with FastAPI once the API phase arrived — the same modeling style carried straight through

## 4. The module contract (`ModuleBase`)

Every module must inherit `ModuleBase` and implement:
- `validate_target(target: str) -> bool`
- `run(target: str, **options) -> ModuleResult`

`execute()` (what the CLI/GUI/API actually calls) wraps `run()` with shared logic:
1. Validates the target first (`validate_target`)
2. Catches any exception inside `run()` so one broken module can never take down the rest of the framework
3. Automatically records start/finish timestamps

Result: any new module — even a carelessly written one — can't break the rest of the framework, because the single entry point (`execute`) contains the blast radius.

## 5. Dynamic discovery (`ModuleLoader`)

Instead of manually importing every new module everywhere, `ModuleLoader` scans `modules/` for any package containing a `module.py` with a class inheriting `ModuleBase`, and registers it automatically. This is exactly what let the Plugin SDK (Phase 4) work the same way later, without rewriting the registration logic.

## 6. Session as the foundation for reporting

`SessionManager` is not a reporting system by itself — it just groups results (`ModuleResult`) from several modules under one session with an ID. The goal: when the reporting system was built in Phase 3, it could take a ready-made `Session` and turn it into HTML/PDF without needing to know each module's internals.

## 7. Phase 1 limits (explicitly)

- The SSL Certificate Checker originally supported domain names only, not raw IPs — a verifying handshake needs SNI, and without it the standard `ssl` module returns incomplete data. **Resolved in the v0.1.0 audit:** the peer certificate is now read in binary form and parsed with `cryptography`, so IP targets and single-label hostnames work, and validation is reported separately (see §30).
- No database or real reporting yet (Session is in-memory only, not persisted).
- No real Task Manager/Cache Manager yet — these arrive with the first module that genuinely needs caching or scheduling (the Port Scanner in Phase 2).

---

# Phase 2 — Network & OSINT Modules

## 8. Why TCP-connect scanning instead of SYN/stealth scanning for the Port Scanner?

| Option | Pros | Cons |
|---|---|---|
| **TCP Connect** ✅ | No raw sockets/root needed, works on any system, shows up clearly in the target's own logs | Slightly slower than SYN scanning, easier to detect |
| SYN (Stealth) Scan | Faster, lighter on the network | Requires raw sockets (root/admin), designed specifically to evade detection — outside the scope of a transparent, defensive auditing tool |

Decision: TCP Connect is the same category of operation as `nmap -sT` — it needs no special privileges, and any connection that completes a full handshake shows up plainly in whatever logging the other side has. That's consistent with the project's "transparent, defensive tool" philosophy.

Concurrency is capped at 100 threads (`_MAX_CONCURRENCY`) so the tool stays an auditing tool, not an accidental network-flooding one.

## 9. Why `python-whois` instead of hand-rolling the WHOIS protocol?

Same logic as `dnspython` in Phase 1: the WHOIS protocol itself (RFC 3912) is simple, but the *real* difficulty is knowing which WHOIS server to query for each TLD and following referrals — which `python-whois` already solves (it ships a TLD-to-server mapping plus parsers for many response formats). Rewriting that from scratch would take far longer than it's worth, and the result would be weaker than a library already tested by a whole community.

## 10. Why `ip-api.com` instead of MaxMind GeoLite2?

| Option | Pros | Cons |
|---|---|---|
| **ip-api.com** ✅ | Free, no API key, works immediately (a plain HTTP request) | Rate-limited (45 req/min), online only |
| MaxMind GeoLite2 | Higher accuracy, works offline, no rate limit | Requires a free account + downloading (and periodically updating) a ~70MB database |

Decision: Phase 2 chose the option that works immediately with zero extra setup. Offline GeoLite2 support is on the roadmap as an alternative backend — the current design (`_API_URL` as an isolated constant) keeps adding that later a small, localized change rather than a rewrite.

## 11. Transparency note: testing WHOIS and GeoIP

The sandbox this project was built in blocks any network connection outside a specific allowlist of domains (for the sandbox's own operational security reasons). WHOIS servers (port 43) and `ip-api.com` are not on that list. As a result:
- `whois_lookup` and `geoip`'s tests use **mocking** (simulating the server's response) instead of a live query.
- The module logic itself (parsing, error handling, validation) is **fully tested** through those mocks.
- Live verification has to happen on a machine with regular internet access — during development, it was confirmed that both modules return a clear error (not a hang) when the network is blocked, which confirms the error handling is sound.

## 12. Phase 2 limits (explicitly)

- The Port Scanner has no real banner grabbing yet (the service name is just a guess from the port number).
- WHOIS reliably covers common gTLDs (.com, .net, .org, ...); some rare ccTLDs may return incomplete data depending on library support.
- GeoIP depends on a free third-party service (rate-limited) — fine for personal use, not for heavy production load without upgrading to a paid plan or MaxMind.

---

## Maintenance note (between Phase 4 and Phase 5): migrating from `httpx` to `httpx2`

While adding the REST API (Phase 5), it turned out that `starlette` (which FastAPI is built on) now requires `httpx2` instead of `httpx` for its TestClient. Investigating further: the original `httpx` had been in reduced-maintenance mode for months, and the Pydantic team officially took over its maintenance under a new name (`httpx2`) — **same code, same design, same API**, just a different package name on PyPI.

Since `httpx2` is a fully compatible drop-in replacement (verified directly: `get`, `HTTPError`, `headers`, `.url`, `dict()` conversion all work identically), the decision was made to upgrade `modules/http_headers` and `modules/geoip` (Phase 1/2) to use `httpx2` instead of `httpx` — so the whole framework depends on one actively-maintained library, not two different versions of the same thing. The change was entirely mechanical (`import httpx` → `import httpx2`, identical function calls) and involved no behavior change beyond renaming mock-patch targets in tests.

---

# Phase 3 — Database & Reporting

## 13. Why does `SessionRepository` reconstruct a `core.session.Session` instead of returning raw DB objects?

The central decision in Phase 3: `SessionRepository.get_by_uuid()` returns the exact same type (`Session`) that comes out of `SessionManager.create()` in Phase 1 — the same class, not a different DTO. Result: `reports/generator.py` runs identical code whether the `Session` came from a scan still running in memory, or was loaded back from the database a week later. Without this decision, the context-building logic for reports would have needed to be duplicated.

## 14. Why WeasyPrint (HTML → PDF) instead of a direct PDF library like ReportLab?

| Option | Pros | Cons |
|---|---|---|
| **WeasyPrint** ✅ | One template (HTML/CSS) produces both HTML and PDF; layout is easier and more flexible with CSS | Needs system libraries (Pango/Cairo) that may require extra installation on minimal systems |
| ReportLab | Nearly pure Python, very precise PDF control | Layout has to be built completely separately from HTML (Canvas/Flowables) — meaning a duplicated template and two design sources that must be kept in sync manually |

Decision: WeasyPrint gives **one single source of truth for the design** (`reports/templates/report.html.jinja2`). It was verified during development that it produces a valid PDF immediately. The README carries a clear installation note for the required system libraries.

## 15. Why does the recommendation engine (`recommendations.py`) use pattern matching instead of a direct per-module mapping?

Every module (from Phase 1 through Phase 2) returns findings in the same shape (`title`, `risk`, and sometimes `header`/`detail`) without knowing anything about reporting at all. The recommendation engine reads these findings from the outside (not from inside each module), and matches known patterns (a header name, keywords in the title). Result: any new module (even from Phase 4+) automatically gets a sensible generic recommendation without needing any change to `recommendations.py`, and more precise cases can be added later without touching any existing module.

## 16. Phase 3 limits (explicitly)

- Both tables (`sessions`, `module_results`) use JSON columns for detailed data (`data_json`, `findings_json`) instead of separate normalized tables — simpler and faster to build, but it means complex queries ("every critical finding across every session") need JSON parsing instead of a direct query. A separate, indexed `findings` table could be added later (a new migration) if that kind of query becomes frequent.
- `jlila51 report generate` reads from the database only (a session must first be saved via `jlila51 scan`). There's no way yet to generate a report directly from a single module's result without a Session.
- The current Alembic migration (`0001_initial`) captures the schema as it was at the time of writing; any future change to `database/models.py` will need a new migration (`alembic revision`) — the current one was verified working (`upgrade head` runs cleanly) but was written by hand, not via `--autogenerate` (which needs a live DB connection at generation time).

---

# Phase 4 — Plugin SDK, Task Manager & Cache Manager

## 17. Why is the Plugin SDK separate from Phase 1's ModuleLoader?

`ModuleLoader` (Phase 1) discovers modules inside an installed package (`modules/`) via a normal `importlib.import_module` — right for modules shipped with the framework itself. `PluginManager` (Phase 4) loads from an external path (`plugins/`) via `importlib.util.spec_from_file_location` instead of a normal import — meaning anyone can drop a plugin under `plugins/` without needing to `pip install` the framework again, or even have the plugin live in the same repository at all.

Both funnel into the same registry in the end (two new methods on `ModuleLoader`: `register_module()` / `unregister_module()`) — so any module (built-in or plugin) becomes usable the same way from `jlila51 run`, `jlila51 modules`, and any future interface (API/GUI). This is exactly what was promised back in Phase 1 (see item 5 above) — the Plugin SDK didn't need to reinvent the registration system, just use what already existed.

The example plugin (`plugins/hash_calculator/plugin.py`) is not a mock or placeholder — it's a real, working module (a hash calculator) that loads dynamically, shows up in `jlila51 modules` next to the built-in modules, and runs via `jlila51 run hash_calculator`.

## 18. Why does the Task Manager use threads instead of asyncio?

Every module in the framework (DNS, HTTP, SSL, Port Scanner, WHOIS, GeoIP) is I/O-bound (waiting on the network), not CPU-bound. `ThreadPoolExecutor` gives the same real-world parallelism benefit without needing to rewrite every module with `async`/`await` (the same logic already used for the Port Scanner in Phase 2). If a genuinely CPU-bound need shows up later, TaskManager could be extended with a `ProcessPoolExecutor` alternative — but it isn't needed now, and it was verified directly that 3 concurrent targets take much less time than running them one after another.

## 19. Why is the Cache Manager opt-in rather than forced on every module?

If caching were forced inside every module, there would need to be a guarantee that every use case is genuinely meant to be "fresh" (a port scan, for instance, is supposed to reflect the exact current moment, not a stale cached result). So it's opt-in (`cache=` in options) — GeoIP now uses it as a real working example (reducing reliance on ip-api.com's rate limit, 45 requests/minute), and any other module (WHOIS, which is inherently slow, for instance) can adopt the same pattern later without any design change or broken tests.

## 20. Phase 4 limits (explicitly)

- Plugins load in alphabetical order only (no real dependency resolution/topological sort if a plugin depends on another plugin not yet loaded).
- `CacheManager` persists to one simple JSON file — not suitable for large data volumes or many concurrent writes from multiple processes at once (fine for personal/CLI use, not a high-load API).
- Only one plugin was built as an example (`hash_calculator`) — the goal was proving the SDK genuinely works, not covering every utility module (Base64, JWT, URL encode, ...) mentioned in the original plan; those can be added as additional plugins following the same pattern without touching the framework itself — which is exactly the point of the Plugin SDK.
- `TaskManager` has no global cap on concurrent tasks across the whole framework (only `max_workers` per TaskManager instance) — if used from multiple places at once (an API endpoint, say), a shared cap would need to be added.

---

# Phase 5 — REST API (FastAPI)

## 21. Why are API keys only ever created via the CLI, never through the API itself?

An endpoint that mints new API keys creates a chicken-and-egg problem: who's allowed to call that endpoint in the first place? Any solution (a fixed admin key, full user registration...) adds complexity and attack surface that a personal/local tool like this doesn't need. Decision: keys are created exclusively via `jlila51 apikey create` (which requires actual access to the machine/terminal), and the API itself only **validates** existing keys. Zero endpoints can mint new credentials.

## 22. Why is rate limiting part of `require_api_key` instead of separate middleware?

Rate limiting only makes sense once we know *who* is asking. Putting it in generic middleware (before identity is checked) would force limiting by IP instead of by key — less precise and unfair between different keys. Since `require_api_key` already validates the key, adding the rate-limit check in that same step (right after validation) is natural and avoids duplicating the "who is this" lookup.

## 23. Why a hand-written, thread-safe sliding window instead of a ready-made library?

For a personal/small-team usage scale, a full library (Redis-backed rate limiting, say) is overkill and would add Redis as an operational dependency. `RateLimiter` here is simple (a dict + a lock), directly unit-tested, and easy to swap for a stronger backend later (Redis, or the Phase 4 Cache Manager) without changing its interface (`check(key) -> bool`).

## 24. Phase 5 limits (explicitly)

- The API runs as a single process (Uvicorn without multiple workers) — fine for personal use, not for heavy production load (`jlila51 serve` could be extended with `--workers` later if needed).
- `RateLimiter` is in-memory only — running more than one Uvicorn process means each process has its own independent limits, not a shared one.
- `/metrics` and `/api/v1/health` are intentionally unauthenticated (the standard design for Prometheus scrapers/health checks) — in a real production deployment, it's better to protect them at the network level (firewall/reverse proxy) rather than in the framework itself.
- The only endpoint that runs a full pipeline (`POST /scan`) covers DNS+HTTP+SSL only (matching `jlila51 scan` exactly) — there's no endpoint yet for the Port Scanner or batch-scan over the API (both are CLI-only for now).

---

# Phase 6 — Desktop GUI (PySide6)

## 25. Why PySide6 instead of Tkinter, Kivy, or wxPython?

| Option | Pros | Cons |
|---|---|---|
| Tkinter | Standard library, zero install | Dated look by default; harder to build a polished custom theme without a lot of manual work |
| Kivy | Great for touch/mobile-style UIs | Its widget/styling model doesn't match a traditional desktop-app look and feel |
| wxPython | Native OS widgets | Weaker styling control for a fully custom dark/branded theme |
| **PySide6** ✅ | Official Qt bindings (LGPL), a mature widget set, and QSS (a CSS-like stylesheet language) that made it possible to apply the exact palette sampled from the project's own logo | Larger dependency; more concepts to learn (threads, signals/slots) than Tkinter |

Decision: PySide6's QSS support was the deciding factor — it let the whole desktop app match the logo's dark/gold branding precisely, rather than looking like an unstyled default toolkit app.

## 26. Why does every GUI page reuse the exact same core the CLI and API already use?

None of the GUI pages talk to a database, a module, or a plugin directly with new logic — `DashboardPage`, `ScanPage`, `HistoryPage`, and `PluginsPage` all call the identical `ModuleLoader`, `PluginManager`, `SessionRepository`, and `reports.generator` that the CLI (Phase 1-4) and the REST API (Phase 5) already use. This is the payoff of the "one program, three interfaces" design established from Phase 1 onward: a module or plugin written once is immediately usable from the CLI, callable over HTTP, and clickable in the desktop app, with zero duplicated logic.

## 27. Why QThread workers instead of calling modules directly from the UI?

Every module does network I/O, which would freeze the entire window if called directly from a button's click handler (Qt's event loop and the module's blocking call would compete for the same thread). `ModuleRunWorker` and `PipelineWorker` (in `gui/workers.py`) are `QObject`s moved onto a background `QThread`; they report progress, log lines, and final results back to the GUI thread via Qt signals, which are thread-safe by design. The UI stays responsive throughout a scan, including a live console and a progress indicator.

## 28. Why was the color palette sampled directly from the logo file, not picked freehand?

The project's logo (`gui/resources/logo.jpg`) already defines a specific, intentional brand identity (a near-black background with a muted, warm gold and off-white). Rather than approximate that by eye, the actual pixel colors were sampled programmatically from the logo image (filtering out the background, then finding the most common non-background colors) to build `gui/theme.py`'s palette — so the desktop app's colors are drawn from, and will always match, the real brand asset, not a guess at it.

## 29. Phase 6 limits (explicitly)

- The GUI's Scan page runs one module against one target at a time; running the full DNS+HTTP+SSL pipeline or a multi-target batch scan from the GUI (both already available via the CLI) is a natural next addition.
- The Settings page is read-only plus a couple of shortcuts (opening the logs/reports folders) — it does not yet let you edit `config.yaml` from within the app.
- No system-tray/minimize-to-tray mode yet; the app is a standard single window.
- GUI tests run in headless/offscreen mode (`QT_QPA_PLATFORM=offscreen` via pytest-qt), which verifies widgets, navigation, and signal wiring correctly, but does not (and structurally cannot) verify pixel-perfect visual rendering on a real display the way a human glancing at the running app would.

---

# Maintenance note (v0.1.0): what the pre-release audit changed, and why

The audit itself is in [`AUDIT.md`](AUDIT.md) and the evidence is in
[`TEST-REPORT.md`](TEST-REPORT.md). This section records only the design
reasoning behind the changes, so the earlier phases stay readable as history.

## 30. Why the TLS checker fetches the certificate without verifying it

The Phase 1 design opened one verifying handshake and read the certificate off
it. That is the tidy approach, and it has a hole: any certificate that fails
validation — expired, self-signed, wrong hostname, incomplete chain — aborts the
handshake before `getpeercert()` returns anything. The module could therefore
never report the exact condition it exists to catch, and its "Certificate has
expired" finding was unreachable code.

The module now separates the two questions a certificate raises:

1. *What is this certificate?* — read with `verify_mode=CERT_NONE`, in binary
   form, and parsed with `cryptography` (`x509.load_der_x509_certificate`). This
   always succeeds if the peer presents a certificate at all, including for IP
   targets and single-label hostnames where SNI-based verification cannot work.
2. *Is it valid?* — a second, separate handshake with a normal verifying
   context. Its outcome becomes `verified` / `verification_error`, and a failure
   produces a high-risk finding rather than a blank result.

Cost: one extra handshake per check, and a new dependency. `cryptography` was
chosen over the stdlib's private `ssl._ssl._test_decode_cert` because a public
API is worth one well-maintained dependency, and over hand-parsing DER because
hand-parsing X.509 is how parsers get CVEs.

The `ssl` module's dictionary keys (`commonName`, `organizationName`, …) are
preserved in the output so nothing that consumed the old shape breaks.

## 31. Why report autoescaping is set explicitly instead of by extension

`select_autoescape(["html", "htm"])` matches the template's *final* extension.
The template is `report.html.jinja2`, so it did not match, and the HTML report
was rendered with autoescaping off — silently, and with no test failure, because
no test fed hostile data through it. Extension-based guessing is the wrong
default for a template whose inputs come from whoever you scanned. The generator
now passes `autoescape=True` for HTML/PDF and `False` for Markdown, and the
choice is visible at the call site instead of inferred from a filename.

Markdown stays unescaped on purpose: this project never renders Markdown as
HTML, so escaping it would only make the raw file harder to read.

## 32. Why timestamps get their own column type

SQLite has no timezone type. `DateTime(timezone=True)` stores an aware value and
returns a naive one, so a reloaded session could not be subtracted from
`utcnow()` and `ModuleResult.duration_seconds` raised `TypeError`. A
`UTCDateTime` `TypeDecorator` normalises to UTC on write and re-tags UTC on read,
including for rows written by earlier versions. It is a Python-side change with
no DDL change, so no migration is required — which is why it was preferred over
adding a column.

## 33. Why the API refuses private targets, and why it is configurable

A scanning framework reachable over HTTP is an SSRF primitive by construction:
the API's job is to make requests to a caller-supplied target. The CLI and GUI
have a human at the keyboard; the API may be exposed. `utils/target_policy.py`
therefore resolves the target and refuses loopback, RFC 1918, link-local,
reserved, multicast and known cloud-metadata addresses, returning 403 through a
registered exception handler.

It is a documented speed bump, not a sandbox: the name is resolved twice (once
by the policy, once by the module), so DNS rebinding can race it, and redirects
are not re-checked. `api.allow_private_targets: true` restores the old behaviour
for operators scanning their own lab, because refusing to scan `192.168.x.x`
would otherwise make the API useless to the people most likely to run it.

## 34. Why the PluginManager is cached now

Plugin discovery re-executes every `plugins/*/plugin.py` through `importlib`. That
is the right cost once per process, and the wrong cost once per HTTP request, so
`get_plugin_manager()` returns a single lock-protected instance shared by the CLI,
API and GUI. The class itself is untouched: tests and tools that need isolation
still construct `PluginManager(...)` directly, and `reset_plugin_manager()`
exists for reloading.

## 35. Why port input is validated before any socket opens

The per-port check catches `OSError` and reports "closed". That is correct for a
refused connection and wrong for `ports=[70000]`, `["abc"]` or `-1`: those raise
inside the same call and were swallowed, so a typo produced a clean-looking
result instead of an error. `_normalize_ports()` validates to 1–65535 up front
and reports a `ValidationError` through the normal error channel; the CLI parser
raises `typer.BadParameter` instead of letting a `ValueError` traceback escape.
The general principle: a scan that could not be performed must never look like a
scan that found nothing.
