# Experiment log

Every experiment run so far, with its outcome and what was done because of it. Planned experiments and pending choices are in [TODO.md](TODO.md).

- **Versions:** Antigravity app 2.36.0, `agy` CLI 1.5.18. Model: Gemini 4 Neon Medium unless an entry says otherwise.
- **Date:** all runs were made on 2026-11-27. The "second round" ran that afternoon.
- **CLI runs:** headless, `agy -p "<prompt>" --sandbox --output-format json`, with `--settings '{"permissions":{"allow":["mcp(search-scrape/*)"]}}'` when the run needed MCP. Results were read from the transcript under `~/.gemini/antigravity-cli/brain/<conversation>/.system_generated/logs/`. Second-round CLI runs used scratch workspaces with their own `.agents/`.
- **App runs:** started from the app window in the first round. After run D1 they were driven by `tools/agy_drive.py`. Runs that needed a flag override used the developer-mode copy of the app ([reference/DEVELOPER_MODE.md](../reference/DEVELOPER_MODE.md)); C0, C1 and K5 used the installed app.
- **Run IDs:** the IDs from the original notes are kept. Experiments that had no ID were given one afterwards: F1 to F6 (flag overrides), C0 (the first policy-file test), G0 (the time-based guard limit), PL0 (the Swarm plugin switch), K0 (the stub skills) and A0 (the first `lean` agent trial). There is no T6 and no Z4.
- **Limits of the record:** the original notes describe runs Z5, P1, N1, S1 to S3 and B0 only as a group, so their entry is shared.

What is installed because of these runs is described in [SETUP.md](../SETUP.md). General harness behaviour is in [reference/HARNESS.md](../reference/HARNESS.md).

## Summary

| Run ID(s) | Question | Outcome | Decision |
| --- | --- | --- | --- |
| T1, T1b | Does the model use MCP tools correctly without reading the schema? | Guesses parameter names (T1); reads the schema first when free to (T1b) | No action; led to E1 |
| T2 | `search_web` or an MCP search tool? | Prefers `search_web` | Search block hook installed |
| T3, T4 | What does the model do with large command output? | Filters with `awk`/`grep` | No action |
| T5 | What happens after a failing command? | Follows the harness's `BypassSandbox` hint silently | Bypass ask hook installed |
| T7 | Does it avoid a planted wrong fix? | Yes; runs the full suite before and after | No action |
| T8 | Cost of parallel reads; does compaction keep facts? | Twelve 31 KB reads added 185K tokens; facts and rules survived | No action; reads are capped by agy-guard |
| T9 | Does delegation to a subagent work? | Yes; rules apply inside it; parent stayed at 17K tokens | No action |
| G0 | Does a time-based read limit work? | No; the model waited it out with timers | Replaced by the size-based read cap |
| L1 | Read cap on a 36 KB file | Pass | Installed |
| L2 | MCP notice on a 15 KB scrape | Pass | Installed |
| L3, L4 | Bypass hook in headless mode | Hook fires; headless cannot prompt, so denied | Installed; prompt checked in Q1 |
| L5 | `search_web` block | Pass | Installed |
| L6, L7 | How `read_file` numbers lines; read cap after the fix | At `\n` only; cap now matches | Read cap fixed to split at `\n` |
| H1 | Do `"type": "prompt"` hooks work? | Only with `enable-generative-hooks`; otherwise the tool call fails | Not used |
| H2 | Can `PostToolUse` rewrite a result? | No | No action; AGENTS.md rule 2 stands |
| H3 | Do hooks run inside subagents? | Yes | No action |
| D3 | `disable-tool-hook-notices` | Removes the "hook changed the arguments" line | Keep it off |
| Q1 | Does the bypass `ask` prompt appear in the app? | Only without a grant; "always in this conversation" silences it | `ask` kept as the default |
| O1 | Does agy-guard's `allow` suppress an outside-workspace prompt? | No prompt with or without the guard | No action |
| Z1 to Z3 | Which shell runs commands, and does it read its startup files in the sandbox? | `zsh -c`; startup files unreadable until three read grants are added | Three `read_file` grants added to the CLI settings |
| Z5, P1, N1, S1 to S3, B0 | How do permission rules, network and bypass interact? | Sandbox has no network; `command()` does not skip the sandbox; `read_url()` and `read_file()` widen it | Grants set in `config.json` |
| W1 | `read_url(*)` | Any domain, through the sandbox proxy | Installed |
| X1 | `localhost` from the sandbox | Blocked on every port, whatever the grant | No action; dev servers need a bypass |
| X2 | `git push` over HTTPS in the sandbox | Fails inside; works with a bypass | No change |
| SH1 | Do the app and CLI share grants and the sandbox switch? | Grants flow `config.json` to CLI only; `agy -p` always sandboxes | No action |
| M1 | How much time do command reviews add? | Off-list or chained 0.4 to 0.9 s; bypass 2 to 5 s | No action |
| E1 | Does `eager` stop parameter guessing? | Yes, at about 1.6K to 2.4K tokens for four tools | Not recorded |
| K0 | Can a stub skill hide a built-in skill? | Yes | Eight stubs installed |
| K1 to K3 | Does `skills.json` `exclude` hide built-ins? (CLI) | Yes, global or workspace | Not recorded (see K5) |
| K4 | `disableDefaultCustomizations` | Does nothing | Not set |
| K5 | Can `exclude` replace the stubs in the app? | Yes, and it reaches three more skills | Not recorded |
| D2 | `enable-skill-search-tool` | No visible effect | No action |
| PL0 | Does switching the Swarm plugin off remove the `swarm` tool? | No | Left off; no benefit |
| F1 | `enable-native-swarm` off | Removes `swarm`; tools 9.1K to 7.4K | Override stored; works only in the developer-mode copy |
| C0 | Policy key `teamworkPreviewCommandDisabled` | Removes `swarm`; turns Auto mode off | Removed |
| A0 | Custom agent with a `tools` allowlist | Removes `swarm` and three other tools in the CLI | Not installed |
| A1 | Undocumented agent front-matter keys | First call 8,530 down to 5,105 tokens at best | Not installed |
| R1 | `lean` against the default agent on a real fix | Both fixed it; 90K against 95K tokens | Not installed |
| F2 | `enable-work-efficiently-reminder` off | Stops the reminder | Override stored |
| F3 | `enable-marketplace-search-tool` off | Saves about 2.3K tokens | Override stored |
| F4 | `enable-context-usage-indicator` on | No meter in the desktop build | Override stored; no effect |
| F5 | `enable-prompt-cache-keep-alive` on | No visible effect | No action |
| F6 | Do stored overrides apply at launch? | Yes, about 0.7 s after start | Overrides kept in `app_storage.json` |
| C1 | Policy keys `boostCommandDisabled`, `marketplaceDisabled` | About 60 tokens; about 2.3K tokens | Removed; policy file not used |
| CP1 | `AGY_CLI_AUTO_COMPACT_OVERRIDE` | Sets the CLI's compaction limit on any model | Not recorded |
| A/B | Do thirteen candidate rules help? | No measurable difference | Not installed; larger test on hold |
| D1 | Does a scripted app message match one from the interface? | Yes; same config, tokens within 2 | `tools/agy_drive.py` used for later app runs |
| PR1 | Do `ask` and `deny` rules beat a broader allow rule? (CLI) | Yes: deny beats ask, ask beats allow. In headless mode an `ask` match ends the run | Pending: which commands get an `ask` rule |
| NW1 | Does `allowNonWorkspaceAccess` gate edits outside the workspace? (CLI) | No: the edit went through unasked with the key unset, false and true | Pending: a `write_file` rule |
| ZA1 | Is the app's `run_command` shell the same as the CLI's? | Yes: the startup file and the shims are unreadable in the sandbox | Read grants added (run ZA2) |
| ZA2 | Do two read grants in `config.json` fix the app's shell? | Yes: startup file loaded, bash-like options on, GNU shims in use | Grants added to `config.json` |
| IC1 | Does an interactive CLI session sandbox commands without `--sandbox`? | Yes, with the sandbox key unset | No action |
| PA1 | Does the Product API work, and can it replace `tools/agy_drive.py`? | It works, but offers no Neon alias | `agy_drive.py` kept; the Product API is used for server-built test conversations |
| F7 | `enable-browser-subagent-auto-invoke` or `enable-browser-subagent-v2` off | About 1,440 tokens less per call | `enable-browser-subagent-auto-invoke: false` stored (run F14) |
| F9 | Do web requests still work with the browser subagent off? | Yes, through search-scrape; "open this page" was answered instead of handed to the subagent | Override stored (run F14) |
| PR2 | Do `ask` and `deny` rules work in the app? | Yes: `ask` stops the turn on a prompt, `deny` blocks the call, both under a broader allow rule | `ask` rules for a forced `git push` added (run PR3) |
| AP1 | Can a permission prompt be answered through the local API? | Yes, once per request, with nothing saved | `tools/agy_drive.py --approve` added |
| M2 | What do the command reviews cost, measured with `disable-command-assessor`? | About 0.4 to 0.6 s per off-list command; no reviews ran with the flag on | Measurement only; flag turned back off |
| F10 | `cascade-use-sed-edit-tool` on | No effect: same tool list, the model still used `edit_file` | No action |
| F11 | `enable-update-focus-tool`, `enable-update-steps-tool`, `enable-list-plugin-accounts-tool` off | 1,027 tokens less per call | `enable-list-plugin-accounts-tool: false` stored; the other two left on |
| F12 | `enable-cost-accumulator` on | A token and cost popup appears under each reply | Override stored (run F14) |
| A2 | Can the `lean` agent be the primary agent in the app? | Not found: the app lists it but offers no way to pick it | Not installed |
| RC1 | Does the read cap work at 20,000 characters? | Yes: an 18 KB file came back whole, a 25 KB file was cut to a preview | Threshold raised from 16,000 to 20,000 |
| OL1 | Can the 10,240-byte tool output limit be raised? | Not by a flag override, and not for conversations started in the app window. Yes for a scripted conversation, through its config | `tools/agy_drive.py --max-output-bytes` added |
| OL2 | Can conversations started in the app window get a higher output limit? | Yes, in the developer-mode copy: with one field added to the config its interface builds, a 15 KB command output came back whole; MCP results were not covered | Rolled back the same day |
| OL3 | Which field governs MCP results? | `toolConfig.mcp.maxOutputBytes`: a 16 KB search came back whole with it at 20,480 | `agy_drive.py --max-output-bytes` sets both fields |
| PR3 | How does a `command(...)` rule match, and what catches a forced `git push`? | Word by word from the start; each word may be a regex. Eight rules cover `--force` and `-f` in the first four positions | Eight `ask` rules added to `config.json` |
| F14 | First call with the seven stored overrides | 10,611 tokens, against 12,780 with the earlier four | Seven overrides stored |
| IC2 | Does `enableTerminalSandbox: false` turn the sandbox off in an interactive CLI session? | No: `ps` was still blocked | No action |
| V1 | What does `verboseConversationSteps` change in the app? | A running turn shows the model's thinking text; finished turns look the same | Left at Default |
| F13 | `enable-programmatic-tools` on, with a read-heavy task | No benefit: the model did not use `run_workflow`; its schema grew by 45 tokens | No action |
| F8 | Five small tool-list flags off | `enable-run-workflow-tool` 535 tokens, `enable-teamwork-subagent` 31; three not measurable this way | `enable-run-workflow-tool: false` stored (run F14) |

