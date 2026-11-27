# `admin_settings.json` reference

Antigravity reads a machine-wide policy file meant for company IT. Google does not document its format. This is the full key list and what each key does, taken from the code of app 2.36.0 on 2026-11-27, not tested live unless marked. Three keys have been tested live: `teamworkPreviewCommandDisabled`, `marketplaceDisabled` and `boostCommandDisabled`.

**Not used on this Mac, and out of scope for further work here:** any policy section hides Auto mode (see "Side effects of having any policy section"). This reference is kept for anyone who can live without Auto.

## Where the file lives

| OS | Path |
| --- | --- |
| macOS | `/Library/Application Support/Antigravity/admin_settings.json` |
| Linux | `/etc/antigravity/admin_settings.json` |
| Windows | `%ProgramData%\Antigravity\admin_settings.json` (falls back to `C:\ProgramData`) |

The file is parsed as JSON with comments allowed. No version field is needed.

## What is worth using here

Each key's full effect, validation, default, evidence and a usefulness rating for this setup (a personal account on one Mac) are in [data/settings/admin-settings.json](../data/settings/admin-settings.json). In short:

- **`featureControls.multiagentControls.teamworkPreviewCommandDisabled: true`** removes the `swarm` tool, `/swarm`, `/teamwork` and the teamwork subagent. It forces `enable-teamwork-subagent`, `enable-native-swarm`, `enable-swarm-narrator` and `enable-swarm-overview` off. Confirmed live.
- **`pluginControls.marketplaceDisabled: true`** removes the `search_marketplace` tool (703 tokens) and the featured-plugins prompt section (1,631 tokens) and blocks marketplace installs and upgrades **(live)**. Installed plugins keep working **(code; none installed here to check)**.
- **`multiagentControls.boostCommandDisabled: true`** removes `/boost`, about 60 tokens **(live)**. The code also deletes the DeepCoder and DeepInvestigator subagents, but they were not in the prompt sent even without the key, so it saves nothing more. Not worth a policy file.
- **`proxy.address`** sets one proxy for the server's outgoing HTTP. It works from `config.json` too, with no policy section, which gives the desktop app a proxy it cannot get from shell variables **(code)**.

The policy-section keys cost Auto mode (see "Side effects"). Everything else is enterprise-only, can lock a personal account out, duplicates a normal setting or matters only with the gateway.

## How it is loaded

1. The server merges three sources, lowest first: `~/.gemini/config/config.json` (run through the same parser), the `AGY_LLM_GATEWAY_*` environment variables, then this file.
2. `caCertPath`, `proxy`, `gateway` and `models` merge from all three, so they work from `config.json` alone **(code)**. The six `...Controls` sections are copied **only from this file**; putting them in `config.json` does nothing (tested with `featureControls`).
3. With no enterprise service attached, local controls apply only when the file contains at least one policy section. An empty section object (or an empty `multiagentControls`) does not count **(code)**. `caCertPath`, `proxy`, `gateway` and `models` are not policy sections.
4. An invalid file blocks sign-in ("your administrator's policy file (admin_settings.json) is invalid") until it is fixed or deleted.
5. If the admin controls fail to load, plugins, the marketplace and the multi-agent features count as disabled **(code)**.

## Keys

All keys are optional. Names, types and nesting are exact. Effects marked **(code)** were read from the 2.36.0 code; the rest are inferred from the key name.

### Top level

| Key | Type | Effect |
| --- | --- | --- |
| `caCertPath` | string | Extra CA certificate for outbound TLS. Never validated: a read error is only logged **(code)** |
| `proxy` | object | One proxy for the server's default HTTP transport **(code)** |
| `gateway` | object | Use your own model endpoint instead of Google's. Replaces Google sign-in and the Google model backend **(code)** |
| `models` | object | The model list offered in gateway mode; ignored otherwise **(code)** |
| `agentControls` | object | Policy: agent permissions |
| `browserControls` | object | Policy: built-in browser |
| `mcpControls` | object | Policy: MCP servers |
| `featureControls` | object | Policy: remote control and multi-agent features |
| `pluginControls` | object | Policy: plugins and marketplace |
| `authControls` | object | Sign-in and licence requirements |

### `proxy`

| Key | Type | Effect |
| --- | --- | --- |
| `address` | string | Proxy URL for the server's default HTTP transport. Scheme must be `http`, `https` or `socks5`, and it needs a hostname; a bad value invalidates the whole file **(code)** |

### `gateway`

