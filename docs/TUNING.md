# Tuning levers

Every lever found so far that can change what the Antigravity harness sends to the model, how often it asks, or how the agent works, with what each buys, what it costs and whether it is in use on this Mac. Figures are from app 2.36.0 and `agy` CLI 1.5.18 on 2026-11-27, Gemini 4 Neon Medium. The config actually in use is explained in [SETUP.md](SETUP.md); how the harness behaves is in [reference/HARNESS.md](reference/HARNESS.md).

Status values:

- **In use**: installed on this Mac.
- **Tested, not used**: works; the row says why it isn't installed.
- **Untested**: rated useful from the code or docs, not run.
- **No effect**: tested, does nothing.

Evidence is a run ID in [experiments/LOG.md](experiments/LOG.md), or "code" when it was only read in the app or CLI code.

## Biggest wins

Ordered by size: token savings first, then behaviour changes.

| Lever | Mechanism | Measured effect | Status |
| --- | --- | --- | --- |
| Read cap | agy-guard hook | A large `read_file` returns a 2,000-character head instead of up to 46,080 bytes. Uncapped, twelve 31 KB reads in one step added 185K tokens (about 15K each) | In use |
| `excludeDefaultComponents: true` | Custom agent | First call 8,530 to 5,105 tokens (about 3.4K less) | Tested, not used |
| `tools` allowlist (`lean` agent) | Custom agent | First call 11.9K to 8.7K tokens (about 3.2K less); no `swarm`, `search_web` or marketplace tools | Tested, not used |
| `enable-marketplace-search-tool` off | Feature flag | About 2.3K tokens less per conversation | In use (developer-mode copy only) |
| `enable-native-swarm` off | Feature flag | About 1.7K tokens less on every call (Tools 9.1K to 7.4K) | In use (developer-mode copy only) |
| Shadow skill stubs | Skills | Eight built-in skills leave the list; built-in skills go from about 2.3K to about 1.6K tokens in the app | In use |
| `read_url(*)` | Permission grant | `curl`, `npm`, `pip` and `git` fetches over HTTPS reach the web from inside the sandbox on the first try | In use |
| `search_web` block | agy-guard hook | The model searches and reads real pages through search-scrape instead of getting a model-written digest | In use |
| `AGY_CLI_AUTO_COMPACT_OVERRIDE` | CLI variable | Compaction at a limit you choose instead of 512K; at 22,000 the next call fell from 21.1K to 12.7K tokens | Tested, not used |

## Hooks

agy-guard is `gemini/config/hooks/agy_guard.py`, registered in `gemini/config/hooks.json`; its switches are in `guard.json`. See [reference/HARNESS.md](reference/HARNESS.md), "agy-guard" and "What hooks can and cannot do".

| Lever | What it changes | Measured effect | Cost or catch | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| Read cap (`read_cap`, `threshold_chars` 20000, `preview_chars` 2000) | A `read_file` over 20,000 characters is narrowed to a 2,000-character head, with a notice giving the path | On a 36 KB file: a preview of lines 1-19, then three bounded reads and a correct answer | The model must page or `grep` for the rest; adds a few calls | In use | [L1](experiments/LOG.md), [L7](experiments/LOG.md), [T8](experiments/LOG.md) |
| MCP notice (`mcp_notice`, `mcp_spill_bytes` 10240, `preview_chars`) | When the harness spills an MCP result to a file, adds a notice with a 2,000-character preview | On a 15 KB scrape the harness returned only a path; with the notice the model grepped the saved page | Not a cap: a result under the harness limit (about 10 KB) comes back whole | In use | [L2](experiments/LOG.md) |
| Search block (`block_search_web`) | Denies `search_web` and points to search-scrape and `gh` | The model read the search-scrape schemas, searched and scraped, and said the hook had blocked `search_web` | Needs an MCP search server; costs one denied call when the model tries | In use | [L5](experiments/LOG.md), [T2](experiments/LOG.md) |
| Bypass ask (`ask_on_sandbox_bypass`, `sandbox_bypass_decision`: `ask` or `force_ask`) | A `run_command` with `BypassSandbox` asks the user first | `ask` prompts only when no grant covers the command; "always in this conversation" silences it. `force_ask` prompts regardless | Headless CLI runs cannot prompt, so the call is denied. Commands that never work sandboxed (`ssh`) prompt on every call, since an Always Allow grant covers only the exact command line | Tested, not used: off since 2026-11-30, Auto reviews bypasses instead | [Q1](experiments/LOG.md), [L3](experiments/LOG.md), [L4](experiments/LOG.md) |
| Hook `timeout` (5 s in `hooks.json`) | Limits how long a hung hook can stall a turn | Not measured | None | In use | code |
| Prompt hooks (`"type": "prompt"`, `model`: `inherit`, `flash`, `pro`, `flash_lite`) | A model decides allow or deny for each matching call | With `enable-generative-hooks` on, a `flash_lite` gate denied one command and allowed another, adding about 0.4 to 0.5 s per call | Needs developer mode. With the flag off every matching call fails, so it is not fail-open | Tested, not used | [H1](experiments/LOG.md) |
| `PostToolUse` `overwriteResult` | Meant to rewrite a tool's result | Result unchanged in every form tried | None | No effect | [H2](experiments/LOG.md) |
| `SessionStart`, `PostInvocation`, `Stop` events | Inject context at the start, audit a model turn, or keep the agent going until a check passes | Not measured | `Stop` is easy to loop | Untested | code |