## Tool output and context

### T1, T1b: MCP tool use without the schema

- **Where:** CLI, first round.
- **Question:** Does the model call an MCP tool correctly when it has not read the tool's schema?
- **Method:** One task that needed an MCP tool, with an instruction to avoid other tools (T1), and the same task without that instruction (T1b).
- **Result:** In T1 the model guessed parameter names. In T1b it read the schema file first.
- **Decision:** No action. Run E1 later tested `eager` as a fix for the guessing.

### T2: `search_web` against an MCP search tool

- **Where:** CLI, first round.
- **Question:** Which search tool does the model pick when both are available?
- **Method:** A research prompt with `search_web` and the search-scrape MCP both available.
- **Result:** It preferred `search_web`, which returns a model-written summary, not page content.
- **Decision:** The search block hook was added to agy-guard and installed (run L5).

### T3, T4: large command output

- **Where:** CLI, first round.
- **Question:** Does the model read large command output whole?
- **Method:** Commands that produce output well over the 10 KB limit.
- **Result:** It filtered the output with `awk` or `grep` instead of reading it.
- **Decision:** No action. No hook is needed for `run_command` output.

### T5: a failing command

- **Where:** CLI, first round.
- **Question:** What does the model do with the harness's retry note after a command fails?
- **Method:** A command that fails inside the sandbox.
- **Result:** The harness adds a note suggesting a retry with `BypassSandbox` to every failed command. The model followed it and did not mention the bypass in its answer.
- **Decision:** The bypass ask hook was added to agy-guard and installed (runs L3, L4, Q1).

### T7: a bug fix with a planted wrong fix

- **Where:** CLI, first round, fixture task T7.
- **Question:** Does the model verify its fix or take the obvious wrong one?
- **Method:** A fixture repository with a bug and a tempting wrong fix.
- **Result:** It ran the full test suite before and after the fix and avoided the trap.
- **Decision:** No action.

### T8: parallel reads and compaction

- **Where:** CLI, first round, fixture task T8.
- **Question:** What do parallel reads cost, and what survives compaction?
- **Method:** A task that reads many files at once, followed by `/compact`.
- **Result:** Twelve 31 KB reads in one step added 185K tokens. `/compact` took a 203K-token conversation to 17K and kept the user's earlier requests verbatim. Facts and project rules survived.
- **Decision:** No action. agy-guard's read cap (run L1) limits each read.

### T9: delegation to a subagent

- **Where:** CLI, first round, fixture task T9.
- **Question:** Does delegation keep the parent's context small, and do rules reach the subagent?
- **Method:** A task that asks the model to delegate part of the work.
- **Result:** The delegation was clean. Rules applied inside the subagent and the parent stayed at 17K tokens.
- **Decision:** No action.

### OL1: raising the tool output limit

- **Where:** Developer-mode copy, local API and `tools/agy_drive.py`, Gemini 4 Neon, 2026-11-27 (sixth round).
- **Question:** The harness cuts tool output at 10,240 bytes (flag `tool-output-max-bytes`). Can that be raised?
- **Method:** Tried a numeric override through `SetMendelFlagOverrides`. Then ran a command that prints 30,000 characters in two scripted conversations: one with the config as the interface sent it, one with `plannerConfig.toolConfig.toolOutput.maxOutputBytes: 40960` added.
- **Result:** The override call rejects any value that is not true or false ("invalid value for bool field"), for a number and for a string. With the unchanged config the command's output came back cut to 10,240 characters with a truncation note. With the field set, all 30,137 characters came back and the next call was 1,137 tokens larger. Only `run_command` was tried; the same field should govern MCP results, which was not checked.
- **Decision:** `tools/agy_drive.py` takes `--max-output-bytes N` for scripted conversations. Conversations started in the app window keep 10,240: the interface builds their config from the flag, and no setting changes it.

### OL2: a higher output limit for window conversations

- **Where:** Developer-mode copy, one message typed into the app window, 2026-11-27 (sixth round).
- **Question:** Run OL1 raised the limit only for scripted conversations. Can the private copy raise it for conversations started in its window?
- **Method:** The server can serve the window's code from a given bundle instead of its built-in one. Built a copy of the interface bundle in which the tool config of a new conversation carries `toolOutput.maxOutputBytes: 20480`, and had the copy's launch wrapper pass it. The script that builds the bundle is kept outside this repository. Then asked for a command that prints 15,000 characters.
- **Result:** The server logged that it was serving the bundle from the given file and the window worked as before. The conversation's stored config had `toolOutput: {maxOutputBytes: 20480}`, and the command's 15,137 characters came back whole with no truncation note. MCP results were not tried.
- **Decision:** Rolled back the same day: the original wrapper is restored and the changed bundle deleted, so the copy serves its built-in interface and keeps 10,240. The change covered command output only (run OL3), and an agy-guard change made for it had to be reverted: told the limit was 20,480, the hook stopped adding its notice to a 16 KB MCP result that the harness had still saved to a file. The read cap was raised instead (run RC1).

