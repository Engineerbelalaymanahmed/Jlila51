# Writing a Jlila51 Plugin

Any folder here containing a `plugin.py` file is loaded automatically whenever a command that uses `PluginManager` runs (e.g. `jlila51 modules`, `jlila51 run`, `jlila51 plugin list`) -- no framework reinstall required.

## Minimum requirements for `plugin.py`

1. One or more classes inheriting from `core.module_base.ModuleBase` (the exact same contract built-in modules use: `validate_target`, `run`).
2. One class inheriting from `core.plugin_base.PluginBase` that registers the module(s) above in `register()`.

## A complete, working example

See [`plugins/hash_calculator/plugin.py`](hash_calculator/plugin.py) -- a real, tested, working plugin, not just a theoretical example.

## Plugin lifecycle

1. `PluginManager` finds any folder containing `plugin.py`.
2. It loads that file dynamically (via `importlib`, not a normal `import` -- so it never needs to be part of the installed package).
3. It finds the `PluginBase` subclass inside and instantiates it.
4. It calls `validate(loader)` -- if this returns `(False, reason)`, the plugin is skipped. The default implementation checks that every declared `dependencies` entry is already a registered module.
5. It calls `register(loader)` -- this is where the plugin adds its module(s) to the framework's registry (`loader.register_module(...)`).
6. To unload at runtime: `unregister(loader)` then `cleanup()`.

Any failure at any of these steps (import error, missing PluginBase, failed validation) is logged as a warning and the plugin is skipped -- it never stops the rest of the framework from working.

## Security note

The same rules apply to every plugin as to the framework itself: defensive and analytical only. No exploitation, no malware, no password-cracking or privilege-escalation tooling.
