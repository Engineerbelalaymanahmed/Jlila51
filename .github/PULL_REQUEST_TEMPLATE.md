# Pull request

## What this changes

<!-- One or two sentences. Link the issue it closes, if there is one. -->

Closes #

## Type

- [ ] Bug fix
- [ ] New module
- [ ] New capability in an existing module
- [ ] Interface change (CLI / API / GUI)
- [ ] Documentation
- [ ] Build, CI or dependency change

## Checklist

- [ ] `pytest` passes locally, and new behaviour has a test that fails without this change.
- [ ] `ruff check .` and `ruff format --check .` are clean.
- [ ] `mypy` is clean.
- [ ] `bandit -r core api cli modules database reports utils gui -q` reports nothing new.
- [ ] No secrets, tokens, private keys, scan output or personal data are included.
- [ ] Public API compatibility preserved, or the break is documented below and in `CHANGELOG.md`.
- [ ] Docs updated (`README.md`, `docs/ARCHITECTURE.md`) when behaviour or design changed.

## Safety

- [ ] Any new active capability (anything that sends traffic to a target) is passive by default, has an explicit scope restriction, and documents the authorization it requires.
- [ ] Nothing here adds exploitation, credential theft, evasion, or internet-wide scanning.

## Breaking change?

<!-- "No", or: what breaks, who it affects, and how to migrate. -->

No

## Evidence

<!-- Command output, screenshot, or test name that shows the change working. -->