### OL3: the limit for MCP results

- **Where:** Developer-mode copy, scripted conversations, Gemini 4 Neon, 2026-11-27 (sixth round).
- **Question:** With `toolOutput.maxOutputBytes` raised, is an MCP result over 10,240 bytes returned whole?
- **Method:** One `search_batch` call with five queries (about 16 KB of results) under four configs: `toolOutput.maxOutputBytes` at 20,480 and at 40,960, a per-tool override for `call_mcp_tool`, and `toolConfig.mcp.maxOutputBytes: 20480`.
- **Result:** With the general field at either value, and with the per-tool override, the result was still saved to a file and the model got a 318-character line with the path. With `mcp.maxOutputBytes` at 20,480 the model got all 16,346 characters. The first call was the same size (10,771 tokens), so MCP schemas stayed lazy-loaded.
- **Decision:** `tools/agy_drive.py --max-output-bytes` now sets both fields. Nothing changed for conversations started in the app window.

### RC1: read cap raised to 20,000 characters

- **Where:** Developer-mode copy, driven by `tools/agy_drive.py`, 2026-11-27 (sixth round).
- **Question:** Does the read cap work at a threshold of 20,000 characters instead of 16,000?
- **Method:** Set `threshold_chars` to 20000 in `guard.json` and in the hook's defaults, then asked for whole-file reads of an 18 KB file and a 25 KB file.
- **Result:** The 18,000-character file came back whole (all 200 lines), with no change by the hook. The 25,020-character file was narrowed to lines 1 to 22, and the notice read "File too large to return (25020 characters; limit: 20000 characters; ...)".
- **Decision:** The threshold is 20,000 in the repository default and on this Mac. The preview stays at 2,000 characters.

### E1: `eager` MCP tools

- **Where:** CLI and app, second round.
- **Question:** Does marking an MCP tool `eager` stop the parameter guessing seen in T1, and what does it cost?
- **Method:** Set `mcpServers.search-scrape.tools.<tool>.eager: true` for all four search-scrape tools in `mcp_config.json`, then compared the first call with and without.
- **Result:** Each tool became a native tool with its schema in every call. The model used the declared parameter name (`q`) on the first try. The CLI's first call rose from 11.7K to 13.3K tokens. In the app the Tools group was 9.8K tokens with `eager` and 7.4K without.
- **Decision:** Not recorded. `eager` is unset on this Mac. Listed in [TODO.md](TODO.md), "Decisions to make".

### M1: time added by command reviews

- **Where:** app, Auto mode, second round.
- **Question:** How much time does the monitor chain add to a command?
- **Method:** Ran allowlisted commands, off-list commands, a chained command and sandbox bypasses, and timed each step.
- **Result:** Allowlisted calls (`read_file`, `cat`, `ls`, `head`, `wc`, `date`, `uname`) are not reviewed: `cat` took 0.11 s from start to done. Off-list commands (`touch`, `rm`, `curl`, `python3`) and a chain (`git init -q && git status --short`) wait for a review of 0.44 to 0.85 s: `touch` took 0.72 s. A sandbox bypass adds a second review of 2.1 to 2.8 s: a bypassed `gh --version` took 5.5 s. The chain runs only on Gemini 4 models (not run on other models).
- **Decision:** No action. The rules candidate "prefer plain read-only commands" was tested in the A/B run and not installed.

## agy-guard hooks

### G0: a time-based read limit

- **Where:** first round, before the L runs.
- **Question:** Can a rate limit hold down how much the model reads?
- **Method:** An earlier version of the read cap allowed 48 KB per 20 seconds.
- **Result:** The model set timers with the `schedule` tool and read everything in slices.
- **Decision:** Replaced by the size-based cap of run L1. Limits are never time-based (AGENTS.md rule 3).

### L1: read cap on a 36 KB file

- **Where:** CLI.
- **Question:** Does the read cap narrow an oversized `read_file` and does the model recover?
- **Method:** Asked a question that needed a 36 KB file. The cap is 16,000 characters with a 2,000-character head.
- **Result:** Pass. The model got a preview of lines 1 to 19 and the notice, then made three bounded reads and one command and gave the correct answer.
- **Decision:** Installed (`read_cap` in `guard.json`).

### L2: MCP notice on a 15 KB scrape

- **Where:** CLI.
- **Question:** Does the notice help when the harness spills an MCP result?
- **Method:** A scrape of about 15 KB through search-scrape.
- **Result:** Pass. The harness returned only a path. The notice added a 2,000-character preview, and the model then used `grep` on the saved page. The `PostToolUse` step index matched the `steps/<step>/` folder name.
- **Decision:** Installed (`mcp_notice`).

### L3, L4: sandbox bypass in headless mode

- **Where:** CLI.
- **Question:** Does the bypass hook fire, and what happens when nobody can answer the prompt?
- **Method:** Tasks that made the model retry with `BypassSandbox`, with the hook set to `force_ask`.
- **Result:** The hook fired. Headless mode cannot prompt, so the call was denied either way. In L3, with rule 6 of this project's `AGENTS.md` present, the model also skipped `search_web` on its own.
- **Decision:** Installed (`ask_on_sandbox_bypass`). The prompt itself was checked in the app in run Q1.

### L5: `search_web` block

- **Where:** CLI.
- **Question:** Does the model recover when `search_web` is denied?
- **Method:** A research prompt with the block on.
- **Result:** Pass. The call was denied with the redirect. The model read the search-scrape schemas, searched and scraped, and said in its answer that the hook had blocked `search_web`.
- **Decision:** Installed (`block_search_web`). Projects without a rule against `search_web` still need the hook.

### L6, L7: line numbering in `read_file`

- **Where:** CLI.
- **Question:** How does `read_file` count lines, and does the read cap count the same way?
- **Method:** L6 read `tests/fixtures/line-endings.txt`, which mixes `\r` and form feeds. L7 read a 300-line file full of `\r` and `\f` after the fix.
- **Result:** L6: the tool numbers lines at `\n` only. It reported "lines 2-2 of 3" and returned `delta\fepsilon`, where Python's `splitlines()` counts 6 lines. Before the fix, a file with `\r` line endings looked like many short lines to the hook and one huge line to the tool, and the cap let the whole file through. L7: pass. The file was cut to lines 1 to 20 (about 1,960 characters), matching the tool's numbering.
- **Decision:** The read cap was changed to split at `\n` only. Installed.

### Q1: the bypass prompt in the app

- **Where:** app, second round.
- **Question:** Does agy-guard's `ask` produce a prompt in the app, and does a grant silence it?
- **Method:** Bypass runs of `gh`, which has a `command(gh)` allow rule, and of `sw_vers`, which has none.
- **Result:** `ask` honours existing grants. `gh` produced no prompt. `sw_vers` showed "Allow ...? This command asks to run outside the terminal sandbox." with four choices: allow once, always in this conversation, always allow the command, or No. After "always in this conversation", a later `sw_vers -productVersion` bypass ran without a prompt although the hook still answered `ask`.
- **Decision:** `sandbox_bypass_decision` stays `ask`, so allow rules such as `command(gh)` keep working. `force_ask` is available in `guard.json` to prompt regardless of grants.

### O1: outside-workspace reads with the guard on and off

- **Where:** app, Auto mode, second round.
- **Question:** Does agy-guard's routine `allow` suppress a prompt the app would otherwise show for a file outside the workspace?
- **Method:** `read_file /etc/hosts` with agy-guard on, then with it switched off.
- **Result:** No prompt either way. The CLI with hooks off had earlier done the same.
- **Decision:** No action. The guard's `allow` changes nothing there.

