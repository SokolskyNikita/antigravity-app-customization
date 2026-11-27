# antigravity-app-customization

Customizations for Google Antigravity (the desktop app and the `agy` CLI) on this Mac. The main piece is **agy-guard**, a set of hooks that fix how the harness returns large or risky tool calls. How the harness behaves is in [docs/reference/HARNESS.md](docs/reference/HARNESS.md) and what was tested is in [docs/experiments/LOG.md](docs/experiments/LOG.md); read both before changing behavior. The setup in use and the reasons for it are in [docs/SETUP.md](docs/SETUP.md).

## Layout

- `gemini/` mirrors `~/.gemini/`; `install.sh` copies from it:
  - `gemini/config/hooks.json` and `gemini/config/hooks/` (`agy_guard.py`, `guard.json`): the agy-guard hooks.
  - `gemini/config/skills/`: `SKILL.template.md` and `names.txt`, one stub per name hiding that built-in skill.
  - `gemini/AGENTS.md`: the global rules (`~/.gemini/AGENTS.md`).
  - `gemini/config/agents/lean.md`: a custom agent with a tool allowlist; not installed.
- `install.sh global` installs the hooks, skill stubs and global rules into `~/.gemini/`; `install.sh project [DIR]` installs only the hooks into a project's `.agents/`. After editing anything in `gemini/`, run `./install.sh global`. Don't also install into this project's `.agents/`: both copies would run and every notice would be sent twice.
- `policy/admin_settings.json`: draft machine policy file (`/Library/Application Support/Antigravity/`); not installed. The policy file is out of scope here, because any policy section hides Auto mode: don't spend more work on it. `docs/reference/settings/ADMIN_SETTINGS.md` and `docs/reference/data/settings/admin-settings.json` stay as reference.
- `docs/`:
  - `SETUP.md`: the configuration in use and why.
  - `TUNING.md`: every useful lever, with a status (In use / Tested, not used / Untested / No effect).
  - `experiments/LOG.md`: one entry per experiment (question, method, result, decision), keyed by run ID. `experiments/TODO.md`: planned experiments.
  - `reference/HARNESS.md`: how the harness behaves, by topic.
  - `reference/`: `README.md` (index), `HARNESS.md`, `TOOLS.md` (model tools), `FEATURE_FLAGS.md`, `DEVELOPER_MODE.md` (flag overrides, updater) and `LOCAL_API.md` (the local API methods this repo's tools use).
  - `reference/settings/`: `README.md` (overview and shared notes), one page per settings file (`CONFIG.md`, `CLI.md`, `MCP_CONFIG.md`, `HOOKS.md`, `SKILLS.md`, `PLUGINS.md`, `CUSTOM_AGENTS.md`) and `ADMIN_SETTINGS.md` (the machine policy file; hand-written).
  - `reference/data/`: `feature-flags.json` and, in `settings/`, one JSON file per settings file (`index.json` lists them and holds the notes that apply to all) plus `admin-settings.json`, one record per flag or key with a usefulness rating; `local-api.json`, one record per local API method. The app version is in each file's `about`. `FEATURE_FLAGS.md`, the settings pages and `LOCAL_API.md` are generated from them.
  - `reference/data-inaccessible/`: the flag and settings records that are Google-internal only or read by no code, in the same shape. The generated pages leave them out and only say that they exist; don't list them in any Markdown file.
- `tests/test_guard.py`: simulated hook input and output. `tests/fixtures/`: files for live tests.
- `tests/ab/`: `run_ab.py` A/B-tests a rules file (`--rules`) through the CLI on a repository built by `build_fixture.py`; each experiment's rules and results go in `runs/<date>/`.
- `tools/lsrpc.py`: calls the running app's local API (module and command line). `tools/agy_context.py`: context breakdown for an app conversation, built on `lsrpc`. `tools/agy_drive.py`: starts and runs an app conversation through the same API, reusing the config the interface last sent (`docs/reference/HARNESS.md`, "Driving the app from a script").
- `tools/docgen/`: `flags_md.py`, `settings_md.py` and `local_api_md.py` write `FEATURE_FLAGS.md`, the pages in `settings/` (all but `ADMIN_SETTINGS.md`) and `LOCAL_API.md` into `docs/reference/` from `docs/reference/data/`; edit the JSON, then rerun them. `split_inaccessible.py` moves internal-only and unread records from `data/` to `data-inaccessible/`; run it before the generators when records were added. `json_tree.py` nests flat `a.b[].c` key records into the tree the settings JSON files use.
- `internals/` (git-ignored, so only present on the owner's machine): check whether it exists before working on local settings. `internals/INSTALLED.md` lists what is installed on this Mac, with local paths, backups and how to undo each change; update it when something is installed, changed or removed. `internals/GLOBAL_RULES_LOCAL.md` holds the part of the global rules that is installed locally but not published; re-add it after `./install.sh global`. The folder also holds private research material and earlier copies of the docs. Never commit it or link to it from tracked files.
- `README.md`: the short human-facing overview.

## Working here

- Run `python3 -m unittest discover -s tests` after any change to `agy_guard.py`.
- A simulated pass is not enough for a new hook behavior. Confirm it live in this folder with `agy -p "<prompt>" --sandbox --output-format json` (add `--settings '{"permissions":{"allow":["mcp(search-scrape/*)"]}}'` when the run needs MCP; `--mode auto` is not available on this account), then read the transcript under `~/.gemini/antigravity-cli/brain/<conversation>/.system_generated/logs/`.
- After a live run: add an entry to `docs/experiments/LOG.md` with a run ID and a Decision line, update the fact in `docs/reference/HARNESS.md`, update the Status in `docs/TUNING.md` if it changed, and move or remove the item in `docs/experiments/TODO.md`.
- Update `docs/SETUP.md` when what is installed changes.
- Markdown: one line per paragraph, list item or table row; don't hard-wrap prose (`.markdownlint.json` turns the line-length rule off). Keep a blank line around headings, tables, code blocks and lists. Documentation file names are all caps (`FEATURE_FLAGS.md`, `settings/HOOKS.md`). Table delimiter rows are written `| --- | --- |`. `markdownlint README.md AGENTS.md docs` must pass.

## Rules

1. Hooks fail open. On any error the tool call must run exactly as the model asked.
2. A hook cannot change a tool's result. Shrink a call with `PreToolUse` `overwrite`, or add a message with `PreInvocation`; don't design anything that needs to rewrite output.
3. Notices to the model follow cm-proxy's wording (a proxy that spills oversized Codex output the same way): a `<persisted-output>` block with the size, the limit, the file path and a retrieval hint. Limits are never time-based; a model waits those out.
4. Don't patch the installed `Antigravity.app` in `/Applications`, and don't proxy its model traffic. Google's terms treat third-party access with an Antigravity login as grounds for suspension. Research uses a private copy of the app (`docs/reference/DEVELOPER_MODE.md`).
5. Check Antigravity facts against the live docs (`https://antigravity.google/docs/<page>.md`, index at `https://antigravity.google/llms.txt`) or the app itself. The docs lag the app: they name the read tool `view_file`, while the app sends `read_file`.
6. For web research use the search-scrape MCP, not `search_web`; use `gh` for GitHub.
7. Document what a setting does and how to configure it. Don't record how Google's side observes, authenticates or meters the client, and don't keep binary-reading notes or tools in this repo.
