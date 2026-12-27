# Setup, missing tools and errors

<!-- Generated. Do not edit by hand. -->

## Connect an AI app

Server: `https://mcp.otobiz.ai`. Sign in with Otobiz when the app asks and pick the brand. Where nobody can open a browser (a server, CI), the device sign-in: a link and a code an owner or admin approves on any device (https://otobiz.ai/agents.md, No browser). Never put a credential in a URL, a chat or a committed file.

| App | How |
|---|---|
| Claude Code | Run in your terminal: `claude mcp add --transport http otobiz https://mcp.otobiz.ai/all`. Then run /mcp in Claude Code, choose otobiz and Authenticate. |
| Codex | Run in your terminal: `codex mcp add otobiz --url https://mcp.otobiz.ai`, then `codex mcp login otobiz`. Sign in to Otobiz in the browser that opens. |
| Cursor | Add to ~/.cursor/mcp.json: `{ "mcpServers": { "otobiz": { "url": "https://mcp.otobiz.ai/all" } } }`. Cursor opens the Otobiz sign-in when it connects. |
| Visual Studio Code | Add to .vscode/mcp.json: `{ "servers": { "otobiz": { "type": "http", "url": "https://mcp.otobiz.ai" } } }`. A browser opens for the Otobiz sign-in on first connect. |
| Antigravity | Add to ~/.gemini/config/mcp_config.json: `{ "mcpServers": { "otobiz": { "serverUrl": "https://mcp.otobiz.ai/all" } } }`. Then choose Authenticate next to otobiz and sign in. |
| Devin Desktop | Run in your terminal: `devin mcp add -s user otobiz https://mcp.otobiz.ai`, then `devin mcp login otobiz`. Sign in to Otobiz in the browser that opens. |
| Cline | Add to cline_mcp_settings.json: `{ "mcpServers": { "otobiz": { "type": "streamableHttp", "url": "https://mcp.otobiz.ai" } } }`. Sign in to Otobiz in the browser when Cline asks. |
| Gemini CLI | Run in your terminal: `gemini mcp add --transport http otobiz https://mcp.otobiz.ai`. The Otobiz sign-in opens in your browser when it connects. |
| Zed | Add to settings.json: `{ "context_servers": { "otobiz": { "url": "https://mcp.otobiz.ai" } } }`. Zed prompts you to sign in to Otobiz when it connects. |
| OpenCode | Run in your terminal: `opencode mcp add otobiz --url https://mcp.otobiz.ai`, then `opencode mcp auth otobiz`. Sign in to Otobiz in the browser that opens. |
| Amp | Run in your terminal: `amp mcp add otobiz https://mcp.otobiz.ai`. Start Amp and sign in to Otobiz in the browser that opens. |
| Claude | Remote MCP server URL: `https://mcp.otobiz.ai/d/claude`. In Customize, then Connectors, choose Add custom connector, paste it and sign in. |
| ChatGPT | Server URL: `https://mcp.otobiz.ai/d/chatgpt`. In ChatGPT on the web, open Plugins, +, Add custom MCP server. Choose OAuth. |
| Grok | Grok: Connectors > New Connector > Custom: `https://mcp.otobiz.ai`. Sign in to Otobiz when Grok asks. |
| Perplexity | MCP server URL: `https://mcp.otobiz.ai`. In Perplexity, open Plugins, Add custom, Add MCP connector, Remote. Set Authentication to OAuth. |
| Notion | Server URL: `https://mcp.otobiz.ai`. In Notion, open Settings, Connections, Discover, Add Custom MCP. |
| Mistral Vibe | Server URL: `https://mcp.otobiz.ai`. In Mistral, open Connectors, + Add Connector, Custom MCP Connector. |
| Other | Any app that connects to a remote MCP server: `URL https://mcp.otobiz.ai`, then `Auth Otobiz sign-in`. The app opens the Otobiz sign-in when it connects. |

Every other app's steps: https://otobiz.ai/agents.md. Connect one Otobiz server per app, never two.

An app that cannot add an MCP server cannot reach Otobiz yet. Say so, and name the apps above that can; never invent a command.

## Check it works

Call `get_current_brand`. A brand name back: connected. 401: not signed in yet, or the sign-in was disconnected. No Otobiz tools at all: the app did not load the server; restart it.

List accounts with `list_connections`. Check the channel, handle and status. If the account publishes posts, use `list_posts` to check its recent posts.

## A tool is missing

1. Search the tools with the person's words (`search_tools`), then read the hit's arguments with `get_tool_schema`.
2. Still none: the sign-in's role or the scopes it was allowed may not allow it. `get_current_brand` shows `role` and `enabledScopes`; name what is missing, never work around it.
3. If the person asks to report a missing tool, use `create_feedback` with `category: "missing_tool"`.

## A call failed

| Answer | Do |
|---|---|
| 402 with `fundingUrl` | Give the person the link and say what it pays for, with its price from `get_billing_prices`. |
| `forbidden`, `insufficient_scope` | The role or the sign-in's scopes cannot do it. Say which; the brand's owner can change the role, or sign in again allowing more. |
| A consent, opt-out or suppression refusal | Final for that contact. Say why, once. |
| 429 or 503 with `Retry-After` (a tool's error: `details.retryAfterSeconds`) | Wait that long, then retry with the same `idempotencyKey`. |
| `202` with `status: queued` (a comment reply) | Accepted: it goes in order at the account's pace. Read `get_inbox_comment` (`replyStatus` queued); never send it again. |
| `person_required` | Only a person signed in to Otobiz does it (ending a platform's posting pause early, billing). Tell the person; never work around it. |
| A post copy's `error.code` | Its kind on the developers' Posting page says what to do: tried again by itself, held, wait, edit, a person, or final. |
| `reconnect_required` | A channel's sign-in was refused or expired. Tell the person to reconnect that account in Otobiz; follow the answer's `nextStep`. Send nothing through another account. |
| `creation_status_unknown`, a timeout, no answer | The result is unknown. Read before retrying; it may have been made. |
| Anything else with a `Fix:` line | Do what it says, or tell the person. Offer to report an unresolved error. Only call `create_feedback` with `category: "confusing_error"` if the person agrees. |
