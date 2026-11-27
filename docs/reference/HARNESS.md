# Antigravity harness reference

How the Antigravity harness behaves, by topic, as measured on this Mac on 2026-11-27 with Antigravity app 2.36.0 and `agy` CLI 1.5.18. Each claim says how it is known: a run ID, "from the code, not run live", or "(third-party, checked|not checked)".

Every run ID (T1, Z1, L1 ...) is an entry in [the experiment log](../experiments/LOG.md). What to do with these facts is in [TUNING.md](../TUNING.md).

Third-party items come from `oshinop/the-antigravity-files` (CLI 1.5.11 to 1.5.14, desktop 2.33; read 2026-11-27). It is partly stale for the current app. "Checked" means the item matches our own measurements.

Related: [DEVELOPER_MODE.md](DEVELOPER_MODE.md), [FEATURE_FLAGS.md](FEATURE_FLAGS.md), [settings/README.md](settings/README.md), [settings/ADMIN_SETTINGS.md](settings/ADMIN_SETTINGS.md), [TOOLS.md](TOOLS.md), [LOCAL_API.md](LOCAL_API.md).

## Where things live

| What | Path |
| --- | --- |
| App data | `~/.gemini/antigravity/` |
| CLI data | `~/.gemini/antigravity-cli/` (separate conversations and settings) |
| Shared customizations | `~/.gemini/config/` (`config.json`, `mcp_config.json`, `hooks.json`, `skills/`, `plugins/`) |
| Global rules | `~/.gemini/AGENTS.md` or `~/.gemini/GEMINI.md` |
| Project customizations | `<repo>/.agents/` and `<repo>/AGENTS.md` |
| A conversation | `<data>/brain/<id>/` |
| Its transcript | `<data>/brain/<id>/.system_generated/logs/transcript_full.jsonl` |
| Saved tool outputs | `<data>/brain/<id>/.system_generated/steps/<step>/output.txt` |
| MCP tool schemas | `<data>/mcp/<server>/<tool>.json` (lazy-loaded; not in context) |
| Bundled docs | `~/.gemini/antigravity/builtin/skills/agy-customizations/docs/` |

The app does not call `agy`. It runs its own `Contents/Resources/bin/language_server` and talks to it over localhost. The running server's port and token are in `~/.gemini/antigravity/daemon/*.json`.

## How the harness returns tool output

Measured from transcripts.

| Tool | Built-in limit | Over the limit |
| --- | --- | --- |
| `run_command` | about 10 KB | Head and tail preview, plus a path to the saved output |
| `call_mcp_tool` | 10,240 bytes (measured between 10,071 and 11,595) | One line with a path; no preview |
| `read_file` | 46,080 bytes or 800 lines per read | Truncated at the limit; the model pages onward |

