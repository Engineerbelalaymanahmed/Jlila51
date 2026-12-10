# Contributing to Jlila51

Thanks for taking the time. This guide covers the two things people actually
want to do: add a module, and add a plugin. Everything else is at the bottom.

## Ground rules

- **Defensive only.** No exploitation, credential theft, evasion, destructive
  requests, or internet-wide scanning. A pull request that adds any of those is
  closed regardless of quality.
- **No capability claims without tests.** If it is documented, it must be
  implemented and covered. Do not describe planned work in the README.
- **No fabricated evidence.** Do not paste invented command output, coverage
  numbers or screenshots into a PR.
- **One concern per pull request.** Bug fixes do not carry refactors.

## Set up

```bash
git clone https://github.com/Engineerbelalaymanahmed/Jlila51.git && cd Jlila51
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

Minimal Debian/Ubuntu images also need `libpango-1.0-0 libpangocairo-1.0-0
libgdk-pixbuf-2.0-0` for PDF reports.

## Before you open a pull request

```bash
pytest -q                                     # must pass; GUI tests run headless
ruff check . && ruff format --check .         # must be clean
mypy                                          # must be clean
bandit -r core api cli modules database reports utils gui -q   # must report nothing
```

Every new behaviour needs a test that fails without your change. A fix for a
reported defect should get a regression test named after the defect.

## Add a built-in module

1. Create `modules/<your_module>/` with `__init__.py`, `module.py` and a
   `README.md`.
2. Subclass `ModuleBase` from `core.module_base` and set the class attributes
   (`name`, `description`, `version`, `category`).
3. Implement `validate_target(target) -> bool` and `run(target, **options) ->
   ModuleResult`. Never call `run` directly from an interface: everything goes
   through `execute()`, which validates the target and contains exceptions.
4. Put anything that came from the network into `result.data`, and anything that
   is an assessment conclusion into `result.findings` as
   `{"title": ..., "risk": "info|low|medium|high|critical", "detail": ...}`.
5. Reuse `utils/validators.py` for target parsing, and add a rule to
   `reports/recommendations.py` if your finding needs specific advice.
6. Add a CLI command under `cli/commands/` if the module deserves one, plus
   tests: a happy path, an invalid target, and a failure path with mocked I/O.

Discovery is automatic: `ModuleLoader` finds any `ModuleBase` subclass in
`modules/<pkg>/module.py`, so no registry edit is needed.

### Active modules

Anything that sends traffic to the target must:

- be passive by default where possible, and act only on the exact host given;
- validate every numeric input (see the port scanner's `_normalize_ports`);
- have a timeout on every network call;
- document the authorization it requires in the module docstring and README.

## Add a plugin

A plugin lives outside the installed package, in `plugins/<name>/plugin.py`, and
is loaded at runtime by `PluginManager`. See `plugins/hash_calculator/` for a
complete working example: one file that defines both a `ModuleBase` subclass and
a `PluginBase` wrapper that registers it.

```python
from core.module_base import ModuleBase
from core.module_loader import ModuleLoader
from core.plugin_base import PluginBase, PluginMetadata


class MyModule(ModuleBase):
    name = "my_module"
    description = "..."
    category = "utility"

    def validate_target(self, target: str) -> bool: ...
    def run(self, target, **options): ...


class MyPlugin(PluginBase):
    metadata = PluginMetadata(name="my_plugin", version="0.1.0", author="you")

    def register(self, loader: ModuleLoader) -> None:
        loader.register_module(MyModule)
```

Rules: `plugin.py` must import cleanly, the plugin class must subclass
`PluginBase` and be defined in that file, and `validate()` must pass. A plugin
that raises is logged and skipped, so it cannot take the framework down — but it
also will not appear in `jlila51 plugin list`, so check the log.

## Style

- Python 3.11+, `from __future__ import annotations`, full type hints on public
  functions.
- Ruff with the repo config (`E`, `F`, `I`, `UP`, `B`, line length 100).
- Comments explain *why*, not *what*. If a decision is non-obvious, it belongs in
  `docs/ARCHITECTURE.md` too.
- Errors: raise the exceptions in `core/exceptions.py`; do not leak third-party
  exception types across a module boundary.

## Changing behaviour

Public API compatibility matters: CLI command names and flags, module `name`
values, `ModuleResult.data` keys, and REST response shapes. If something must
break, say so in the pull request, add a `CHANGELOG.md` entry under `Changed`,
and update the README.

## Security issues

Never in a public issue or pull request. See [SECURITY.md](SECURITY.md).

## License

Contributions are accepted under the MIT license (see [LICENSE](LICENSE)).
