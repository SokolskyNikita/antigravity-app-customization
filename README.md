# antigravity-app-customization

Customizations for Google Antigravity (the desktop app and the `agy` CLI) on macOS, with the measurements behind them.

## What it changes

The main piece is **agy-guard**, a set of hooks:

- **Read cap**: a `read_file` call over 20,000 characters is narrowed to a 2,000-character preview, and the model is told where the full file is.
- **MCP notice**: when the harness saves a large MCP result to disk and shows the model only a path, the model also gets a preview of the file.
- **Search block**: `search_web` is denied, with a pointer to the search-scrape MCP and `gh`.
- **Bypass ask** (off by default): a command that asks to run outside the terminal sandbox asks you first. Turn on with `ask_on_sandbox_bypass` in `guard.json`.

Every hook fails open: if anything goes wrong, the tool call runs as the model asked.

Alongside the hooks:

- **Hidden skills**: stubs that take eight unused built-in skills out of the model's skill list.
- **Global rules**: a short `AGENTS.md` for every conversation, covering research, large output, the sandbox, the shell and finishing.
- **Permission grants**: the sandbox reaches the web through its proxy, and a few commands (`gh`, `git push`, `curl` and others) run without a prompt.

## What can be tuned

Each mechanism is listed in [docs/TUNING.md](docs/TUNING.md) with what was tried and whether it is in use.

- **Hooks**: deny, ask about or shrink a tool call, or add a message for the model.
- **Rules**: global and per-project `AGENTS.md` files sent in every conversation.
- **Permission grants**: allow rules for commands, files, URLs and MCP tools.
- **MCP config**: which servers load, and which tools get their schema in every call.
- **Skills**: add your own, or hide built-in ones.
- **Custom agents**: an agent file with its own prompt and tool allowlist.
- **Settings files and feature flags**: the app's and the CLI's settings keys, and the on/off flags that developer mode can override.

## Install

```bash
./install.sh global
```

Installs the hooks into `~/.gemini/config/` (every project, app and CLI) and the stubs that hide eight built-in skills. `./install.sh project [DIR]` installs the hooks for one project only. `./install.sh uninstall global` removes them. Settings are in `~/.gemini/config/hooks/guard.json`.

`./install.sh global` also copies the global rules, `gemini/AGENTS.md`, to `~/.gemini/AGENTS.md`, keeping a different existing file as `AGENTS.md.bak`. Uninstalling leaves the rules in place.

## Test

```bash
python3 -m unittest discover -s tests
```

## Where to look

| Question | File |
| --- | --- |
| What do you run and why? | [docs/SETUP.md](docs/SETUP.md) |
| What else can I change? | [docs/TUNING.md](docs/TUNING.md) |
| What was tested and what happened? | [docs/experiments/LOG.md](docs/experiments/LOG.md) |
| What is planned? | [docs/experiments/TODO.md](docs/experiments/TODO.md) |
| How does the harness behave? | [docs/reference/HARNESS.md](docs/reference/HARNESS.md) |
| Full lists (flags, settings, policy file, tools, developer mode, local API) | [docs/reference/](docs/reference/README.md) |
| Rules for coding agents | [AGENTS.md](AGENTS.md) |

Measured on app 2.36.0 and CLI 1.5.18 on 2026-11-27. Google's docs at [antigravity.google/docs](https://antigravity.google/docs) are the authority where they cover something.