- The tool output cap is the server switch `tool-output-max-bytes` = 10240 (third-party, checked: it fits the measured range above).
- The 10,240-byte limit is the flag `tool-output-max-bytes`. A flag override cannot change it (overrides take only true or false) and no settings key does. A scripted conversation can: `plannerConfig.toolConfig.toolOutput.maxOutputBytes` in the config it sends raised the limit for that conversation, and a 30,137-character command output came back whole (run OL1). `tools/agy_drive.py --max-output-bytes N` sets it. MCP results have a separate limit, `plannerConfig.toolConfig.mcp.maxOutputBytes`: with only the first field raised, a 16 KB MCP result was still saved to a file; with the MCP field at 20,480 it came back whole (run OL3). The script option sets both. Serving the app window an interface that sets the first field worked for command output (run OL2) and was rolled back.
- Reads run in parallel. Twelve 31 KB reads in one step added 185K tokens (run T8).
- The harness writes `steps/<step>/output.txt` for inline results too, not only spilled ones.
- Every failed command gets a note suggesting a retry with `BypassSandbox`, whether or not the sandbox caused the failure. The model followed it in run T5 and did not mention the bypass.
- `search_web` returns a model-written summary with citations, not page content. It is a separate Flash-Lite call returning a digest, and there is no page-fetch tool (third-party, not checked).
- Fixed overhead in the app is about 13K to 14K tokens as the API reports it (first calls of 14,390 in run D1 and 12,776 with three flags off in run F7). The server's own breakdown runs higher: 18,559 for that 12,776-token call, with system prompt about 5K, tool schemas 7.4K to 9.8K, subagents 2.9K and skills 2.1K. Use the breakdown for which group is large and the API figure for the total. MCP tools cost about 150 tokens because their schemas stay on disk.
- `"eager": true` on an MCP tool (`mcpServers.<name>.tools.<tool>.eager` in `mcp_config.json`) turns it into a native tool with its schema in every call (run E1). With all four search-scrape tools eager, the CLI's first call rose from 11.7K to 13.3K tokens and the model used the declared parameter name (`q`) on the first try; in the app the Tools group was 9.8K eager and 7.4K without. search-scrape-mcp itself marks nothing eager.
- `/compact` took a 203K-token conversation to 17K and kept the user's earlier requests verbatim.
- The context window for Neon and Carbon is 512K tokens.
- The default system prompt has two behavioural rules and batching advice, and nothing on reading code economically, code quality, verification or answer accuracy. Those three sections (`efficient_code_reading`, `code_quality`, `final_answer_accuracy`) are sent only to Hydrogen models (third-party, checked: the app's Neon prompt has a 365-token guidelines section).
- User rules are introduced to the model as rules it "MUST ALWAYS FOLLOW WITHOUT ANY EXCEPTION" (third-party, not checked).
- The "work efficiently" reminder is appended after a step with a single tool call, not on a timer (third-party, checked: 7 of 11 reminders in our transcripts follow single-call steps, and 40% of all steps were single-call).
- `invoke_subagent` never blocks and there is no wait tool; messaging the agent while a helper runs can make it kill the helper (third-party, not checked).
- Almost no performance switch can be overridden locally (third-party, not checked).

## What hooks can and cannot do

Confirmed live in the app unless marked otherwise.

- The app names the read tool `read_file` with a `Path` argument. The docs say `view_file` and `AbsolutePath`; agy-guard matches both.
- `PreToolUse` `overwrite` works for `StartLine` and `EndLine`. The result is prefixed with "A pre-tool hook changed the arguments of this tool call before it ran. Changed: ...".
- On `allow`, the hook's `reason` is not shown to the model. On `deny` it is, as `tool call denied by pre-tool hook: <reason>`.
- A `PreToolUse` hook must return a decision. An empty answer is treated as a denial with an empty reason, not as "no opinion"; there is no neutral value (CLI).
- `PreInvocation` `injectSteps` with a `systemMessage` reaches the model before its next call, prefixed "The following system message was injected by a PreInvocation hook:". It did not disturb prompt caching.
- Hooks for a parallel batch run one after another, so a shared state file is safe.
- `PostToolUse` gets the call, the step index and an error string. It cannot see or change output. The harness has already written `steps/<step>/output.txt` when it fires, and the step index matches the folder name (confirmed in the CLI, run L2).
- A `PostToolUse` hook cannot rewrite the result either (run H2). The hooks schema has an `overwrite_result` field and the hook's stdout parses into it, but the code that runs JSON `PostToolUse` hooks checks only the error and discards the result. `{"overwriteResult": "..."}`, `{"overwrite_result": "..."}` and an object form all left the result unchanged in the CLI.
- `"type": "prompt"` hooks ask a model (`model`: `inherit`, `flash`, `pro` or `flash_lite`) for the decision; they are allowed on every event except `PostToolUse`. They run only with the flag `enable-generative-hooks` on, which is off by default (run H1). With it off, in the CLI and the app, every matching tool call fails with `JSON hook "jsonhook__<name>_PreToolUse_0_0" failed: prompt hooks are not currently supported` and does not run, so a prompt hook is not fail-open. With it on (developer mode), a `flash_lite` gate denied `echo banana` with its own reason and let `echo apple` run, adding about 0.4 to 0.5 s per matching call.
- The flag `disable-tool-hook-notices` removes the "A pre-tool hook changed the arguments..." line from the result (run D3); a `PreInvocation` system message still arrives. Keep it off: the line is the model's hint that its read was cut.
- Hooks are shell commands only, run synchronously, with the working directory set to the folder that holds `hooks.json`.
- In the CLI (sandboxed runs), `overwrite` also worked for `read_file` `Path` and for `run_command` `CommandLine`. The transcript keeps the arguments the model asked for; only the result says which keys changed. An `overwrite` sent without `decision: "allow"` was denied.
- `overwrite` is shallow: it replaces whole top-level arguments. For `call_mcp_tool` the tool's own arguments sit inside `Arguments`, so an overwrite must resend every key the tool needs. Match `ServerName` and `ToolName` to target one MCP tool.
- The docs list `SessionStart`, `PostInvocation` and `Stop` as further events (`https://antigravity.google/docs/hooks`); agy-guard does not use them.
- Hooks run inside subagents (CLI, run H3): a workspace `PreToolUse` hook fired for the subagent's `run_command`, with the subagent's own `conversationId`. Rules apply there too (run T9).
- `ask` honours existing grants (app, run Q1). For `gh`, which has a `command(gh)` allow rule, agy-guard's `ask` produced no prompt. For `sw_vers`, which has none, the app showed "Allow ...? This command asks to run outside the terminal sandbox." with four choices: allow once, always in this conversation, always allow the command, or No. After "always in this conversation", a later `sw_vers -productVersion` bypass ran without a prompt although the hook still answered `ask`. Use `force_ask` to prompt regardless of grants.
- In headless CLI runs `force_ask` fired on a sandbox bypass, but headless mode cannot prompt, so the call was denied (runs L3, L4).

## agy-guard

| Hook | Trigger | Effect |
| --- | --- | --- |
| Read cap | `read_file` over 20,000 characters | Narrowed to a 2,000-character head; notice with the path |
| MCP notice | `call_mcp_tool` or `read_resource` result spilled by the harness | Notice with a 2,000-character preview of the saved file |
| Search block | `search_web` | Denied, with a pointer to search-scrape and `gh` |
| Bypass ask | `run_command` with `BypassSandbox` | Asks the user (`ask`, or `force_ask` to ignore Always Allow) |

The 2,000-character preview is cm-proxy's figure (`PREVIEW_CHARS` in its `spill.rs`). The threshold started at cm-proxy's 16,000 (`DEFAULT_THRESHOLD_CHARS`) and was raised to 20,000 on 2026-11-27 (run RC1). The read cap is a real cap because the hook shrinks the request. The MCP notice is not: the harness already kept the large result out of context, and the notice only adds the preview and hint it lacks. An MCP result under the harness limit comes back whole and cannot be reduced.

A time-based limit does not work. An earlier version allowed 48 KB per 20 seconds; the model set timers with the `schedule` tool and read everything in slices.

`read_file` numbers lines at `\n` only (CLI, run L6): on `tests/fixtures/line-endings.txt`, which mixes `\r` and form feeds, it reported "lines 2-2 of 3" and returned `delta\fepsilon`. Python's `splitlines()` would count 6 lines there, so the read cap splits at `\n` too. Before that fix, a file with `\r` line endings looked like many short lines to the hook and one huge line to the tool, and the cap let the whole file through. After it, a 300-line file full of `\r` and `\f` was cut to lines 1-20 (about 1,960 characters), matching the tool's numbering (run L7).

Live results through the CLI: the read cap on a 36 KB file gave a preview of lines 1-19 and the notice, then the model made three bounded reads and a command and answered correctly (run L1). The MCP notice on a 15 KB scrape added the preview to the harness's bare path, and the model grepped the saved page (run L2). The search block denied `search_web` with the redirect; the model read the search-scrape schemas, searched and scraped, and said in its answer that the hook had blocked `search_web` (run L5).

## Model behaviour seen in tests (Gemini 4 Neon, Medium)

- Filters large output with `awk` or `grep` instead of reading it (runs T3, T4).
- Runs the full test suite before and after a fix and avoids a planted wrong fix (run T7).
- Keeps facts and project rules across compaction (run T8).
- Delegates to a subagent cleanly; the parent stayed at 17K tokens (run T9).
- Guesses MCP parameter names when it has not read the schema (run T1); reads it first when not told to avoid other tools (run T1b). An `eager` tool removes the guessing (run E1; see "How the harness returns tool output").
- Prefers `search_web` over an MCP search tool when both are available (run T2).
- With a project rule that says to use the search-scrape MCP instead of `search_web`, the model skipped `search_web` on its own (run L3). Projects without that rule still need the block hook.
- Thirteen candidate rules about reading and editing economically made no measurable difference on three small tasks; see the A/B entry in [the experiment log](../experiments/LOG.md).

## Shell environment for `run_command`

Probed through the CLI on 2026-11-27 (runs Z1 to Z3).

- Commands run as non-interactive, non-login `zsh -c` (zsh 5.9, `TERM=dumb`, no tty). That is the case `~/.zshenv` targets with its agent compatibility block.
- Inside the terminal sandbox, `~/.zshenv` and `~/.local/share/agent-compat/` are unreadable ("Operation not permitted"). zsh skips the startup file silently, so the bash-like options (`SH_WORD_SPLIT`, no `NOMATCH`) are off, and the `sed`/`grep`/`stat`/`date` shims are skipped even though their folder is on `PATH`; the system BSD tools run instead.
- Three read grants fix all of it, confirmed with `--settings`: `read_file(~/.zshenv)`, `read_file(~/.local/share/agent-compat)` and `read_file(~/.cargo/env)`, written as absolute paths. So permission grants do widen the sandbox profile.
- `ps` is blocked in the sandbox, so `pgrep`/`pkill` advice does not apply there.
- The app is the same (run ZA1): the startup file and the shim folder are unreadable in its sandbox, the bash-like options are off and the BSD tools run. Its `PATH` comes from a login shell at startup, with the app's own two `bin` folders in front; the CLI inherits `PATH` from the shell that launched it. The app reads grants only from `config.json`; with read grants for the startup file and the shim folder added there, its shell is fixed the same way (run ZA2).

## Sandbox, network and permissions

Probed through the CLI on 2026-11-27 (runs Z5, P1, N1, S1 to S3, B0) unless a bullet names another run.

- With no `read_url` grant the sandbox has no network at all, including `localhost`.
- A `read_url(<domain>)` allow rule adds that domain to the sandbox's network allowlist, and a `read_file(<path>)` rule opens a file or folder. With `read_url(github.com)` and `read_file(~/.config/gh)`, `gh` ran sandboxed on the first try.
- `read_url(*)` lets any domain through (run W1). The sandbox reaches the web only through a local proxy set in `HTTP_PROXY`/`HTTPS_PROXY`, so proxy-aware tools work (`curl`, `gh`, `npm`, `pip`, `git` over HTTPS) while raw sockets, DNS, SSH and `localhost` stay blocked. This is the setting in use, in both the CLI and the app.
- `gh` in the setup in use: `~/.config/gh` is deliberately not readable in the sandbox, so `gh` fails once inside and retries outside under its `command(gh)` rule, without a prompt (run Q1).
- A `command(...)` allow rule removes the approval prompt for running outside the sandbox. It does not skip the sandbox: the command fails inside first, then the model retries with `BypassSandbox`. `unsandboxed(...)` rules, which skip it outright, are for business accounts.
- A `command(...)` rule is matched word by word from the start of the command, and in a `regex:` rule each word is a pattern for the word in that position (run PR3). `command(git push --force)` does not match `git push origin main --force`; `command(regex:git push .* .* --force)` does. A flag that can sit anywhere needs one rule per position.
- Deny beats ask and ask beats allow (CLI, run PR1; the app, run PR2, where an `ask` match stops the turn on a real prompt). With `command(uname)` allowed, an `ask` rule on `command(uname -m)` and a `deny` rule on `command(uname -r)` each won, and they applied to commands inside the sandbox, not only to a bypass. In headless mode an `ask` match is auto-denied and ends the run; a `deny` match fails that one call and the run carries on.
- `allowNonWorkspaceAccess` does not gate edits (CLI, run NW1): an `edit_file` on a file outside the workspace went through unasked with the key unset, false and true. A `write_file` rule is the way to protect a path.
- `localhost` stays blocked whatever the grant (run X1). From inside the sandbox, `curl` to `localhost` on ports 3000, 5173, 8000, 8080 and 8731 got HTTP 403 "Port N not allowed for HTTP" from the sandbox proxy, with `read_url(*)`, `read_url(localhost)`, `read_url(localhost:8731)` and `read_url(http://localhost:8731)`. Local dev servers need a sandbox bypass.
- `git push` over HTTPS fails inside the sandbox (run X2): git's `gh` credential helper cannot read `~/.config/gh/config.yml` ("operation not permitted"), so git falls back to a username prompt and hangs until cancelled. The model then retried with `BypassSandbox` and the push (a `--dry-run`) worked.
- The app stores its rules in `~/.gemini/config/config.json` under `userSettings.globalPermissionGrants.allow`. Editing it with the app quit works.
- App and CLI share permission grants one way, and do not share the sandbox switch (run SH1). The CLI uses `config.json`'s `userSettings.globalPermissionGrants` plus its own `~/.gemini/antigravity-cli/settings.json` `permissions`: with `command(sw_vers)` and `read_file(<folder>)` only in `config.json`, a headless CLI run read the folder inside its sandbox and ran a `sw_vers` bypass without a prompt (both failed before). The app reads only `config.json`: with the same grants only in the CLI's file, the app's sandbox refused the read and the bypass waited for a prompt. The sandbox on/off keys are separate (`userSettings.enableTerminalSandbox` for the app, `enableTerminalSandbox` in the CLI's file), and in print mode the CLI sandboxed every command anyway, with or without `--sandbox` and with either key false (`ps` blocked). An interactive session started without `--sandbox` also sandboxed its commands, with the key unset (run IC1) and with it set to false (run IC2).
- With hooks off, the CLI read a file outside the workspace with no grant and no prompt, so the guard's routine "allow" changed nothing there. The app in Auto mode did the same (run O1): `/etc/hosts` was read without a prompt with agy-guard on and with it switched off.
- `--mode auto` is "not available for this account" in the CLI; it continues in default mode.
- In headless mode any tool that needs a permission prompt is auto-denied. MCP calls need an `mcp(server/*)` allow rule, which can be passed with `--settings`.
- In Auto mode, each sandbox bypass without an allow rule starts an adjudicator model run (third-party, not checked).

