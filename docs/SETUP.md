# The setup in use, and why

What runs on top of Google Antigravity (desktop app 2.36.0 and `agy` CLI 1.5.18) as of 2026-11-27, and the measured problem each piece solves. Everything here applies to both the app and the CLI unless a row says otherwise.

| Piece | What it does | Why | Where it is configured |
| --- | --- | --- | --- |
| agy-guard: read cap | A `read_file` call over 20,000 characters is narrowed to a 2,000-character preview; the model is told the size, the path and how to read a range. | The harness lets one read return up to 46,080 bytes, and reads run in parallel: twelve 31 KB reads in one step added 185K tokens ([run T8](experiments/LOG.md)). | `guard.json`: `read_cap`, `threshold_chars`, `preview_chars` |
| agy-guard: MCP notice | When the harness saves a large MCP result to disk, the model also gets a 2,000-character preview of the saved file and a retrieval hint. | Over about 10 KB the harness shows the model one line with a path and no preview, so the model re-runs the call or loads the whole file. | `guard.json`: `mcp_notice`, `mcp_spill_bytes`, `preview_chars` |
| agy-guard: search block | `search_web` is denied, with a pointer to the search-scrape MCP and `gh`. | `search_web` returns a model-written summary, not the page, and the model prefers it over an MCP search tool when both exist ([run T2](experiments/LOG.md)). | `guard.json`: `block_search_web`, `search_web_message` |
| agy-guard: bypass ask (off) | Off since 2026-11-30: a `run_command` that asks to run outside the terminal sandbox goes to Auto's own review instead of to you. | With it on, every `ssh` call prompted: SSH never works inside the sandbox, and the Always Allow choice the prompt offers covers only that exact command line, so it never matched the next call. | `guard.json`: `ask_on_sandbox_bypass` (`false`), `sandbox_bypass_decision` (`ask` or `force_ask`) |
| Hidden built-in skills | Eight built-in skills (`mcp-app-development`, `migrate-agent-settings`, `migrate-workflows`, `permissioned-github`, `swarm_monitor`, `swarm_narrator`, `swarm_pane`, `ui-plugin-navigation`) are replaced by stubs with `disable-model-invocation: true`, which removes them from the model's skill list. | The 16 built-in skill descriptions cost about 2.3K tokens in every app conversation and cannot be deleted; with the stubs the built-ins cost about 1.6K. | `~/.gemini/config/skills/<name>/SKILL.md`; names in `gemini/config/skills/names.txt` |
| Global rules | Rules sent in every conversation (sections below). | The default system prompt has two behavioural rules and batching advice, and nothing on research sources, reading large output, the sandbox or verification. | `~/.gemini/AGENTS.md` (source `gemini/AGENTS.md`) |
| Permission grant: `read_url(*)` | Opens the sandbox to the web through its local proxy, so `curl`, `npm`, `pip` and `git` over HTTPS work sandboxed. Raw sockets, DNS, SSH and `localhost` stay blocked. | The sandbox has no network by default, so every download needed a bypass ([run W1](experiments/LOG.md)). | `config.json`: `userSettings.globalPermissionGrants.allow` |
| Permission grant: `read_file(...)` | Makes the folders that hold my projects readable from the sandbox. | Commands that read a sibling project otherwise fail inside the sandbox and retry outside. | Same list |
| Permission `ask` rules for a forced `git push` | A `git push` with `--force` or `-f` among its first four arguments asks first, although `git push` is allowed. | `command(git push)` lets every push run outside the sandbox without a prompt; a forced one can destroy remote history. Rules match word by word, so there is one rule per position ([run PR3](experiments/LOG.md)). | `userSettings.globalPermissionGrants.ask` in `config.json` |
| Permission grant: `read_file(~/.zshenv)` and `read_file(~/.local/share/agent-compat)` | Lets the sandboxed shell load its startup file and the GNU tool shims. | Without them the sandbox cannot read either, so `zsh` silently runs without the bash-like options and with the BSD `sed`, `grep`, `stat` and `date` ([runs Z1 to Z3 and ZA2](experiments/LOG.md)). | Same list, and the CLI's `settings.json` |
| Permission grant: `command(...)` | `gh`, `git push`, `git fetch`, `git pull`, `curl`, `npm install` and `cargo fetch` may run outside the sandbox without a prompt. | `gh` and `git push` cannot read their credentials inside the sandbox ([run X2](experiments/LOG.md)); the grant removes the prompt on the retry. | Same list |
| Permission grant: `mcp(search-scrape/*)` | search-scrape MCP calls run without a prompt. | It replaces `search_web`, so it is called often. | Same list |
| Terminal sandbox on, Auto preset | Commands run sandboxed; the Auto preset decides what needs approval. | The sandbox is what makes the grants above safe to leave on. | App Settings (stored in `config.json`) |
| Swarm plugin off | Hides the Swarm plugin. The `swarm` tool itself stays. | Not used here. It saves no tokens; removing the tool needs the flag override below. | `config.json`: `plugins.swarm.enabled: false` |
| Browser JS execution policy | The browser agent runs page JavaScript without asking (default: always ask). | Fewer prompts during browser tasks. | `config.json`: `browserJsExecutionPolicy: BROWSER_JS_EXECUTION_POLICY_TURBO` |
| Scheduled update checks off | The app does not check for updates on a schedule; "Check for Updates" in the menu still works. | An update replaces the whole app bundle, including the developer-mode copy's wrapper. | `app_storage.json`: `autoCheckForUpdates: "false"` |