## Global rules

`gemini/AGENTS.md`, installed as `~/.gemini/AGENTS.md`. Rules load in the app, the CLI, subagents and custom agents, and survive compaction.

| Lever | What it changes | Measured effect | Cost or catch | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| Global rules file | Standing instructions: research through search-scrape and `gh`, read an MCP schema before the first call, search saved output instead of re-reading, bypass the sandbox only for sandbox failures, run the full suite | Without the schema rule the model guessed MCP parameter names; with a rule against `search_web` it skipped the tool unprompted. Rules held inside a subagent and after compaction | About 770 tokens on every call | In use | [T1, T1b](experiments/LOG.md), [L3](experiments/LOG.md), [T8](experiments/LOG.md), [T9](experiments/LOG.md), [A1](experiments/LOG.md) |
| Thirteen candidate coding rules (read in ranges, unique edit targets, batch reads and others) | Extra rules on how to read and edit code | No measurable difference over 12 runs: same pass rate, step count and reminders; tokens within noise | More rules text on every call | No effect | [run A/B](experiments/LOG.md) |

## Permissions and sandbox grants

Allow rules live in `~/.gemini/config/config.json` (`userSettings.globalPermissionGrants.allow`, read by the app and the CLI) and in the CLI's `~/.gemini/antigravity-cli/settings.json` (`permissions.allow`, CLI only). See [reference/HARNESS.md](reference/HARNESS.md), "Sandbox, network and permissions". On Gemini 4 models, commands on the built-in allowlist (`cat`, `grep`, read-only `git` and similar) are not reviewed; an off-list or chained command adds about 0.4 to 0.9 s and a sandbox bypass about 2 to 5 s ("Monitor chain").