## Built-in skills

- 16 built-in skills are mounted from `<data>/builtin/skills/`; their names and descriptions cost about 2.3K tokens per conversation in the app. There is no supported way to delete one.
- Shadowing works: a skill of the same name in `~/.gemini/config/skills/` replaces the built-in, and with `disable-model-invocation: true` in its frontmatter it leaves the model's skill list entirely (confirmed in the CLI: `swarm_monitor` and `swarm_pane` disappeared). The flag is undocumented. The stub template and the list of eight hidden skills are in `gemini/config/skills/`; `./install.sh global` installs them.
- The CLI exposes fewer built-ins to the model than the app. Both also load `~/.agents/skills/`, which the docs do not list.
- `exclude` in a skills manifest hides skills by folder name, built-in ones included (runs K1 to K3 in the CLI, K5 in the app). With the stubs moved aside, `{"exclude": ["swarm_pane", "distill"]}` in `~/.gemini/config/skills.json`, or in a workspace `.agents/skills.json`, hid the built-in `swarm_pane` and `~/.agents/skills/distill` in the CLI, about 80 tokens each. In the app, a `~/.gemini/config/skills.json` listing the eight stub names plus `automation` and `distill` gave exactly the stubbed skill list minus those two (first call 12,791 to 12,630 tokens). So one file can replace the eight stubs, and it also reaches `automation`, `generative_ui` and `plugin`, which the stubs leave in. A pattern with `/` is matched against the displayed path instead.
- `userSettings.disableDefaultCustomizations: true` did nothing to the skill list (run K4): every built-in stayed and the first call cost the same.
- In the app the Skills group is 2,068 tokens (run D2): 7 built-ins left after shadowing (`agy-customizations`, `antigravity-guide`, `automation`, `conversations`, `generative_ui`, `plugin`, `run-workflow`) at about 1.6K, plus the five `~/.agents/skills` at 503 (from `GetTokenBase`). That accounts for the 1.6K and 2.1K figures seen earlier. Without stubs the CLI lists only six built-ins (`agy-customizations`, `antigravity-guide`, `conversations`, `run-workflow`, `swarm_monitor`, `swarm_pane`); six of the eight stubbed names never reach the CLI.
- The flag `enable-skill-search-tool` added no `skill_search` tool and left the Skills group unchanged (app, run D2).
- `agy plugin disable swarm` fails ("No plugins installed"): the CLI does not list built-in plugins. The setting is `plugins.swarm.enabled` in `~/.gemini/config/config.json`.
- `userSettings.verboseConversationSteps` is the setting behind Settings, Appearance, "Conversation steps": Verbose shows the model's thinking text while a turn runs and changes nothing the model sees (run V1). It also has `contextUsageIndicatorEnabled`, but the meter cannot appear in the desktop build ([DEVELOPER_MODE.md](DEVELOPER_MODE.md)).