| Key | Type | Effect |
| --- | --- | --- |
| `enabled` | bool | Turns gateway mode on: the server uses the gateway's credentials instead of Google sign-in, and the headless CLI skips Google sign-in **(code)** |
| `url` | string | Gateway base URL. Must be `http` or `https` with a hostname; plain `http` is allowed only for localhost, `127.0.0.0/8` or `::1`. Required and checked only when `enabled` is true **(code)** |
| `wireProtocol` | string | `"genai"` (e.g. `/v1beta/models/<model>:generateContent`) or `"openai"`. Checked even when the gateway is off **(code)** |
| `apiKey` | string | Sent as `Authorization: Bearer <key>`, only to the gateway's host and port **(code)** |
| `customHeaders` | map of string to string | Extra request headers. `Connection`, `Content-Length`, `Content-Type`, `Host`, `Transfer-Encoding` and `User-Agent` are dropped. If both `apiKey` and an `Authorization` header are set, the header wins **(code)** |
| `routeWebFetch` | bool | With `enabled` true and no `proxy.address`, **removes the `read_url_content` tool**. No code routes web fetches through the gateway **(code)** |
| `clientCertPath` | string | Client certificate for the gateway host; must be set together with `clientKeyPath`. The files are loaded when `enabled` is true, and a bad path blocks sign-in **(code)** |
| `clientKeyPath` | string | Client key |

Environment equivalents: `AGY_LLM_GATEWAY_URL` (also sets `enabled` to true), `_API_KEY`, `_HEADERS` (comma-separated `Name:Value` pairs), `_WIRE_PROTOCOL`, `_CLIENT_CERT`, `_CLIENT_KEY`, `_MODELS`, `_TIER_FLASH_LITE`, `_TIER_FLASH` and `_TIER_PRO`. Two set top-level keys instead: `_CA_CERT` sets `caCertPath` and falls back to `SSL_CERT_FILE`, so a shell that exports `SSL_CERT_FILE` changes the server's trust store; `_PROXY_URL` sets `proxy.address` **(code)**.

### `models`

Read only in gateway mode. The model catalog comes from the first of: the inline `list`, the remote `listSource`, the gateway's `/models` endpoint, a built-in catalog defaulting to `gemini-3.1-pro-preview`; `tiers` are applied after each **(code)**.

| Key | Type | Effect |
| --- | --- | --- |
| `list` | list of objects | Model definitions (below) |
| `listSource` | string | Remote catalog to load the list from |
| `defaultModelId` | string | Default model. Not validated against the list: an unknown id falls back to the first entry **(code)** |
| `tiers` | object | `flashLite`, `flash`, `pro`: each a list of model ids. Tier ids are also added to `list` **(code)** |

Each entry in `list` (unset fields come from family defaults for ids starting with `gemini`, `claude`, `gpt`, `o1`, `o3` or `o4`; other ids get a warning that output is capped):

| Key | Type |
| --- | --- |
| `modelId` | string, must not be empty ("models.list[%d] has an empty modelId") |
| `displayName`, `description`, `provider` | string |
| `maxTokens`, `maxOutputTokens`, `thinkingBudget` | integer |
| `supportsThinking`, `supportsThoughtCirculation`, `supportsImages`, `supportsVideo`, `supportsPdf` | bool |
| `supportedMimeTypes` | map of string to bool |

### `agentControls`

| Key | Type | Effect |
| --- | --- | --- |
| `permissionPreset` | string | `"request_review"`, `"default"` or `"turbo"`. Under Permissions V2 it is a ceiling on the preset (ranked request_review, default, auto, turbo); omitted means `turbo`, i.e. no cap **(code, live log)**. On the legacy path it also becomes agent controls: `default` requires the terminal sandbox and always asks before files outside the workspace; `request_review` always asks for files and reviews terminal commands; `turbo` enforces nothing **(code)**. There is no `auto` value |

### `browserControls`

| Key | Type | Effect |
| --- | --- | --- |
| `browserEnabled` | bool | `false` denies `execute_url(*)`, `download_url(*)` and `mcp(chrome-devtools/*)` and drops the browser from the agent config **(code)** |
| `javascriptExecutionPolicy` | string | `"disabled"`, `"request_review"` or `"not_enforced"` **(code)** |
| `actuationAllowedUrls` | list of string | Sites the browser agent may act on |

### `mcpControls`

| Key | Type | Effect |
| --- | --- | --- |
| `mcpEnabled` | bool | Allow MCP servers at all |
| `mcpAllowlist` | object | Same shape as `mcp_config.json`: `{"mcpServers": {"<name>": {...}}}`. Each entry may carry `id`, `server_id` or `name`. A user's server is kept only if it matches an entry ("Server %s disabled by admin, skipping append"), and the admin's entry then replaces the user's definition (inferred). `chrome-devtools` is always allowed **(code)** |

### `featureControls`

| Key | Type | Effect |
| --- | --- | --- |
| `remoteControlEnabled` | bool | `false` keeps Remote Control disconnected ("disabled by admin controls"); the app's own switch is already off by default **(code)** |
| `multiagentControls.boostCommandDisabled` | bool | Forces `enable-owl-slash-command` off and removes `/boost` **(live)**; also deletes DeepCoder and DeepInvestigator from the agent config, which were not in the prompt anyway **(code, live)** |
| `multiagentControls.teamworkPreviewCommandDisabled` | bool | Forces four flags off and switches the built-in swarm off: no `/teamwork`, teamwork subagent, `swarm` tool or swarm prompt section **(code, and confirmed live)** |

