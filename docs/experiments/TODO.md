# Experiment to-do list

Experiments not yet run, and choices still open after a finished run. Past runs are in [LOG.md](LOG.md). Last updated 2026-11-27 (app 2.36.0, CLI 1.5.18).

Flag experiments need the developer-mode copy of the app ([reference/DEVELOPER_MODE.md](../reference/DEVELOPER_MODE.md)). App runs can be scripted with `tools/agy_drive.py`; capture a fresh config from the interface after changing a flag (run D1). Read context figures with `tools/agy_context.py`.

## Next

Nothing is planned right now. Every experiment that was listed here has been run; see [LOG.md](LOG.md).

## Decisions to make

- **A `write_file` rule for paths that must not be edited (run NW1).** `allowNonWorkspaceAccess` does not stop edits outside the workspace. Decide whether any path needs an `ask` or `deny` rule.
- **The live status and checklist tools (run F11).** `enable-list-plugin-accounts-tool` is now off. `enable-update-focus-tool` and `enable-update-steps-tool` off would save roughly another 800 tokens per call and remove the live status line and step checklist.
- **Stubs or `skills.json` `exclude` (run K5).** One `skills.json` can replace the eight stub skills in the app and the CLI, and it also reaches `automation`, `generative_ui` and `plugin`. The stubs are still what `install.sh` installs. Choose one; if `exclude`, decide which extra skills to hide.
- **`eager` for search-scrape tools (run E1).** `eager` stops parameter guessing at about 1.6K to 2.4K tokens per call for four tools. It is unset. Options: leave it off, or turn it on for the one or two tools used in most conversations.
- **`AGY_CLI_AUTO_COMPACT_OVERRIDE` (run CP1).** It works on any model, with a floor near 16.4K. It is not set. Decide whether to set an earlier compaction limit for the CLI, and at what value.
- **Developer-mode flag overrides for daily use (runs F1 to F3).** `enable-native-swarm`, `enable-work-efficiently-reminder` and `enable-marketplace-search-tool` off save about 4K tokens per call and stop the reminder, but only in the developer-mode copy. The overrides are stored; whether that copy is the app for everyday work is not recorded. The leftover `enable-context-usage-indicator` override (run F4) can be dropped.
- **The `lean` agent (runs A0, A1, R1, A2).** It works in the CLI and is slightly cheaper, but the app offers no way to make it the primary agent. Decide whether to install it for CLI use only.

## On hold

- **The candidate-rules A/B on larger, real tasks.** On three small tasks the thirteen candidate rules made no measurable difference (LOG.md, "Rules A/B test"). To be repeated with and without the rules on real, larger tasks from actual sessions, on long sessions or a large repository. `tests/ab/run_ab.py` takes the rules file with `--rules`.

## Not planned

- **`contextWindow` on Gemini 4 Argon:** the key is offered only for Argon, and Google's models page lists Argon for removal on 2026-11-30. The key is not in Google's docs.
- **The policy file (`admin_settings.json`):** any policy section hides Auto mode (runs C0, C1).
- **Benchmarking models against each other:** out of scope; the choice will be made from real tasks. `tests/ab/` can compare them if needed.
- **Gateway mode:** it needs your own model API keys.
- **Keeping developer mode across app updates:** setting the copy up again after an update is acceptable.
- **Cache expiry after an idle wait:** one uncached 142K-token call on Gemini Carbon was not reproduced (run F5) and is treated as a one-off.