| Lever | What it changes | Measured effect | Cost or catch | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| `read_url(*)` | Opens the sandbox to any domain through its local proxy | Proxy-aware tools (`curl`, `gh`, `npm`, `pip`, `git` over HTTPS) work sandboxed | Raw sockets, DNS, SSH and `localhost` stay blocked | In use | [W1](experiments/LOG.md) |
| `read_url(<domain>)` plus `read_file(~/.config/gh)` | Lets `gh` run fully inside the sandbox | `gh` ran sandboxed on the first try | Makes the `gh` credentials readable to every sandboxed command | Tested, not used: `~/.config/gh` is deliberately kept unreadable | [N1](experiments/LOG.md), [S1 to S3](experiments/LOG.md) |
| `command(...)` for `gh`, `git push`, `git fetch`, `git pull`, `curl`, `npm install`, `cargo fetch` | Removes the approval prompt when the command retries outside the sandbox | No prompt on the bypass; agy-guard's `ask` honours the grant | Does not skip the sandbox: the command fails inside first, then retries, and each bypass adds about 2 to 5 s | In use | [P1](experiments/LOG.md), [Q1](experiments/LOG.md), [X2](experiments/LOG.md) |
| `read_file(<project folders>)` | Makes the folders that hold your projects readable inside the sandbox | A granted folder was read inside the sandbox; without the grant the read failed | None | In use | [SH1](experiments/LOG.md) |
| `read_file(~/.zshenv)`, `read_file(~/.local/share/agent-compat)`, `read_file(~/.cargo/env)` | Lets sandboxed `zsh` load its startup file and the GNU tool shims | Bash-like shell options and the `sed`/`grep`/`stat`/`date` shims work in the sandbox | The app reads grants only from `config.json`, so the first two are set there too | In use (CLI and app) | [Z1 to Z3](experiments/LOG.md), [ZA2](experiments/LOG.md) |
| `permissions.ask` and `deny` rules (`globalPermissionGrants.ask` / `deny` in the app) | Forces a prompt on, or blocks, chosen commands under a broader allow rule | Deny beats ask, ask beats allow, inside the sandbox too. Rules match word by word, so a flag needs one rule per position | In headless runs an `ask` match ends the run | In use: eight `ask` rules for a forced `git push` | [PR1](experiments/LOG.md), [PR2](experiments/LOG.md), [PR3](experiments/LOG.md) |
| `mcp(search-scrape/*)` | Pre-approves the MCP server's tools | Headless CLI runs can call MCP tools; without it they are auto-denied | None | In use | [L2](experiments/LOG.md), [L5](experiments/LOG.md) |
| `read_url(localhost)` and port variants | Meant to reach local dev servers from the sandbox | HTTP 403 "Port N not allowed" on every port and spelling | Local servers need a sandbox bypass | No effect | [X1](experiments/LOG.md) |
| `ask` and `deny` rules | Force a prompt on, or hard-block, chosen commands under broad allow rules | Not measured | None known | Untested | code |

## MCP config

`~/.gemini/config/mcp_config.json`. By default an MCP tool costs about 150 tokens because its schema stays on disk and the model calls it through `call_mcp_tool`.

| Lever | What it changes | Measured effect | Cost or catch | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| `mcpServers.<name>.tools.<tool>.eager: true` | Sends the tool's full schema as a native tool on every call | The model used the right parameter name on the first try | Four eager search-scrape tools: first call 11.7K to 13.3K tokens in the CLI, Tools 7.4K to 9.8K in the app | Tested, not used: the global rule to read the schema first does the job for less | [E1](experiments/LOG.md) |
| `mcpServers.<name>.enabledTools` / `disabledTools` | Chooses which of a server's tools the agent sees | Not measured | None known | Untested | code |
| `mcpServers.<name>.disabled` | Drops a server's tools and prompt listing without deleting its config | Not measured | None | Untested | code |
| `mcpServers.<name>.tools.<tool>.background` | Runs a slow tool as a background task | Not measured | None known | Untested | code |

## Skills

Sixteen built-in skills cost about 2.3K tokens per app conversation, about 80 tokens each. See [reference/HARNESS.md](reference/HARNESS.md), "Built-in skills".

| Lever | What it changes | Measured effect | Cost or catch | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| Shadow stubs (`~/.gemini/config/skills/<name>/SKILL.md` with `disable-model-invocation: true`) | A same-named stub replaces a built-in skill and leaves the model's list | Eight skills hidden; the app's Skills group is 2,068 tokens with 7 built-ins left | One folder per skill. Six of the eight names never reach the CLI anyway | In use | [D2](experiments/LOG.md), [K0](experiments/LOG.md) |
| `exclude` in `~/.gemini/config/skills.json` or `.agents/skills.json` | Hides skills by folder name, built-in and `~/.agents/skills` ones included | Same list as the stubs; also reaches `automation`, `generative_ui` and `plugin`. Ten names: first call 12,791 to 12,630 tokens | None found | Tested, not used: the stubs were already installed; one file could replace them | [K1 to K3](experiments/LOG.md), [K5](experiments/LOG.md) |
| `userSettings.disableDefaultCustomizations: true` | Meant to drop built-in customizations | Every built-in skill stayed; first call cost the same | None | No effect | [K4](experiments/LOG.md) |
| `plugins.swarm.enabled: false` | Turns the Swarm plugin off | The plugin is hidden but the `swarm` tool (1,757 tokens) stays | None | No effect (set here anyway) | [run PL0](experiments/LOG.md) |