### `pluginControls`

| Key | Type | Effect |
| --- | --- | --- |
| `pluginsDisabled` | bool | Disables all plugins ("Plugins are disabled by your organization."), implies `marketplaceDisabled` and removes the `search_marketplace` and `list_plugin_accounts` tools and the featured-plugins section **(code)** |
| `marketplaceDisabled` | bool | Removes the `search_marketplace` tool and the featured-plugins section, about 2.3K tokens **(live)**, and blocks marketplace installs and upgrades; installed plugins keep working **(code)** |

### `authControls`

| Key | Type | Effect |
| --- | --- | --- |
| `disableConsumerLogin` | bool | Blocks sign-in with a personal Google account |
| `licenseType` | string | `"enterprise"` or `"paygo"` **(code)**. `"enterprise"` makes an enterprise licence mandatory |
| `gcpProjectId` | string | Required Google Cloud project. `gcpProjectId`, `gcpLocation` and `licenseType` must be set together **(code)** |
| `gcpLocation` | string | `"global"`, `"us"` or `"eu"` **(code)** |
| `wifProvider` | string | Workforce provider resource name, like `locations/global/workforcePools/<pool>/providers/<provider>`. Valid on its own **(code)** |

Any non-blank `wifProvider`, `gcpProjectId`, `gcpLocation` or `licenseType` also blocks personal sign-in, the same as `disableConsumerLogin: true` **(code)**.

## Keys that can lock you out

- `authControls.disableConsumerLogin: true`, or any non-blank `wifProvider`, `gcpProjectId`, `gcpLocation` or `licenseType`, on a personal account.
- `gateway.enabled: true` replaces Google sign-in with the gateway.
- A bad `gateway.clientCertPath` or `clientKeyPath`, or a bad `proxy.address`.
- `mcpControls.mcpEnabled: false` and `pluginControls.pluginsDisabled: true` switch off things this setup relies on.
- Any syntax or validation error in the file.

To recover from any of them, delete the file.

## Defaults when a key is omitted

An omitted key leaves that setting unrestricted. Read live from the running app (`FetchAdminControls` on the local API) with a file that sets only `featureControls.multiagentControls.teamworkPreviewCommandDisabled`:

| Setting | Effective value |
| --- | --- |
| `agentControls` outside-workspace file policy | not enforced |
| `agentControls` terminal auto-execution policy | not enforced |
| Permission preset ceiling | `turbo` (no cap) |
| `browserControls.browserEnabled` | true |
| `browserControls.javascriptExecutionPolicy` | not enforced |
| `mcpControls.mcpEnabled` | true |
| `mcpControls.mcpAllowlist` | absent; all configured servers kept working |
| `featureControls.remoteControlEnabled` | true |
| `multiagentControls.boostCommandDisabled` | false |
| `pluginControls` | absent; plugins and marketplace unchanged |

## Side effects of having any policy section

- **Auto mode is switched off, by the interface.** After the file was installed, the app's permission preset changed from Auto to Default and command auto-execution from Auto to Proceed in Sandbox, and both were written to `~/.gemini/config/config.json`. The server keeps Auto with a `turbo` ceiling under Permissions V2 (log: "under Permissions V2, preset ceiling: AGENT_PERMISSION_PRESET_TURBO"); it is the interface that drops it. The interface offers Auto only when no admin controls apply or the preset is locked, so with any policy section and an unlocked preset the mode picker shows only Request Review, Default and Turbo (checked live on 2026-11-27). Turbo stays selectable. The docs say Auto is not available on managed accounts.
- **Removing the file does not restore Auto.** After removal and a restart, Auto was offered again but the preset stayed Default, and picking Auto in the composer did not rewrite `config.json`. Set `userSettings.permissionPreset` back to `AGENT_PERMISSION_PRESET_AUTO` and `autoExecutionPolicy` to `CASCADE_COMMANDS_AUTO_EXECUTION_AUTO` with the app quit, or check the CLI, which reads that file.
- The server reports `adminControlsApplicable: true`, and the app treats the machine as managed.
- A flag named `enforce-default-permission-preset` can lock the preset; it is off. The file itself cannot lock it.

## Tests and open items

Three keys have been installed and tested: `teamworkPreviewCommandDisabled` (run C0), `marketplaceDisabled` and `boostCommandDisabled` (run C1); see [the experiment log](../../experiments/LOG.md). The other effects come from the code. Untested items, such as whether the gateway works in the app, are in [TODO.md](../../experiments/TODO.md).

## Other people's findings

`brookswood/antigravity-enterprise-deploy` is a third-party deployment kit for RPM-based Linux with a real example `admin_settings.json`. It independently gives the same `permissionPreset` and `javascriptExecutionPolicy` values, says the policy blocks are exclusive to the admin file, and says top-level keys reject unknown properties. It advises leaving `gateway` out unless you run a custom enterprise gateway.