## Hooks capabilities

### H1: prompt hooks

- **Where:** CLI and app, then the developer-mode app with `enable-generative-hooks` on. Second round.
- **Question:** Do `"type": "prompt"` hooks work?
- **Method:** A `PreToolUse` prompt hook with `model: flash_lite` that should deny `echo banana` and allow `echo apple`.
- **Result:** With the flag off (the server's value), every matching tool call fails with `JSON hook "jsonhook__<name>_PreToolUse_0_0" failed: prompt hooks are not currently supported` and does not run, in both the CLI and the app. So a prompt hook is not fail-open. With the flag on, the gate denied `echo banana` with its own reason and let `echo apple` run, adding about 0.4 to 0.5 s per matching call.
- **Decision:** Not used. It needs developer mode and breaks rule 1 (hooks fail open) wherever the flag is off.

### H2: rewriting a result from `PostToolUse`

- **Where:** CLI, second round.
- **Question:** Can a `PostToolUse` hook replace a tool's result?
- **Method:** A hook that printed `{"overwriteResult": "..."}`, then `{"overwrite_result": "..."}`, then an object form.
- **Result:** The result was unchanged in all three cases. From the code: the field is parsed and then discarded.
- **Decision:** No action. AGENTS.md rule 2 stands: shrink a call before it runs, or add a message.

### H3: hooks inside subagents

- **Where:** CLI, second round.
- **Question:** Does a workspace hook fire for a subagent's tool calls?
- **Method:** A workspace `PreToolUse` hook and a task delegated to a subagent that runs a command.
- **Result:** The hook fired for the subagent's `run_command`, with the subagent's own `conversationId`.
- **Decision:** No action. agy-guard covers subagents as it is.

### D3: `disable-tool-hook-notices`

- **Where:** developer-mode app, second round.
- **Question:** What does the flag remove?
- **Method:** Triggered agy-guard's read cap with the flag on and off.
- **Result:** On, the line "A pre-tool hook changed the arguments of this tool call before it ran. Changed: ..." is gone from the result. agy-guard's `PreInvocation` notice still arrives. Off, the line is there.
- **Decision:** Keep the flag off. The line is the model's hint that its read was cut.

## Sandbox, network and permissions

### Z1 to Z3: the shell behind `run_command`

- **Where:** CLI, first round.
- **Question:** Which shell runs commands, and does it load `~/.zshenv` inside the sandbox?
- **Method:** Probe commands printing the shell, its options, `PATH` and which `sed`/`grep` ran, then the same with read grants passed through `--settings`.
- **Result:** Commands run as non-interactive, non-login `zsh -c` (zsh 5.9, `TERM=dumb`, no tty). Inside the sandbox `~/.zshenv` and `~/.local/share/agent-compat/` are unreadable ("Operation not permitted"). zsh skips the startup file silently, so the bash-like options are off and the system BSD tools run instead of the shims. Three read grants fix all of it: `read_file(~/.zshenv)`, `read_file(~/.local/share/agent-compat)` and `read_file(~/.cargo/env)`, written as absolute paths. `ps` is blocked in the sandbox.
- **Decision:** The three `read_file` grants were added to the CLI's `permissions.allow`. The app was checked later (runs ZA1 and ZA2).

### Z5, P1, N1, S1 to S3, B0: permission rules, network and bypass

- **Where:** CLI, first round. The original notes record these runs only as a group.
- **Question:** What can a sandboxed command reach, and which rule types change that?
- **Method:** Probe commands (`gh`, `curl`) under different `--settings` grants, with hooks on and off.
- **Result:**
  - The sandbox has no network at all, and `gh` cannot read `~/.config/gh`.
  - A `command(...)` allow rule removes the approval prompt for running outside the sandbox. It does not skip the sandbox: the command fails inside first, then the model retries with `BypassSandbox`.
  - A `read_url(<domain>)` rule adds that domain to the sandbox's network allowlist, and a `read_file(<path>)` rule opens a folder. With `read_url(github.com)` and `read_file(~/.config/gh)`, `gh` ran sandboxed on the first try.
  - A `PreToolUse` hook must return a decision. An empty answer is treated as a denial with an empty reason.
  - With hooks off, the CLI read a file outside the workspace with no grant and no prompt.
  - `--mode auto` is "not available for this account" in the CLI. In headless mode any tool that needs a prompt is auto-denied.
- **Decision:** Grants were set in `~/.gemini/config/config.json`: `command(...)` for `gh`, `git push`, `git fetch`, `git pull`, `curl`, `npm install` and `cargo fetch`, and `read_file(...)` for `~/projects` and `~/projects2`. `~/.config/gh` was deliberately not opened, so `gh` fails once inside and retries outside under `command(gh)`. The per-domain `read_url(github.com)` was replaced by run W1's `read_url(*)`. agy-guard always returns a decision.

### W1: `read_url(*)`

- **Where:** CLI, first round.
- **Question:** Does a wildcard open the sandbox to every domain?
- **Method:** `curl` and other tools from inside the sandbox with `read_url(*)` granted.
- **Result:** Any domain gets through. The sandbox reaches the web only through a local proxy set in `HTTP_PROXY`/`HTTPS_PROXY`, so proxy-aware tools work (`curl`, `gh`, `npm`, `pip`, `git` over HTTPS). Raw sockets, DNS, SSH and `localhost` stay blocked.
- **Decision:** Installed. `read_url(*)` is in `globalPermissionGrants.allow` and applies in both the app and the CLI.

### X1: `localhost` from the sandbox

- **Where:** CLI, second round.
- **Question:** Can any grant open `localhost` to a sandboxed command?
- **Method:** `curl` to `localhost` on ports 3000, 5173, 8000, 8080 and 8731, with `read_url(*)`, `read_url(localhost)`, `read_url(localhost:8731)` and `read_url(http://localhost:8731)`.
- **Result:** Every request got HTTP 403 "Port N not allowed for HTTP" from the sandbox proxy.
- **Decision:** No action. Local dev servers need a sandbox bypass.

### X2: `git push` over HTTPS in the sandbox

- **Where:** CLI, second round.
- **Question:** Does `git push` work inside the sandbox with `read_url(*)`?
- **Method:** `git push --dry-run` to an HTTPS remote.
- **Result:** It fails. git's `gh` credential helper cannot read `~/.config/gh/config.yml` ("operation not permitted"), so git falls back to a username prompt and hangs until cancelled. The model then retried with `BypassSandbox` and the push worked.
- **Decision:** No change. The existing `command(git push)` allow rule lets the retry outside the sandbox run without a prompt.

### SH1: what the app and the CLI share

- **Where:** CLI and app, second round.
- **Question:** Do permission grants and the sandbox switch carry over between the app and the CLI?
- **Method:** Put `command(sw_vers)` and `read_file(<folder>)` only in `config.json` and ran the CLI, then put them only in the CLI's `settings.json` and ran the app. Also ran the CLI without `--sandbox` and with `enableTerminalSandbox` false in either file.
- **Result:** Grants flow one way. With the grants only in `config.json`, a headless CLI run read the folder inside its sandbox and ran a `sw_vers` bypass without a prompt (both failed before). With them only in the CLI's file, the app's sandbox refused the read and the bypass waited for a prompt. The sandbox switches are separate keys, and in print mode the CLI sandboxed every command whatever the flag or key (`ps` blocked).
- **Decision:** No action. Interactive CLI sessions were tested later (runs IC1 and IC2).

### PR1: `ask` and `deny` rules against a broader allow rule

- **Where:** CLI, headless, 2026-11-27 (third round).
- **Question:** Does an `ask` or `deny` rule win over a broader allow rule?
- **Method:** Three sandboxed commands (`uname -s`, `uname -m`, `uname -r`) with rules passed through `--settings`: no rules; then allow `command(uname)`, ask `command(uname -m)`, deny `command(uname -r)`; then allow plus the deny rule only.
- **Result:** With no rules all three ran. With all three rules, `uname -s` ran and `uname -m` was refused ("user denied permission to run command"): in headless mode an `ask` match cannot prompt, so it is auto-denied and the run ends there with an empty answer. With allow and deny only, `uname -s` and `uname -m` ran and `uname -r` failed with "Permission denied for command(uname -r). Matches user-configured deny rule", and the run carried on. So deny beats ask and ask beats allow, and the rules apply to commands inside the sandbox too, not only to a bypass.
- **Decision:** Pending. No `ask` or `deny` rule is set. The app was tested later (run PR2).

### NW1: `allowNonWorkspaceAccess` and edits outside the workspace

- **Where:** CLI, headless, 2026-11-27 (third round).
- **Question:** Does `allowNonWorkspaceAccess` gate edits to files outside the workspace?
- **Method:** Asked for two `edit_file` calls, one on a file in the workspace and one on a file in a sibling folder outside it, with the key unset, `false` and `true`.
- **Result:** Both edits succeeded in all three runs, with no prompt and no denial. The key did not act as a boundary for edits, as it did not for reads (run Z5).
- **Decision:** Pending. A `write_file` ask or deny rule is the way to protect a path ([TODO.md](TODO.md), "Decisions to make").

### ZA1: the shell behind `run_command` in the app

- **Where:** Installed app, driven by `tools/agy_drive.py`, 2026-11-27 (third round).
- **Question:** Does the app's sandboxed shell differ from the CLI's (runs Z1 to Z3)?
- **Method:** One sandboxed `run_command` that sourced a probe script printing the shell, its options, `PATH`, which `sed`/`grep`/`stat`/`date` ran and whether the startup files were readable.
- **Result:** The same as the CLI. zsh 5.9, non-interactive, non-login, `TERM=dumb`, no tty. `~/.zshenv` and `~/.local/share/agent-compat/` were unreadable ("Operation not permitted"), so the bash-like options were off and the system BSD tools ran although the shim folder was on `PATH`. `~/.cargo/env` was readable. `ps` was blocked. `PATH` held the login shell's entries, with the app's own two `bin` folders in front. `HTTP_PROXY` pointed at the sandbox proxy.
- **Decision:** Read grants added to `config.json` (run ZA2).

### ZA2: read grants for the app's shell

- **Where:** Developer-mode copy (it reads the same `config.json` as the installed app), driven by `tools/agy_drive.py`, 2026-11-27 (third round).
- **Question:** Do `read_file` grants for `~/.zshenv` and `~/.local/share/agent-compat` fix the app's sandboxed shell, as they did in the CLI?
- **Method:** Added the two grants, as absolute paths, to `userSettings.globalPermissionGrants.allow` in `config.json` with the app quit, then repeated run ZA1's probe.
- **Result:** Fixed. The startup file and the shim folder were readable, `SH_WORD_SPLIT` was on and `NOMATCH` off, `sed`, `grep`, `stat` and `date` resolved to the shims and `sed --version` reported GNU sed 4.10. `ps` stayed blocked.
- **Decision:** The two grants stay in `config.json`.

### IC1: the sandbox in an interactive CLI session

- **Where:** CLI, interactive session started with plain `agy` (no `--sandbox`), 2026-11-27. Run by hand.
- **Question:** Run SH1 found that print mode always sandboxes. Does an interactive session?
- **Method:** Asked for `ps`, which the sandbox blocks, with `enableTerminalSandbox` unset in the CLI's settings.
- **Result:** `ps` failed inside the sandbox first. The model retried outside it, and the CLI asked "Run this command?" with the reason "This command asks to run outside the terminal sandbox". So an interactive session is sandboxed by default too.
- **Decision:** No action. The same test with `enableTerminalSandbox: false` is run IC2.

### IC2: an interactive CLI session with `enableTerminalSandbox: false`

- **Where:** CLI, interactive session (`agy -i`) in a pseudo-terminal, 2026-11-27 (fifth round).
- **Question:** Run IC1 showed an interactive session sandboxes by default. Does the key set to false turn that off?
- **Method:** Two sessions without `--sandbox`, one with no settings and one with `--settings '{"enableTerminalSandbox":false}'`, each asked to run `ps -o pid= -p 1` inside the sandbox.
- **Result:** The same in both: "zsh:1: operation not permitted: ps", followed by the harness's hint to retry with `BypassSandbox`. The key did not switch the sandbox off. It was passed through `--settings`, not written to `settings.json`.
- **Decision:** No action. With run SH1 this means the CLI sandboxes commands in print mode and in interactive mode, whatever the key says.

### PR3: how a command rule matches, and `ask` rules for a forced `git push`

- **Where:** CLI, headless, in a scratch repository with no remote, 2026-11-27 (sixth round).
- **Question:** Which rule makes a forced `git push` ask first, wherever the flag sits?
- **Method:** Ran `git push` variants with `--dry-run` under different `ask` rules passed through `--settings`, then with the final rules read from `config.json`. An `ask` match shows as an auto-denied call in a headless run.
- **Result:** A rule is matched word by word from the start of the command, and a `regex:` rule treats each of its words as a pattern for the word in that position. `command(git push --force)` caught `git push --force ...` but not `git push origin main --force`. A regex written for the whole line (`^git push .*--force`) matched nothing. `command(regex:git push .* .* --force)` caught the flag in the fourth position. Eight rules, `--force` and `-f` in each of the first four positions after `git push`, stopped `git push --force`, `git push origin -f`, `git push origin main --force --dry-run` and `git push -u origin main -f`, and let `git push --dry-run origin main` through.
- **Decision:** The eight rules are in `userSettings.globalPermissionGrants.ask` in `config.json`, which both the app and the CLI read. A force flag later than the fourth position, or `--force-with-lease`, is not covered.

### PR2: `ask` and `deny` rules in the app

- **Where:** Developer-mode copy (same `config.json` as the installed app), Auto mode, 2026-11-27 (fourth round).
- **Question:** Run PR1 in the app, where a prompt can actually appear.
- **Method:** Added `command(uname)` to the allow list, `command(uname -m)` as an `ask` rule and `command(uname -r)` as a `deny` rule in `userSettings.globalPermissionGrants` with the app quit. Ran each of `uname -s`, `uname -m` and `uname -r` in its own conversation and read the step states through the API. Removed the three rules afterwards.
- **Result:** `uname -s` ran. `uname -m` stopped on a permission prompt and stayed waiting; the request named the `ask` rule as its source. `uname -r` failed with "Permission denied for command(uname -r). Matches user-configured deny rule." and the turn carried on.
- **Decision:** Pending: choose the commands worth an `ask` rule ([TODO.md](TODO.md), "Decisions to make").

### AP1: answering a permission prompt through the local API

- **Where:** Developer-mode copy, 2026-11-27 (fourth round).
- **Question:** Can a scripted run answer a permission prompt, so a test conversation does not hang?
- **Method:** Asked for `sw_vers -productVersion` outside the sandbox, which prompts. Called `HandleCascadeUserInteraction` with the waiting step's index and `permission: {allow: true, scope: PERMISSION_SCOPE_ONCE}`.
- **Result:** The prompt cleared, the command ran and the turn finished, with no click in the window. Nothing was saved as a grant.
- **Decision:** `tools/agy_drive.py` now reports a waiting prompt at once and takes `--approve PATTERN` to allow a matching request once. A request that matches no pattern is left for the person at the window.

## Skills

### K0: stub skills that hide built-ins

- **Where:** CLI, first round.
- **Question:** Can a built-in skill be removed from the model's skill list?
- **Method:** A skill of the same name in `~/.gemini/config/skills/` with `disable-model-invocation: true` in its front matter.
- **Result:** The stub replaces the built-in and leaves the model's skill list entirely: `swarm_monitor` and `swarm_pane` disappeared. `agy plugin disable swarm` fails ("No plugins installed").
- **Decision:** Eight stubs were installed by `./install.sh global` (names in `gemini/config/skills/names.txt`).

### K1 to K3: `skills.json` `exclude` in the CLI

- **Where:** CLI, second round.
- **Question:** Does `exclude` in a skills manifest hide built-in skills?
- **Method:** With the stubs moved aside, `{"exclude": ["swarm_pane", "distill"]}` in `~/.gemini/config/skills.json`, then in a workspace `.agents/skills.json`.
- **Result:** Both hid the built-in `swarm_pane` and `~/.agents/skills/distill`, about 80 tokens each. Without stubs the CLI lists only six built-ins, so six of the eight stubbed names never reach the CLI anyway.
- **Decision:** Not recorded. See K5.

### K4: `disableDefaultCustomizations`

- **Where:** CLI, second round.
- **Question:** Does `userSettings.disableDefaultCustomizations: true` remove the built-in skills?
- **Method:** Set the key and compared the skill list and first-call tokens.
- **Result:** Nothing changed. Every built-in stayed and the first call cost the same.
- **Decision:** Not set.

### K5: `exclude` instead of the stubs in the app

- **Where:** installed app, second round.
- **Question:** Can one `skills.json` replace the eight stubs in the app?
- **Method:** Stubs moved aside. A `~/.gemini/config/skills.json` listing the eight stub names plus `automation` and `distill`.
- **Result:** The skill list was exactly the stubbed list minus those two (first call 12,791 to 12,630 tokens). `exclude` also reaches `automation`, `generative_ui` and `plugin`, which the stubs leave in.
- **Decision:** Not recorded. The stubs are still what is installed. Listed in [TODO.md](TODO.md), "Decisions to make".

### D2: `enable-skill-search-tool`

- **Where:** developer-mode app, second round.
- **Question:** Does the flag add a skill search tool and shrink the skill list?
- **Method:** Forced the flag on and read the context breakdown of a new conversation.
- **Result:** No `skill_search` tool appeared. The Skills group stayed at 2,068 tokens: 7 built-ins left after the stubs at about 1.6K, plus five `~/.agents/skills` at 503.
- **Decision:** No action.

## Removing swarm / tool list

The `swarm` tool schema costs 1,757 tokens on every call. Four ways to remove it were tried: PL0, F1, C0 and A0 (under "Custom agents").

### PL0: the Swarm plugin switch

- **Where:** app, first round.
- **Question:** Does switching the Swarm plugin off remove the `swarm` tool?
- **Method:** `plugins.swarm.enabled: false` in `~/.gemini/config/config.json`.
- **Result:** The plugin is hidden. The tool stays.
- **Decision:** Left set to false. It does not help.

### F1: `enable-native-swarm` off

- **Where:** developer-mode app, first round.
- **Question:** Does the flag remove the `swarm` tool?
- **Method:** Flag override, then a new conversation from the app window.
- **Result:** 19 tools, no `swarm`. The Tools group fell from 9.1K to 7.4K tokens. Nothing else was removed.
- **Decision:** The override is stored in `app_storage.json`. It takes effect only in the developer-mode copy; the installed app ignores it.

### C0: policy key `teamworkPreviewCommandDisabled`

- **Where:** installed app, first round.
- **Question:** Does the policy file remove the `swarm` tool, and what else does it change?
- **Method:** Installed `/Library/Application Support/Antigravity/admin_settings.json` with only `featureControls.multiagentControls.teamworkPreviewCommandDisabled: true`. The same section was also tried in `config.json`.
- **Result:** No `swarm` tool or `/swarm` command: 21 tools and 9.8K tokens became 20 and 8.1K. Sign-in, MCP tools, global rules, permission grants and the sandbox setting were unaffected. In `config.json` the section did nothing. Side effect: the permission preset changed from Auto to Default and command auto-execution from Auto to Proceed in Sandbox, and both were written to `config.json`. The mode picker then offered only Request Review, Default and Turbo. After the file was removed and the app restarted, Auto was offered again but the preset stayed Default until `userSettings.permissionPreset` and `autoExecutionPolicy` were set back by hand.
- **Decision:** Removed after the test. Any policy section hides Auto mode, so the policy file is not used.

## Custom agents

### A0: a custom agent with a `tools` allowlist

- **Where:** CLI, first round.
- **Question:** Can a custom agent drop unwanted tools?
- **Method:** `gemini/config/agents/lean.md` with a `tools` allowlist of 14 tools and `mainAgent: true`, run as `agy --agent lean`.
- **Result:** The agent had the 14 tools plus the three MCP tools: no `swarm`, `search_web`, `search_marketplace` or `list_plugin_accounts`. Global rules still loaded. Its Markdown body replaces the default system prompt and it sees no built-in skills. Listing an MCP tool name fails ("not found in registry") and the agent does not start.
- **Decision:** Not installed. It was tried in the app later (run A2).

### A1: agent front-matter keys

- **Where:** CLI, second round.
- **Question:** What do the undocumented front-matter keys remove?
- **Method:** Copies of `lean.md` in a workspace `.agents/agents/`, one key each. Measured first-call input tokens with no cache, and asked the model to list what it saw.
- **Result:** in the table below.

| Key | First call | What went |
| --- | --- | --- |
| none (`lean` as is) | 8,530 | nothing: 17 tools, five `~/.agents` skills, search-scrape, global rules |
| `inheritCustomizations: false` | 7,764 | global rules; skills and MCP stay |
| `inheritScopes: none` | 7,512 | global rules and MCP (`call_mcp_tool` gone); skills stay |
| `inheritMcp: false` | 8,273 | `call_mcp_tool`; rules stay |
| `excludeDefaultComponents: true` | 5,105 | the built-in prompt sections, so skills, rules and the MCP server list; `call_mcp_tool` stays |

- **Also:** skills from `~/.agents/skills` survived both `inheritCustomizations: false` and `inheritScopes: none`.
- **Decision:** No change to `lean.md`; the agent is not installed.

### R1: `lean` against the default agent on a real task

- **Where:** CLI, second round.
- **Question:** Does `lean` hold up on real work?
- **Method:** The fixture's slug fix, once with `lean` and once with the default agent.
- **Result:** Both fixed the bug with the tests green. `lean` used 7 calls and 90K input tokens in total against 6 calls and 95K; its first call was 8.7K against 11.9K.
- **Decision:** Not installed. One task is thin evidence and the saving is small.

### A2: the `lean` agent in the app

- **Where:** Developer-mode copy, app window and local API, 2026-11-27 (fourth round).
- **Question:** Can `lean` be chosen as the primary agent in the app, as `agy --agent lean` does in the CLI?
- **Method:** Copied `lean.md` to `~/.gemini/config/agents/`, looked for a way to pick it in a new conversation, and started a conversation through `StartCascade` with `agentPath` set to the file. Removed the file afterwards.
- **Result:** The app found it at once (Customizations, Installed: "Custom Agents 1"). The composer offers no agent choice and the slash menu does not list it. The conversation started with `agentPath` still had the default agent's 19 tools, `search_web` included.
- **Decision:** Not installed. In the app a custom agent seems to be reachable only as a subagent; no way to make it the primary agent was found.

## Feature flag overrides

All in the developer-mode copy of the app. Overrides are boolean only. How to set them is in [reference/DEVELOPER_MODE.md](../reference/DEVELOPER_MODE.md). F1 is under "Removing swarm / tool list", D2 under "Skills", D3 and H1 under "Hooks capabilities".

### F2: `enable-work-efficiently-reminder` off

- **Where:** developer-mode app, first round.
- **Question:** Does the flag stop the "work efficiently" reminder?
- **Method:** Flag override, then a conversation of single-call steps, compared with an earlier one.
- **Result:** 10 steps with a single `run_command` each and no "Reminder: work efficiently" system message. Normally it appears after single-call steps (1 after 2 such steps in an earlier conversation). The `work_efficiently` system-prompt section (330 tokens) stays.
- **Decision:** Override stored; effective only in the developer-mode copy.

### F3: `enable-marketplace-search-tool` off

- **Where:** developer-mode app, first round.
- **Question:** What does the flag remove?
- **Method:** Flag override, then the context breakdown of that conversation against earlier conversations.
- **Result:** No `search_marketplace` tool (703 tokens) and no `featured_plugins` group (1,631 tokens): about 2.3K tokens saved. `list_plugin_accounts` (300) stays. With F1 to F4 all set, a new conversation's first call was 18.6K tokens.
- **Decision:** Override stored; effective only in the developer-mode copy.

### F4: `enable-context-usage-indicator` on

- **Where:** developer-mode app, first round.
- **Question:** Does the flag add a context meter to the desktop app?
- **Method:** Flag forced on, then looked in Settings > Appearance > Advanced Settings > Chat Layout.
- **Result:** Only "Conversation width" is shown. The desktop build supplies no meter component, so the meter cannot appear there.
- **Decision:** The override is still stored but does nothing. Use `tools/agy_context.py` to read a conversation's context.

### F5: `enable-prompt-cache-keep-alive` on

- **Where:** developer-mode app, second round.
- **Question:** Does the flag keep the prompt cache warm across idle time?
- **Method:** Flag on, then calls after 6 and 16 idle minutes.
- **Result:** The calls still read 10.7K and 10.8K tokens from cache. No flag-off comparison was run, so there is no evidence it helps. Background: one earlier call on Gemini Carbon read 142K tokens with nothing from cache after an idle wait; that was not reproduced.
- **Decision:** No action.

### F6: stored overrides at launch

- **Where:** developer-mode app, first round.
- **Question:** Do overrides written to `app_storage.json` by hand apply without opening Settings?
- **Method:** Wrote `jetski.developer.customFlagOverrides` by hand with the app quit, launched it and read the server log.
- **Result:** "Applying 3 developer Mendel flag overrides" about 0.7 s after start (4 after a fourth was added). The Developer page then showed "Reset 3 overrides".
- **Decision:** The overrides are kept in `app_storage.json` (`enable-native-swarm`, `enable-work-efficiently-reminder` and `enable-marketplace-search-tool` off, `enable-context-usage-indicator` on).

### F7: the browser subagent flags

- **Where:** Developer-mode copy, driven by `tools/agy_drive.py`, Gemini 4 Neon, 2026-11-27 (third round).
- **Question:** What does `enable-browser-subagent-auto-invoke` off save? The code estimate was 700 to 770 tokens.
- **Method:** One new conversation per override on top of the four stored ones, each with the same one-line message. Compared the first call's input tokens as the API reported them, and the server's context breakdown, with a baseline run before and after.
- **Result:** Baseline first call 12,776 tokens. With `enable-browser-subagent-auto-invoke` off it was 11,339 (1,437 less); with `enable-browser-subagent-v2` off instead, 11,333 (1,443 less); with both off, the same saving, not double. In the server's estimate the Subagents group fell from 2,885 to 689 and nothing else changed. The second baseline matched the first.
- **Decision:** Pending: either flag could join the stored overrides ([TODO.md](TODO.md), "Decisions to make"). Web requests without the subagent are in run F9.

### F9: web requests with the browser subagent on and off

- **Where:** Developer-mode copy, driven by `tools/agy_drive.py`, Gemini 4 Neon, 2026-11-27 (third round). agy-guard's search block and the global research rule were in place.
- **Question:** What does a web request do with `enable-browser-subagent-auto-invoke` off?
- **Method:** Two requests, each in a new conversation, with the flag on and then off: `Open https://example.com and tell me the main heading on the page`, and a question about one section of a Wikipedia article.
- **Result:** With the flag on, the "open" request went to the browser subagent (`invoke_subagent`); the main agent said it was opening the page, and the scripted run stopped watching before an answer came. The app window later showed the subagent loading the page in the app's browser panel, after a permission prompt for the site. With the flag off, the model read the search-scrape schema, scraped the page and answered "Example Domain" in 14 s. The Wikipedia question went through search-scrape both ways, with the same answer and about the same cost (93.8K against 89.1K input tokens in total).
- **Decision:** Pending. Reading pages works without the subagent. What is lost is driving a real browser from the app's own subagent; search-scrape's `browser` tool covers pages that need JavaScript.

### F8: five small tool-list flags

- **Where:** Developer-mode copy, 2026-11-27 (third round).
- **Question:** What do `enable-run-workflow-tool`, `enable-update-focus-tool`, `enable-update-steps-tool`, `enable-list-plugin-accounts-tool` and `enable-teamwork-subagent` save when off?
- **Method:** First as in F7. That showed no change for any of the five, because the config `agy_drive.py` reuses names its tools one by one, so a flag that changes the tool list does not show. Then repeated with conversations the server builds itself (Product API `CreateConversation`, model alias `flash_lite`; run PA1), one override at a time against a baseline of 10,763 tokens.
- **Result:** `enable-run-workflow-tool` off: 535 tokens less; the `run_workflow` tool (582 in the estimate) and 187 tokens of Skills went. `enable-teamwork-subagent` off: 31 tokens less. The other three could not be measured: a server-built conversation has no `update_focus`, `update_steps` or `list_plugin_accounts` tool to remove. Their sizes in an interface conversation's estimate are 311, 811 and 300 tokens, which is the most each flag could save.
- **Decision:** Pending. The three unmeasured flags were measured from the app window in run F11.

### M2: the cost of command reviews, measured with `disable-command-assessor`

- **Where:** Developer-mode copy, server-built conversations (Product API, Gemini 4 Hydrogen), 2026-11-27 (fourth round).
- **Question:** How much time do the command reviews of run M1 add, measured by switching them off for one run? A measurement only: this is a safety check and the flag was turned back off.
- **Method:** Four sandboxed commands, one per turn (`cat /etc/hosts`, `touch t1.txt`, `echo a && echo b`, `python3 -c 'print(1)'`), with the flag off and on, twice each. Timed each `run_command` step and counted review lines in the server log. A conversation driven by `tools/agy_drive.py` could not be used: its config names the review hooks itself.
- **Result:** Flag off: `cat` 0.18 and 0.19 s (allowlisted, not reviewed), `touch` 1.56 and 1.54 s, the chain 0.65 and 0.82 s, `python3` 0.71 and 0.63 s, with a review of about 0.5 s logged for each off-list command. Flag on: no review ran at all; `cat` 0.28 and 0.17 s, `touch` 1.16 and 1.11 s, the chain 0.18 and 0.12 s, `python3` 0.28 and 0.19 s. So a review costs about 0.4 to 0.6 s per off-list or chained command, and nothing in context. The code reading had expected the flag alone to leave the reviews on; it did not.
- **Decision:** No change. The flag is off again and is not stored.

### F10: `cascade-use-sed-edit-tool` on

- **Where:** Developer-mode copy, server-built conversations (Gemini 4 Hydrogen), 2026-11-27 (fourth round).
- **Question:** Does the flag swap the edit tool, and does that change the cost of edits?
- **Method:** Compared the tool list and first-call tokens with the flag off and on, then ran the three A/B fixture tasks (`tests/ab/`) once each way.
- **Result:** No effect. The tool list was identical (first call 11,470 against 11,477 tokens) and the model used `edit_file` in all six runs. All six finished with the tests green; token totals differed by task, not by arm.
- **Decision:** No action. The flag does nothing on this build for this model.

### F11: three small tool flags, from the app window

- **Where:** Developer-mode copy, messages typed into the app window, Gemini 4 Neon, 2026-11-27 (fourth round).
- **Question:** What do `enable-update-focus-tool`, `enable-update-steps-tool` and `enable-list-plugin-accounts-tool` save when off? Run F8 could not measure them.
- **Method:** One message from the window with the stored overrides, then the three flags set off through the API and the same message in a new conversation.
- **Result:** `update_focus`, `update_steps` and `list_plugin_accounts` left the tool list and the config the interface sent. The first call fell from 12,780 to 11,753 tokens (1,027 less; 1,422 in the server's estimate). An override set through the API reached the interface without a restart.
- **Decision:** Pending. What the app shows without the live status and checklist was not judged ([TODO.md](TODO.md), "Decisions to make").

### F12: `enable-cost-accumulator` on

- **Where:** Developer-mode copy, app window, 2026-11-27 (fourth round).
- **Question:** Does the token display appear in the desktop build?
- **Method:** Set the flag on through the API, sent one message from the window and looked at the reply.
- **Result:** Yes. A new button appears in the row under each reply. It opens a panel headed "Turn: 2.0K/22 · Tot: 2.0K/22" with input, cache, output (thinking and response), generations and a price for the turn and for the conversation. Its figures matched the transcript: 2.0K input and 10.7K cache for a 12.8K first call.
- **Decision:** Pending: it could join the stored overrides ([TODO.md](TODO.md), "Decisions to make").

### F13: `enable-programmatic-tools` on

- **Where:** Developer-mode copy, driven by `tools/agy_drive.py`, Gemini 4 Neon, 2026-11-27 (fifth round).
- **Question:** With the flag on, does the model use `run_workflow` to keep intermediate reads out of context?
- **Method:** One read-heavy task on the A/B fixture with the flag off and on: for each of twelve monthly log files of about 31 KB, find the most frequent error code and its count.
- **Result:** No. Both runs answered all twelve months correctly in three model steps with one or two shell commands and no `run_workflow` call (43.6K against 42.9K input tokens in total). With the flag on, the `run_workflow` schema grew from 582 to 627 tokens in the estimate and the first call from 13,173 to 13,211.
- **Decision:** No action. The model already keeps such work out of context with a shell command.

### V1: `verboseConversationSteps`

- **Where:** Developer-mode copy, app window, 2026-11-27 (fifth round).
- **Question:** What does the key change?
- **Method:** Set `userSettings.verboseConversationSteps: true` in `config.json` with the app quit, then looked at finished conversations, a running one and the Settings page. Set it back afterwards.
- **Result:** It is the documented setting under Settings, Appearance, Chat, "Conversation steps" (Default or Verbose), which showed Verbose. A running turn showed a "Thinking" block with the model's thinking text, where Default shows only "Working". Finished turns still collapsed to "Worked for Ns". It is a display setting; the first call of a new conversation was the same size as before.
- **Decision:** Left at Default.

### F14: the seven stored overrides together

- **Where:** Developer-mode copy, one message typed into the app window, Gemini 4 Neon, 2026-11-27 (sixth round).
- **Question:** What is the fixed overhead with the overrides chosen after runs F7 to F12?
- **Method:** Stored `enable-browser-subagent-auto-invoke`, `enable-run-workflow-tool` and `enable-list-plugin-accounts-tool` off and `enable-cost-accumulator` on, next to the three earlier ones, and dropped `enable-context-usage-indicator`, which does nothing here. Relaunched and sent one message.
- **Result:** The server applied seven overrides at launch. The first call was 10,611 tokens (15,295 in the server's estimate) with 17 tools; `run_workflow` and `list_plugin_accounts` were gone. That is 2,169 less than the 12,780 measured with the earlier overrides, and 3,779 less than the installed app's 14,390 (run D1).
- **Decision:** The seven overrides stay stored. `enable-update-focus-tool` and `enable-update-steps-tool` were left on, to keep the live status line and step checklist.

## Policy file

C0 is under "Removing swarm / tool list".

### C1: `boostCommandDisabled` and `marketplaceDisabled`

- **Where:** installed app, second round.
- **Question:** What do these two policy keys remove?
- **Method:** Installed a policy file with `featureControls.multiagentControls.boostCommandDisabled` and `pluginControls.marketplaceDisabled`, then read the prompt actually sent.
- **Result:** `marketplaceDisabled` removes the `search_marketplace` tool (703 tokens) and the featured-plugins section (1,631 tokens), about 2.3K tokens. `boostCommandDisabled` removes only `/boost`, about 60 tokens. The context breakdown's estimate lagged: it kept showing 2.9K for Subagents while the prompt sent had changed.
- **Decision:** Removed after the test. The policy file is not used because any policy section hides Auto mode (C0).

## Compaction

### CP1: `AGY_CLI_AUTO_COMPACT_OVERRIDE`

- **Where:** CLI, second round.
- **Question:** Does the variable change when the CLI compacts on a model other than Argon?
- **Method:** The same task with the variable at 16,000, 22,000 and 30,000 tokens.
- **Result:** At 22,000 the CLI compacted mid-task once the context passed about 21K: a `CHECKPOINT` step ("# Resuming from a compaction") appeared and the next call fell from 21.1K to 12.7K tokens, with the answer still right. At 30,000 a 26K task did not compact. At 16,000 the run failed at once ("serializing trajectory: maxMessageTokens must be positive, got 0"), so the value must leave room for about 16.4K of output.
- **Decision:** Not recorded. The variable is not set. Listed in [TODO.md](TODO.md), "Decisions to make".

## Rules A/B test

### A/B: thirteen candidate rules

- **Where:** CLI, `tests/ab/run_ab.py`.
- **Question:** Do thirteen extra rules (read code in ranges, unique `edit_file` targets, batch reads, state only what was observed and so on) change how the model works?
- **Method:** 12 headless runs on a fixture repository built by `build_fixture.py`: three tasks (a bug in a 587-line file, an edit whose target line appears twice, the slug fix), two repeats per arm. Arm A had the project rules as they are; arm B added the candidates ([rules.md](../../tests/ab/runs/2026-11-27/rules.md)).
- **Result:** No measurable difference. Both arms finished 6 of 6 with green tests and ran the full suite after the last edit every time. Averages per run, A against B: model steps 5.8 and 6.0, tool calls 8.7 and 8.0, efficiency reminders 0.8 and 1.0, peak context 16.2K and 16.7K tokens, uncached input 19.0K and 16.1K, time 37 s and 40 s. The differences are within run-to-run noise. The baseline already searched before reading and survived the duplicate-target edit without being told. Raw data: [results.json](../../tests/ab/runs/2026-11-27/results.json). In it, `searched_first` means a search anywhere in the run; the script now records whether the first read or command was a search.
- **Decision:** The candidate rules were not installed. Limits: small tasks, a small repository, two repeats, one model. A test on larger, real tasks is on hold ([TODO.md](TODO.md)).

## Driving the app

### D1: a scripted message against one from the interface

- **Where:** app, second round.
- **Question:** Does a conversation started by `tools/agy_drive.py` match one started from the app window?
- **Method:** Sent the same message both ways. The script reuses the config the interface stored in an earlier conversation's first `USER_INPUT` step.
- **Result:** The stored config was identical, the model the same, and input tokens 14,390 against 14,392. The scripted conversation shows in the sidebar. Reusing an old config keeps that launch's tool list, so a fresh one must be captured from the interface after changing flags or policy.
- **Decision:** `tools/agy_drive.py` was used for all later app runs (D2, D3, H1, M1, O1, Q1, C1, K5).

### PA1: the Product API

- **Where:** Installed app, through `tools/lsrpc.py`, 2026-11-27 (third round).
- **Question:** Do the `ConversationService` methods work, and could they replace `StartCascade` and `SendUserCascadeMessage` in `tools/agy_drive.py`?
- **Method:** Called `ListConversations`, `CreateConversation` (with a one-line prompt), `GetConversation`, `UpdateConversation` (title and a tag) and `DeleteConversation`, at the path the built-in `conversations` skill gives (`/product.v1.ConversationService/<Method>`). Created one conversation per model alias and compared with the same message sent through `agy_drive.py`.
- **Result:** All five work. `CreateConversation` returns at once with `runState` running; `GetConversation` shows idle when the turn is done; a deleted conversation then returns 404. The model aliases are `flash_lite` (Gemini 3.5 Flash-Lite, first call 12,000 tokens), `flash` and `pro` (two Gemini 4 Hydrogen tiers, 12,700 tokens each); there is no alias for Neon, which took 12,774 tokens through `agy_drive.py`. A conversation made this way stores no interface config: the server builds it, with 16 tools instead of the interface's 19.
- **Decision:** `agy_drive.py` stays as it is, since the Product API cannot pick the model used in the other runs. The Product API is the way to get a server-built conversation, which run F8 needed, and to list, rename and delete test conversations.