## Custom agents

A file in `~/.gemini/config/agents/` or `.agents/agents/`, chosen with `agy --agent <name>`. The repo's example is `gemini/config/agents/lean.md`; it is not installed. All rows share one catch: the agent's Markdown body replaces the default system prompt and the agent sees no built-in skills, and none of this was tried in the app. See [reference/HARNESS.md](reference/HARNESS.md), "Custom agent front matter".

| Lever | What it changes | Measured effect | Cost or catch | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| `tools` allowlist | Only the listed tools (plus MCP tools) are sent | No `swarm`, `search_web`, `search_marketplace` or `list_plugin_accounts`. On a real fix: first call 8.7K against 11.9K, 90K against 95K tokens in total, same result | Listing an MCP tool name or an unknown name stops the agent from starting | Tested, not used | [A1](experiments/LOG.md), [R1](experiments/LOG.md) |
| `excludeDefaultComponents: true` | Drops the built-in prompt sections: skills, rules, the MCP server list, guidelines | First call 8,530 to 5,105 tokens | Global rules go too; the agent body must carry everything | Tested, not used | [A1](experiments/LOG.md) |
| `inheritScopes: none` | Drops global rules and MCP | First call 8,530 to 7,512 tokens | `~/.agents/skills` stay; cannot be combined with `inheritCustomizations` | Tested, not used | [A1](experiments/LOG.md) |
| `inheritCustomizations: false` | Drops global rules; skills and MCP stay | First call 8,530 to 7,764 tokens | Loses the rules that steer research and sandbox use | Tested, not used | [A1](experiments/LOG.md) |
| `inheritMcp: false` | Drops `call_mcp_tool` | First call 8,530 to 8,273 tokens | No MCP in that agent | Tested, not used | [A1](experiments/LOG.md) |
| `hooks`, `rules`, `skills` path lists | Scope hook files, rule files or skills to one agent | Not measured | None known | Untested | code |
| `commandExecutionPolicy` | Per-agent command approval and sandbox policy | Not measured | None known | Untested | code |
| `model` (`inherit`, `flash`, `pro`, `flash_lite`) | Runs a helper agent on a cheaper tier | Not measured | None known | Untested | code |

## Settings files

`~/.gemini/config/config.json` (`userSettings`, app and partly CLI) and `~/.gemini/antigravity-cli/settings.json` (CLI only). Permission rules are covered above. Edit `config.json` with the app quit.

| Lever | What it changes | Measured effect | Cost or catch | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| `userSettings.permissionPreset` (Auto) | How often the app asks before commands and edits; Auto also sandboxes commands | In Auto a file outside the workspace was read with no prompt | Auto is hidden whenever a policy file is present | In use | [O1](experiments/LOG.md) |
| `userSettings.enableTerminalSandbox` | The app's sandbox switch | Print-mode CLI runs sandbox every command whatever this or the CLI's own key says | Under Auto the preset decides; leave it true | In use | [SH1](experiments/LOG.md) |
| `userSettings.browserJsExecutionPolicy: BROWSER_JS_EXECUTION_POLICY_TURBO` | The browser agent runs page JavaScript without asking (default asks each time) | Not measured | Page scripts run unreviewed | In use | code |
| `userSettings.orchestratorExecutorModel` | Persistently moves execution to another model and its quota group | Not measured | The model picker does the same per conversation | Untested | code |
| `userSettings.shellSetupScript` | Sets `PATH` or environment once for app agent commands | Not measured | Its Settings row is hidden on this account | Untested | code |
| `proxy.address` in `config.json` | One proxy for the app server's outgoing HTTP | Not measured | Works without a policy section | Untested | code |
| CLI `toolPermission` (`proceed-in-sandbox`, `always-proceed`) | How often the CLI stops for approval | Not measured | Pair `always-proceed` with `deny` rules | Untested | code |
| CLI `agentMode` (`accept-edits`) | Cuts edit prompts in the CLI | Not measured | `auto` is not available on this account | Untested | code |
| CLI `artifactReviewPolicy: always-proceed` | Removes plan-review pauses | Not measured | None known | Untested | code |
| CLI `statusLine.command` | A custom status line that can show context use | Not measured | Changes nothing in the agent | Untested | code |