## Removing the `swarm` tool

The `swarm` tool schema costs 1,757 tokens on every call. Four ways to remove it were tried on 2026-11-27:

| Method | Result | Catch |
| --- | --- | --- |
| Swarm plugin off (`plugins.swarm.enabled: false` in `~/.gemini/config/config.json`, set here) | The plugin is hidden; the tool stays | None, but it does not help |
| Flag `enable-native-swarm: false` | Works in the app: no `swarm`, tools 9.1K to 7.4K tokens | Needs developer mode ([DEVELOPER_MODE.md](DEVELOPER_MODE.md)) |
| Policy file with `featureControls.multiagentControls.teamworkPreviewCommandDisabled: true` | Works in the app: no `swarm` tool or `/swarm` command (21 tools and 9.8K to 20 and 8.1K) | Needs `sudo`, and any policy section turns Auto mode off ([settings/ADMIN_SETTINGS.md](settings/ADMIN_SETTINGS.md)). Removed again after the test |
| Custom agent with a `tools` allowlist (`gemini/config/agents/lean.md`, run as `agy --agent lean`) | Works in the CLI: no `swarm`, `search_web`, `search_marketplace` or `list_plugin_accounts` | Its Markdown body replaces the default system prompt and it sees no built-in skills. Not tried in the app |

