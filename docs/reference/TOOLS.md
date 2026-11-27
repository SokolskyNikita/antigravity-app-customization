# Model-callable tools (Antigravity 2.36.0)

## Tools

The 21 tools the desktop app declares to the model on this account (Gemini 4 Neon Medium, 2026-11-27). `swarm` and `search_marketplace` disappear when `enable-native-swarm` or `enable-marketplace-search-tool` is off (see [DEVELOPER_MODE.md](DEVELOPER_MODE.md)); the other 19 matched a 2.36.0 conversation's tool list exactly. The `agy` CLI 1.5.18 declares the same tools except `update_focus`, `search_marketplace` and `list_plugin_accounts`, with the same parameters.

"Desktop calls" counts calls found in this Mac's desktop transcripts on 2026-11-27; 0 means never seen. "What it does" is the declaration's own wording, and parameters are the keys it lists. MCP tools are reached through `call_mcp_tool`, not declared one by one.

| Tool | What it does | Parameters | Desktop calls | In CLI |
| --- | --- | --- | --- | --- |
| `ask_question` | Ask the user one or more multiple-choice questions and wait for answers. | `questions` | 0 | yes |
| `call_mcp_tool` | Call a lazy-loaded MCP tool on a specified MCP server. | `Arguments`, `ServerName`, `ToolName` | 16 | yes |
| `define_subagent` | Define a new reusable subagent type for this conversation. | `Description`, `EnableMCPTools`, `EnableSubagentTools`, `EnableWriteTools`, `Name`, `SystemPrompt` | 0 | yes |
| `edit_file` | Replace an exact contiguous text block in an existing file. | `ArtifactMetadata`, `Path`, `Replacement`, `Target` | 3 | yes |
| `invoke_subagent` | Launch a background subagent of a specified type with a prompt and role. | `Model`, `Prompt`, `Role`, `TypeName`, `Workspace` | 1 | yes |
| `list_plugin_accounts` | List connected user accounts, sign-in status, and powered CLIs for installed plugins. | none | 1 | no |
| `list_resources` | List available resources from an MCP server. | `ServerName` | 0 | yes |
| `manage_subagents` | List or kill active direct subagents of this conversation. | `Action`, `ConversationIds` | 0 | yes |
| `manage_task` | List, check status of, send input to, or kill background tasks in this conversation. | `Action`, `Input`, `TaskId` | 0 | yes |
| `read_file` | Read the contents of a text, image, pdf, video, or audio file (up to 800 lines or 46080 bytes per read). | `ByteOffset`, `EndLine`, `Path`, `StartLine` | 84 | yes |
| `read_resource` | Retrieve the contents of a specified resource from an MCP server. | `ServerName`, `Uri` | 0 | yes |
| `run_command` | Execute a shell command in the workspace synchronously, in the background, or as a daemon. | `BypassSandbox`, `CommandLine`, `IsDaemon`, `NotificationTimeoutSeconds`, `WaitMsBeforeAsync`, `toolSummary` | 47 | yes |
| `run_workflow` | Run a Python workflow script that orchestrates multiple agents and tool calls. | `Args`, `Cwd`, `Description`, `Script`, `ScriptPath`, `WaitMsBeforeAsync` | 0 | yes |
| `schedule` | Schedule a one-shot timer or recurring cron job that notifies via a prompt. | `CronExpression`, `DurationSeconds`, `ExactTiming`, `IsDaemon`, `MaxIterations`, `Prompt`, `TimerCondition` | 0 | yes |
| `search_marketplace` | Search the Agent Marketplace catalog for plugins and skills by keyword. | `kind`, `limit`, `queries` | 0 | no |
| `search_web` | Perform a web search and return a summary with URL citations. | `domain`, `query` | 10 | yes |
| `send_message` | Send a message to another agent (subagent or peer) by conversation ID. | `Message`, `Recipient` | 1 | yes |
| `swarm` | Manage an active swarm of agents on the shared message board. | `action`, `all`, `brief`, `fork`, `model`, `n`, `name`, `tasks`, `title`, `workspace` | 0 | yes |
| `update_focus` | Update the live status summary shown to the user while tool calls are collapsed. | `focus` | 9 | no |
| `update_steps` | Display and update a live checklist of steps being carried out for the current request. | `steps` | 0 | yes |
| `write_file` | Create a new file, overwrite an existing file, or append content to a file. | `Append`, `ArtifactMetadata`, `Content`, `Overwrite`, `Path` | 3 | yes |
