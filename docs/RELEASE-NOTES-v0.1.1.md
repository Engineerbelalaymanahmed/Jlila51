# Release notes — Jlila51 v0.1.1

Released 2026-12-10. Follow-up to v0.1.0 covering two points raised while
verifying that release. There is no change to any module, CLI command, REST
endpoint, report format or stored data: existing sessions, API keys and reports
keep working as they are.

## What changed

### No private keys in the repository

v0.1.0 shipped four PEM files under `tests/fixtures/` that the TLS regression
tests loaded: a self-signed certificate and key, and an expired certificate and
key. They were throwaway localhost certificates created for those tests, and
they granted nothing, but a public security project should not carry private
keys at all.

They are gone. The tests now generate a throwaway localhost certificate into a
temporary directory at run time, so the coverage is the same: one case against a
certificate that does not validate, one against a certificate that has expired.

### `jlila51 --version`

The CLI has a new `--version` (`-V`) flag that prints the framework version and
exits. It runs before configuration and logging are loaded, so it works in a
directory with no `config/config.yaml`.

The version is read from the installed package metadata with
`importlib.metadata`, which means `pyproject.toml` is the only place a release
version is written. `core/version.py` keeps a constant fallback for the case
where the code is run from a source tree that was never installed.

## Verification

- 157 tests pass on Python 3.11.18 and on Python 3.12.16; coverage 86% (gate 80%).
- `ruff check`, `ruff format --check`, `mypy` (47 files), `bandit` (0 issues) and
  `pip-audit` (no known vulnerabilities) are clean on both interpreters.
- A pattern scan over the whole tree finds no private key, token or password.
- CI runs the same steps on both interpreters; the workflow is unchanged from
  v0.1.0 apart from this release's commit.

## Upgrade

Nothing to do beyond installing the new version. `pip install -e ".[dev]"` or
`pip install .` from the v0.1.1 tag is enough; no migration, no schema change.
