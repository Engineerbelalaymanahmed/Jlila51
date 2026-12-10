# Security policy

## Reporting a vulnerability

Report security issues **privately**. Do not open a public issue, and do not
include exploit details in a pull request.

Use GitHub's private vulnerability reporting on this repository
("Security" tab &rarr; "Report a vulnerability"), which opens a private advisory
with the maintainer.

Please include: the affected version or commit, the interface (CLI, API, GUI),
reproduction steps, and the impact you believe it has. Expect an
acknowledgement within a few days. There is no bug bounty.

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |
| < 0.1 | No |

Pre-1.0, fixes land on `main` and ship in the next patch release.

## Scope of the tool itself

Jlila51 is a defensive framework. Anything that turns it into an offensive
weapon is a design violation, not a feature request:

- No exploitation, payloads, malware, keyloggers or RATs.
- No credential theft, hash cracking or password attacks.
- No evasion of monitoring, no log tampering.
- No internet-wide or range scanning: every module acts on one target the
  operator names.
- No destructive requests: the HTTP module issues `GET` requests only.

## Safe defaults built into the code

| Control | Where | Behaviour |
|---|---|---|
| API authentication | `api/security.py` | Every functional endpoint requires `X-API-Key`; keys are only created from the CLI (`jlila51 apikey create`), stored as SHA-256 hashes, and can be revoked. |
| Rate limiting | `api/security.py` | Sliding window per API key, `api.rate_limit_per_minute` (default 60/min). |
| SSRF guard | `utils/target_policy.py` | API-initiated work refuses targets that resolve to loopback, RFC 1918, link-local, reserved, multicast or cloud-metadata addresses. Opt in per deployment with `api.allow_private_targets: true`. |
| Report escaping | `reports/generator.py` | HTML/PDF output autoescapes every value that came from a scanned host. |
| Bounded port scans | `modules/port_scanner/module.py` | Ports are validated to 1-65535 before any socket is opened; invalid input is an error, never a silent "closed". |
| Module isolation | `core/module_base.py` | Every module runs behind `execute()`, which validates the target and contains exceptions, so a hostile response from a scanned host cannot crash the framework. |
| Plugin isolation | `core/plugin_manager.py` | A broken or malicious-looking `plugin.py` is logged and skipped, never allowed to abort start-up. |
| No secrets in the repo | `.gitignore`, review process | Database files, logs, generated reports and `.env` files are ignored; CI runs `bandit` and `pip-audit`. |

## Known limitations

These are accepted, documented trade-offs, not oversights:

1. **The SSRF guard is best-effort.** It resolves the host once and the module
   resolves it again, so a DNS-rebinding attack can race it, and HTTP redirects
   are followed without re-checking the destination. Treat the API as an
   internal service: put it behind a reverse proxy with TLS, and never expose it
   to the internet with a shared key.
2. **`/api/v1/health` and `/metrics` are unauthenticated.** That matches normal
   deployment practice for health checks and Prometheus scrapers, but it means
   version information and request metrics are readable by anyone who can reach
   the port.
3. **GeoIP uses `ip-api.com` over plain HTTP.** The provider's free tier does not
   serve HTTPS, so that response is not integrity-protected. It only ever feeds
   display fields (country, city, ISP, ASN) and never a security decision.
4. **WHOIS results are whatever the registry returns.** Registries disagree on
   formats; the module normalises the common fields and reports the rest as-is.
5. **The port scanner has no scope allow-list.** It scans exactly the host and
   ports you pass, but nothing in the code stops you from passing a host you do
   not own. That is an operator responsibility, stated in the README, the CLI
   `banner` command and the API description.
6. **The API has no per-user accounts.** One API key grants access to every
   endpoint; there are no roles. Run one instance per trust boundary.
7. **Scan results are not encrypted at rest.** The SQLite database holds the
   targets you scanned. Protect the file with filesystem permissions.
8. **No security review by a third party yet.** v0.1.0 was audited by its own
   maintainer with automated tooling (see [docs/AUDIT.md](docs/AUDIT.md)); it has
   not had an external penetration test.

## What the audit found and fixed before v0.1.0

Ten defects were found and fixed in the pre-release audit, two of them
security-relevant (stored XSS in generated reports, and SSRF exposure through the
API). Each has a regression test. The full list, with reproduction evidence, is
in [docs/AUDIT.md](docs/AUDIT.md).

## If you find a scan running somewhere it shouldn't

Jlila51 identifies itself in HTTP requests as `Jlila51-Framework/0.1`
(configurable via `network.user_agent`). If you see traffic from it against a
system you own and did not authorize, contact the operator; the tool cannot be
made to scan a range by itself, so someone pointed it at you.