## Feature flags

Only on/off flags can be overridden, and only in developer mode: see [reference/DEVELOPER_MODE.md](reference/DEVELOPER_MODE.md). The overrides marked "In use" are stored on this Mac but apply only in the developer-mode copy of the app; the installed app and the CLI ignore them.

| Lever | What it changes | Measured effect | Cost or catch | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| `enable-marketplace-search-tool` off | Removes `search_marketplace` (703 tokens) and the featured-plugins section (1,631) | About 2.3K tokens less per conversation | `list_plugin_accounts` (300) stays | In use (developer-mode copy only) | [run F3](experiments/LOG.md) |
| `enable-native-swarm` off | Removes the `swarm` tool | Tools 9.1K to 7.4K tokens on every call; nothing else removed | No swarm | In use (developer-mode copy only) | [run F1](experiments/LOG.md) |
| `enable-work-efficiently-reminder` off | Stops the "work efficiently" reminder after single-call steps | 10 single-call steps, no reminder | The 330-token prompt section stays | In use (developer-mode copy only) | [run F2](experiments/LOG.md) |
| `enable-generative-hooks` on | Makes prompt hooks run | A `flash_lite` gate worked, about 0.5 s per matching call | A prompt hook left in `hooks.json` breaks every matching call wherever the flag is off | Tested, not used | [H1](experiments/LOG.md) |
| `disable-tool-hook-notices` on | Removes the "A pre-tool hook changed the arguments" line from results | Line gone; agy-guard's own notice still arrives | The model loses the hint that its read was cut | Tested, not used: keep it off | [D3](experiments/LOG.md) |
| `enable-prompt-cache-keep-alive` on | Meant to keep the prompt cache warm while idle | Calls after 6 and 16 idle minutes still read about 10.7K tokens from cache; no flag-off comparison | No evidence it helps | Tested, not used | [run F5](experiments/LOG.md) |
| `enable-skill-search-tool` on | Meant to add a `skill_search` tool | No tool appeared; Skills stayed at 2,068 tokens | None | No effect | [D2](experiments/LOG.md) |
| `enable-context-usage-indicator` on | Meant to show a context meter | The desktop build has no meter component, so nothing appears | None | No effect (override removed) | [run F4](experiments/LOG.md) |
| `enable-browser-subagent-auto-invoke` off | Drops the browser subagent's entry and the instruction to hand web and localhost requests to it | 1,437 tokens less per call (12,776 to 11,339) | The app's own browser subagent is no longer offered; page reads still work through search-scrape | In use (developer-mode copy only) | [F7](experiments/LOG.md), [F9](experiments/LOG.md) |
| `tool-output-max-bytes` (10240) | The size at which tool output is cut or saved to a file | Cannot be overridden as a flag. Two conversation config fields raise it, one for command output and one for MCP results: 15K to 30K outputs came back whole | Larger results land in context whole. For conversations started in the app window it needs a changed interface, which was tried and rolled back | Tested, not used; `agy_drive.py --max-output-bytes` for scripted runs | [OL1](experiments/LOG.md), [OL2](experiments/LOG.md), [OL3](experiments/LOG.md) |
| `enable-cost-accumulator` on | Adds a button under each reply that opens a token and cost panel for the turn and the conversation | Works in the desktop build; figures matched the transcript | None known; no context cost | In use (developer-mode copy only) | [F12](experiments/LOG.md) |
| `disable-command-assessor` on | Switches off the per-command safety reviews | Reviews cost about 0.4 to 0.6 s per off-list or chained command, and no context | A safety check: measured once, not meant to stay off | Tested, not used | [M2](experiments/LOG.md) |
| `enable-list-plugin-accounts-tool` off | Removes one app-only tool (300 tokens in the estimate) | Measured with the two flags below: 1,027 tokens less per call for all three | None known | In use (developer-mode copy only) | [F11](experiments/LOG.md) |
| `enable-run-workflow-tool` off | Removes the `run_workflow` tool and its skill entry | 535 tokens less per call, measured in a server-built conversation | The skill alone can be hidden with `skills.json` `exclude` | In use (developer-mode copy only) | [F8](experiments/LOG.md) |
| `enable-browser-subagent-v2` off | Drops the `browser` subagent type from the Subagents section | 1,443 tokens less per call; no extra saving on top of the flag above | No browser subagent | Tested, not used (the flag above does the same) | [F7](experiments/LOG.md) |
| `enable-update-focus-tool` / `enable-update-steps-tool` off | Removes the live status and step checklist tools (311 and 811 tokens in the estimate) | 1,027 tokens less per call together with the flag above | The app loses its live status line and checklist | Tested, not used (keeps the status line and checklist) | [F11](experiments/LOG.md) |
| `enable-programmatic-tools` on | Lets a `run_workflow` script call tools itself | None seen: the model did not use `run_workflow` on a read-heavy task | Adds 45 tokens to the `run_workflow` schema | No effect | [F13](experiments/LOG.md) |
| `cascade-use-sed-edit-tool` on | Meant to swap the main edit tool for `sed_file` | None: same tool list, the model still used `edit_file` | None | No effect | [F10](experiments/LOG.md) |