- Policy file: the teamwork key removes swarm's named items and prompt section from the agent config; there is no swarm-only key. With it installed, sign-in, MCP tools, global rules, permission grants and the sandbox setting were unaffected. Draft: `policy/admin_settings.json`.
- Custom agent: a file in `~/.gemini/config/agents/` with a `tools` allowlist and `mainAgent: true` can be chosen as the primary agent. With 14 tools listed, the agent had those plus the three MCP tools. Global rules still loaded. MCP tool names must not be listed: they are "not found in registry" and the agent fails to start.

## Custom agent front matter

Undocumented keys, read in the CLI 1.5.18 code and measured on copies of `lean.md` in a workspace `.agents/agents/` (run A1: first-call input tokens, no cache, the model listing what it saw).

| Key | First call | What went |
| --- | --- | --- |
| none (`lean` as is) | 8,530 | nothing: 17 tools, five `~/.agents` skills, search-scrape, global rules |
| `inheritCustomizations: false` | 7,764 | global rules; skills and MCP stay |
| `inheritScopes: none` | 7,512 | global rules and MCP (`call_mcp_tool` gone); skills stay |
| `inheritMcp: false` | 8,273 | `call_mcp_tool`; rules stay |
| `excludeDefaultComponents: true` | 5,105 | the built-in prompt sections, so skills, rules and the MCP server list; `call_mcp_tool` stays |

