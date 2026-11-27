# Developer mode

Antigravity 2.36.0, 2026-11-27. Developer mode lets a local client override the server's on/off feature flags. What each flag does is in [FEATURE_FLAGS.md](FEATURE_FLAGS.md).

## What it is

- The app's server has a developer option. When the server is started with it, a local client may set flag overrides. The server-side flag `enable-developer-mode` would allow the same; it is off for this account.
- Overrides are boolean only. An integer flag such as `tool-output-max-bytes` is rejected.
- `GetMendelFlags` keeps reporting the server's values, not the overridden ones. Check the effect itself, or the server log (`~/Library/Logs/Antigravity/language_server.log`), which has a line "Applying N developer Mendel flag overrides".
- The packaged app has no setting or environment variable that turns it on.

## How it is run here

A private copy of the app in a folder of your choice, made with `cp -cR` from a clean copy. In the copy, `Contents/Resources/bin/language_server` is renamed to `language_server.real`, and a three-line shell wrapper in its place starts it with `--dev_mode`. The installed app in `/Applications` is never modified.

- The copy uses the normal sign-in and data (`~/Library/Application Support/Antigravity`, `~/.gemini/antigravity`) and keeps Auto mode.
- Launch the clean copy once (`open -n`), quit it, then add the wrapper. If the wrapper is added before the first launch, macOS refuses to open the copy ("is damaged and can't be opened").
- The server log's `LS Config` line shows `DevMode:true` when it worked.
- Turn update checks off before launching it (see "Updater"): an update replaces the copy, wrapper included.

## The Developer page and stored toggles

- In developer mode Settings gains a "Developer" page: "Feature Environment Override" (OS, host, user type), voice engine and "Custom Flags" with search, a toggle per flag, "Turn on a flag you don't have" and "Reset N overrides". It lists only flags that are on; add an off flag through the "Turn on a flag you don't have" field.
- The page stores its toggles in `app_storage.json` under `jetski.developer.customFlagOverrides`, a JSON string of flag name to true or false (plus `...customFlagOverrides.migrated: "true"`). It pushes the whole set to the server each time one changes. That replaces overrides set through the API, which the page does not show.
- **Stored toggles apply at launch.** With the key written by hand and Settings never opened, the server applied the overrides about 0.7 s after start. The page then showed "Reset 3 overrides" and the toggles as "forced on".

## Setting overrides through the local API

`SetMendelFlagOverrides` takes a map, `{"overrides": {"<flag>": true}}`; a list of key/value pairs is rejected.

```sh
python3 tools/lsrpc.py SetMendelFlagOverrides '{"overrides": {"enable-native-swarm": false}}'
```

See [LOCAL_API.md](LOCAL_API.md) for how calls are made.

## What the overrides did

Measured on 2026-11-27 in app conversations on Gemini 4 Neon Medium. The detail of each run is in [the experiment log](../experiments/LOG.md).

| Flag | Set to | Effect | Measured |
| --- | --- | --- | --- |
| `enable-native-swarm` | false | Removes the `swarm` tool; nothing else (run F1) | 19 tools, no `swarm`; Tools group 9.1K to 7.4K tokens |
| `enable-work-efficiently-reminder` | false | Stops the "Reminder: work efficiently" system message after single-call steps. The `work_efficiently` system-prompt section stays (run F2) | No reminder in 10 single-call steps; the section is still 330 tokens |
| `enable-marketplace-search-tool` | false | Removes the `search_marketplace` tool and the featured-plugins prompt section; `list_plugin_accounts` stays (run F3) | 703 + 1,631 tokens, about 2.3K saved |
| `enable-context-usage-indicator` | true | Nothing visible (see below) (run F4) | Chat Layout shows only "Conversation width" |
| `enable-skill-search-tool` | true | Nothing visible: no `skill_search` tool (run D2) | Skills group unchanged at 2,068 tokens |
| `disable-tool-hook-notices` | true | Removes the "A pre-tool hook changed the arguments of this tool call before it ran" line from a result that agy-guard's read cap narrowed; the `PreInvocation` notice still arrives (run D3) | Line present with the flag off, gone with it on |
| `enable-prompt-cache-keep-alive` | true | No evidence it helps; no flag-off comparison was run (run F5) | Calls after 6 and 16 idle minutes read 10.7K and 10.8K tokens from cache |
| `enable-generative-hooks` | true | Makes `"type": "prompt"` hooks work; without it every tool call such a hook matches fails (run H1) | About 0.5 s per matching call |
| `enable-browser-subagent-auto-invoke` or `enable-browser-subagent-v2` | false | Drops the browser subagent's entry from the Subagents section; either flag does it, both together save no more (run F7) | 1,437 and 1,443 tokens less per call (from 12,776) |
| `enable-run-workflow-tool` | false | Removes the `run_workflow` tool and its skill entry (run F8) | 535 tokens less per call, in a server-built conversation |
| `enable-teamwork-subagent` | false | Removes one subagent mention (run F8) | 31 tokens less |
| `enable-update-focus-tool`, `enable-update-steps-tool`, `enable-list-plugin-accounts-tool` | false | Removes the three tools; the app loses its live status line and step checklist (run F11) | 1,027 tokens less per call for all three (12,780 to 11,753) |
| `enable-cost-accumulator` | true | Adds a button under each reply that opens a token and cost panel for the turn and the conversation (run F12) | Figures matched the transcript |
| `cascade-use-sed-edit-tool` | true | Nothing: same tool list, edits still go through `edit_file` (run F10) | First call 11,470 against 11,477 tokens |
| `disable-command-assessor` | true | Switches off the per-command safety reviews; measured once and turned back off (run M2) | Off-list commands about 0.4 to 0.6 s faster |
| `enable-programmatic-tools` | true | Adds script tools to `run_workflow`; the model did not use it on a read-heavy task (run F13) | `run_workflow` schema 582 to 627 tokens |

With the first four set as above, a new conversation's first call was 12,776 tokens as the API reports it (18.6K in the server's own estimate).

A flag that changes the tool list does not show in a conversation started by `tools/agy_drive.py` from an older config, because that config names its tools one by one. Start the conversation from the app window after the override, or let the server build it (Product API, [LOCAL_API.md](LOCAL_API.md)).

**The context meter cannot appear in the desktop build.** It needs the flag `enable-context-usage-indicator`, the user setting `contextUsageIndicatorEnabled` (a switch under Settings > Appearance > Chat Layout) and a meter component supplied by the host. The desktop build supplies none, so the setting is not even shown.

## Updater

From the code, not tested live, except where a log line is quoted.

- An update replaces the whole app bundle at the path of the running app. A developer-mode copy loses its wrapper that way.
- Scheduled checks (10 s after launch, then hourly) run only if `autoCheckForUpdates` is true. It lives in `app_storage.json` as a string and defaults to true when absent. Set it to `"false"` to stop them; the main log then shows "Stopping auto update checks". The change takes effect at once.
- `app_storage.json` is shared by the installed app and the copy, so turning the setting off for the copy turns it off for the installed app too.
- The "Check for Updates" menu item still works with the setting off, and an update that is already downloaded installs at the next quit.