## CLI-only levers

| Lever | What it changes | Measured effect | Cost or catch | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| `AGY_CLI_AUTO_COMPACT_OVERRIDE` (token count or percentage) | Sets the compaction limit on any model | At 22,000 the CLI compacted past about 21K (next call 21.1K to 12.7K, answer still right); at 30,000 a 26K task did not compact | Below about 16.4K the run fails at once ("maxMessageTokens must be positive") | Tested, not used | [CP1](experiments/LOG.md) |
| `/compact [text]` | Compacts on demand; the text steers the summary | 203K tokens to 17K, earlier user requests kept verbatim; facts and rules survived | Manual | In use (as needed) | [T8](experiments/LOG.md) |
| `contextWindow` (`256K`, `512K`, `900K`) in the CLI's `settings.json` | Sets the context window, and so the compaction limit | Not measured | Gemini 4 Argon only; larger windows cost about 1.3x and 1.8x quota | Untested | code |
| `agy --agent <name>` | Runs a custom agent as the main agent | `lean`: first call 8.7K against 11.9K tokens | See "Custom agents" | Tested, not used | [R1](experiments/LOG.md) |
| `agy --settings '<json>'` | Per-run settings, such as permission rules, without editing files | Used for every headless test; grants passed this way widened the sandbox | Per run only | In use (test runs) | [Z1 to Z3](experiments/LOG.md), [L1](experiments/LOG.md) |

## Policy file

`/Library/Application Support/Antigravity/admin_settings.json`. Not used: any policy section hides Auto mode in the app, and removing the file does not restore the preset by itself. Details in [reference/settings/ADMIN_SETTINGS.md](reference/settings/ADMIN_SETTINGS.md).

| Lever | What it changes | Measured effect | Cost or catch | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| `featureControls.multiagentControls.teamworkPreviewCommandDisabled: true` | Removes the `swarm` tool, `/swarm`, `/teamwork` and the teamwork subagent | 21 tools and 9.8K tokens to 20 and 8.1K | Needs `sudo`; hides Auto mode | Tested, not used | [run C0](experiments/LOG.md) |
| `pluginControls.marketplaceDisabled: true` | Removes `search_marketplace` and the featured-plugins section; blocks marketplace installs | About 2.3K tokens less (703 + 1,631) | Same | Tested, not used | [C1](experiments/LOG.md) |
| `featureControls.multiagentControls.boostCommandDisabled: true` | Removes `/boost` | About 60 tokens | Same; not worth a policy file | Tested, not used | [C1](experiments/LOG.md) |

## Where to look next

- Every flag, with its rating and reason: [reference/FEATURE_FLAGS.md](reference/FEATURE_FLAGS.md).
- Every settings key: [reference/settings/README.md](reference/settings/README.md).
- Untested items above are tracked as planned experiments in [experiments/TODO.md](experiments/TODO.md).