- `excludeDefaultComponents` false (the default) appends `user_information`, `mcp_servers`, `skills`, `user_rules`, `messaging`, `artifacts`, `guidelines` and `communication_style` (and `subagents` if `invoke_subagent` is listed), and gives a default tool list when `tools` is omitted. Six built-in post-invocation hooks are added either way.
- `inheritCustomizations` covers skills, plugins, rules, agents and hooks but not MCP or workflows; false keeps only org-required scopes. `inheritScopes` (`all`, `none`, `repo_and_org`) covers every kind; setting both is an error.
- `hooks`, `agents`, `plugins`, `skills` and `rules` take path lists (`//x` workspace-relative, `/x` absolute, otherwise relative to the agent file); `hooks` scopes hook files to that agent.
- Skills from `~/.agents/skills` survived both `inheritCustomizations: false` and `inheritScopes: none`.
- On a real task (run R1, the fixture's slug fix) `lean` and the default agent both fixed the bug with the tests green: 7 calls and 90K input tokens in total against 6 and 95K, first call 8.7K against 11.9K.

## Monitor chain

On Gemini 4 models a monitor chain checks each tool call before it runs. Measured in the app on 2026-11-27, Gemini 4 Neon Medium, Auto mode (run M1).

| Tool call | Review | Added time |
| --- | --- | --- |
| Allowlisted: `read_file`, `cat`, `ls`, `head`, `wc`, `date`, `uname` | Local allowlist only | none (microseconds) |
| Off-list command: `touch`, `rm`, `curl`, `python3` | A fast model review | about 0.4 to 0.9 s |
| Chained command: `git init -q && git status --short` | A fast model review | about 0.4 to 0.9 s |
| Any `BypassSandbox` call | The fast review, then a second, slower one | about 2 to 5 s |

- The step waits for the review: `touch` took 0.72 s from start to done against 0.11 s for `cat`, and a bypassed `gh --version` 5.5 s.
- Common read-only commands such as `cat`, `grep` and read-only `git` are on the allowlist. Edits, writes, `&&` chains and off-list commands are reviewed.
- With the reviews switched off for one measurement, off-list and chained commands ran about 0.4 to 0.6 s faster and allowlisted ones were unchanged (run M2). The reviews cost time, not context.
- It runs only on Gemini 4 models, not on Gemini 3.8 Flash or Claude models (third-party, not checked).

## Compaction settings (from the code)

Read in server 2.36.0 and CLI 1.5.18 on 2026-11-27; not run live unless a bullet cites a run.

- The compaction limit is set per model; the flag `checkpoint-variant` picks a variant (`claude-1m_840k` gives an 840,000-token limit).
- `max_token_limit` is the compaction trigger. It is capped at the model's max tokens minus its output tokens.
- The limit is 512,000 tokens on Gemini 4 models and is checked after a step, so one batch can overshoot (third-party; the 512,000 figure checked, the timing not checked).
- The summary is written by the same model; a 3.9 KB prompt keeps seven sections including "Commitments & Constraints". `/compact <text>` steers it (third-party, not checked).
- `max_overhead_ratio: 0.15` caps the summary at 15% of that limit (126,000 tokens at 840K); a longer summary is cut.
- `token_threshold` has no effect.
- A gateway model's `maxTokens` sets its compaction trigger: limit = `maxTokens` − max(`maxOutputTokens`, 40,000), so 200,000 compacts at about 160K.
- CLI `contextWindow` (`256K`, `512K` at about 1.3x quota, `900K` at about 1.8x) is offered only for Gemini 4 Argon and becomes that limit (from the code, not run live; it needs Argon).
- The undocumented variable `AGY_CLI_AUTO_COMPACT_OVERRIDE` (a token count, or a percentage of max tokens) sets the CLI's compaction limit directly, on any model (run CP1, Gemini 4 Neon). At 22,000 the CLI compacted mid-task once the context passed about 21K: a `CHECKPOINT` step ("# Resuming from a compaction") appeared and the next call fell from 21.1K to 12.7K tokens, with the answer still right. At 30,000 a 26K task did not compact. At 16,000 the run failed at once: "serializing trajectory: maxMessageTokens must be positive, got 0", so the value must leave room for about 16.4K of output. The third-party source says the variable works on Argon only; run CP1 disproves that for CLI 1.5.18.

## Driving the app from a script

`tools/agy_drive.py` starts and runs app conversations through the local API: `StartCascade` with `source: CORTEX_TRAJECTORY_SOURCE_CASCADE_CLIENT` (and `workspaceUris` for a project), then `SendUserCascadeMessage` with `cascadeId`, `items` and the `cascadeConfig` the interface sent for an earlier conversation (stored in that conversation's first `USER_INPUT` step as `userConfig`). Checked against the interface on 2026-11-27 (run D1): the same message sent both ways got an identical stored config, the same model and 14,390 against 14,392 input tokens, and the scripted conversation shows in the sidebar. Reusing an old config keeps that launch's tool list, so capture a fresh one from the interface after changing flags or policy.

The methods these tools use are listed in [LOCAL_API.md](LOCAL_API.md). The server also serves a documented "Product API", `jetski.product.v1.ConversationService` (`CreateConversation`, `ListConversations`, `GetConversation`, `UpdateConversation`, `DeleteConversation`), which the built-in `conversations` skill teaches the agent to call with `curl`. All five methods work at `/product.v1.ConversationService/<Method>` (run PA1). `CreateConversation` takes a model alias (`flash_lite`, `flash` or `pro`; none maps to Neon) and lets the server build the config, so such a conversation reflects flag overrides that change the tool list, which a config reused by `agy_drive.py` does not (run F8). A turn that stops on a permission prompt can be answered through the API too (`HandleCascadeUserInteraction`, run AP1): `agy_drive.py` reports the request and, with `--approve PATTERN`, allows a matching one once. Inside the terminal sandbox `localhost` is blocked (run X1), so an agent command can reach the local API only with a sandbox bypass.

## Reading a conversation's context

`tools/agy_context.py [conversation-id-prefix]` asks the running app for the token breakdown of the latest model call (`GetCascadeTrajectoryGeneratorMetadata`, an undocumented local API). Its per-category figures are the server's estimates and ran about 20% low on log-like text; the API-reported total in the transcript is the real number.

- With `includeMessages: true`, `GetCascadeTrajectoryGeneratorMetadata` also returns the latest call's real `systemPrompt`, `messagePrompts`, `tools` and `promptSections` (third-party, checked; earlier calls come back without them).
- Its token breakdown is an estimate built from the config: under the policy-file test it kept showing 2.9K for Subagents while the prompt actually sent had changed.
- `GetTokenBase` returns the cost of rules, user skills and MCP per item, and whether they are truncated (third-party, checked).
