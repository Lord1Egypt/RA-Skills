---
name: linedesk
description: Work with your Linedesk AI phone assistant - read calls and summaries, find callers and contacts, see and change bookings, and change the assistant's settings - through the Linedesk MCP server (OAuth sign-in, no API key).
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - openclaw
    emoji: "📞"
    homepage: https://linedesk.ai
---

# Linedesk

[Linedesk](https://linedesk.ai) is the open-source AI phone assistant for businesses: it answers calls, summarizes
them, books appointments and hands calls over to a person. This skill connects OpenClaw to your Linedesk workspace
through the Linedesk MCP server.

## Set up (once)

Add the remote MCP server and sign in with your Linedesk account:

```bash
openclaw mcp add linedesk --url https://app.linedesk.ai/mcp --transport streamable-http
```

Then set `auth: "oauth"` for the server in your OpenClaw config:

```json5
{
  mcp: {
    servers: {
      linedesk: {
        url: "https://app.linedesk.ai/mcp",
        transport: "streamable-http",
        enabled: true,
        auth: "oauth",
      },
    },
  },
}
```

```bash
openclaw mcp login linedesk
openclaw mcp doctor linedesk --probe
```

The sign-in opens Linedesk in the browser; pick the workspace to connect. The server supports OAuth 2.1 with PKCE
and dynamic client registration, so there is no client ID or key to copy. Every tool acts with your role in that
workspace.

## When to use

- "Summarize the calls my assistant took today and list who needs a call back."
- "Find the last call from this number and show the booking it made."
- "Move tomorrow's 10:00 appointment to Friday at 14:00."
- "Change my assistant's greeting to mention our holiday hours."

## Notes

- Read tools (calls, summaries, contacts, bookings) are safe to call freely. Tools that change bookings or the
  assistant's settings change live data: confirm with the user before you call them.
- Limit: 300 requests per minute per user (HTTP 429 with `Retry-After`).
- Source and docs: https://github.com/linedesk/linedesk#connect-your-ai-tool-mcp
- Support: support@linedesk.ai · Privacy: https://linedesk.ai/privacy · Terms: https://linedesk.ai/terms