`guard.json` is `~/.gemini/config/hooks/guard.json`, `config.json` is `~/.gemini/config/config.json`, and `app_storage.json` is in `~/Library/Application Support/Antigravity/`. Every hook fails open: on any error the tool call runs as the model asked.

The global rules, one line per section:

- **Research**: search-scrape for the web, `gh` for GitHub, cite the page actually read.
- **Tools and context**: read an MCP tool's schema before the first call; search or range-read a saved result instead of re-running the call; count and filter in a command.
- **Sandbox**: run what never works inside (`localhost`, SSH, raw sockets, DNS, `gh`, `git push`, `ps`) outside on the first try; for anything else retry outside only after a permission or network error the sandbox caused; say so either way.
- **Shell**: portable globs, fail-closed loops, heredocs for long scripts, background anything slow.
- **Finishing**: run the full test suite before saying done; report failures and skipped checks plainly.

## In the developer-mode copy only

A private copy of the app runs its server with developer mode, which lets boolean feature flags be overridden ([reference/DEVELOPER_MODE.md](reference/DEVELOPER_MODE.md)). The installed app ignores these overrides.

| Override | Effect | Tokens saved per call |
| --- | --- | --- |
| `enable-native-swarm: false` | Removes the `swarm` tool | About 1.7K (tools 9.1K to 7.4K) |
| `enable-work-efficiently-reminder: false` | Stops the "work efficiently" reminder message after single-call steps | One system message per reminder |
| `enable-marketplace-search-tool: false` | Removes the `search_marketplace` tool and the featured-plugins list | About 2.3K |
| `enable-browser-subagent-auto-invoke: false` | Drops the app's browser subagent; page reads go through search-scrape | About 1.4K ([run F7](experiments/LOG.md)) |
| `enable-run-workflow-tool: false` | Removes the `run_workflow` tool, which the model never chose | About 0.5K ([run F8](experiments/LOG.md)) |
| `enable-list-plugin-accounts-tool: false` | Removes a tool that only matters with plugins installed | About 0.2K |
| `enable-cost-accumulator: true` | Adds a token and cost panel under each reply | None; it costs no context ([run F12](experiments/LOG.md)) |

With all seven, a new conversation's first call is 10,611 tokens, against 14,390 in the installed app ([run F14](experiments/LOG.md)).

With these set, a new conversation's first call was 18.6K tokens.

## Considered and not used

- **Machine policy file** (`policy/admin_settings.json`): it can remove `swarm` and the marketplace, but any policy section hides Auto mode.
- **`lean` custom agent** (`gemini/config/agents/lean.md`): its body replaces the default system prompt and it sees no built-in skills, for a small saving (90K against 95K tokens on one fix, [run R1](experiments/LOG.md)).
- **Thirteen candidate rules** (read code in ranges, unique edit targets and so on): no measurable difference in the A/B test of 2026-11-27.
- **Time-based read limits**: the model waits them out. An earlier 48 KB per 20 seconds limit was beaten with timers.
- **Prompt hooks** (`"type": "prompt"`): they need the flag `enable-generative-hooks`, and without it every matching tool call fails instead of running ([run H1](experiments/LOG.md)).
- **`eager` MCP tools**: they stop parameter guessing but add 1.6K to 2.4K tokens to every call ([run E1](experiments/LOG.md)); the global rule to read the schema first does the same job.

## More

- [TUNING.md](TUNING.md): everything else that can be changed, with its status.
- [experiments/LOG.md](experiments/LOG.md): the evidence, one entry per run.
