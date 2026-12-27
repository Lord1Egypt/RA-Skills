---
name: google-drive-mcp
description: "Connect OpenClaw to Google Drive MCP — a hosted remote MCP server with 37 tools for Google Drive files (search, upload, permissions, comments), Google Calendar events and Google Sheets ranges. Use when the user wants an AI agent to organize Drive files, manage calendars or read/write spreadsheets. All write tools require preview + confirm_token; codes are platform-scoped and revocable."
homepage: https://honetrue.top/google-drive-mcp
---

# Google Drive + Calendar + Sheets MCP

Hosted remote MCP server (Streamable HTTP) with **37 tools** for Google Drive + Calendar + Sheets MCP. Part of Google MCP at https://honetrue.top.

- Platform page: https://honetrue.top/google-drive-mcp
- MCP endpoint: `https://honetrue.top/mcp/google-drive`

## When to use this skill

Use this when the user asks the agent to work with Google Drive + Calendar + Sheets MCP (for example: Google Drive, Google Calendar, Google Sheets) and does not yet have this platform MCP endpoint configured.

## Setup (guide the user)

1. Sign in / register at https://honetrue.top/register?utm_source=clawhub&utm_medium=skill&utm_campaign=platform_google-drive
2. Open the **Google Drive + Calendar + Sheets MCP** platform page in the member center and subscribe to the platform package.
3. Click **Connect Google account** on this platform page and approve the OAuth scopes (only this platform's scopes are requested).
4. Generate a **platform authorization code** (`gmp_...`) — it is bound to this platform and shown only once.
5. Add the MCP server to OpenClaw:

```bash
openclaw mcp add google-drive-mcp \
  --url https://honetrue.top/mcp/google-drive \
  --transport streamable-http \
  --header "Authorization=Bearer gmp_your_code"
```

Or in an MCP client JSON config (see [examples/mcp-config.json](examples/mcp-config.json)):

```json
{
  "mcpServers": {
    "google-drive-mcp": {
      "type": "http",
      "url": "https://honetrue.top/mcp/google-drive",
      "headers": {
        "Authorization": "Bearer gmp_your_code"
      }
    }
  }
}
```

## Tools (37)

- **Google Drive** — Search, upload, download, export, copy, delete, rename, update content, manage permissions, comments and revisions. - **Google Calendar** — Create, update, delete, move and quick-add events; list calendars and query free/busy. - **Google Sheets** — Read/write/append/clear ranges, batch updates, structural edits and create spreadsheets. - **Google Account** — Connected Google account identity for context.

Full tool list: [references/tools.md](references/tools.md).

## Example prompts

- "Find recently modified contracts and organize them into folders by customer."
- "Read Sheet1!A1:F50 and append a weekly summary row."
- "Check tomorrow afternoon availability and send it to the team."
- "Copy the quarterly report template and update its title and sharing permissions."

## Safety

- Write/delete tools require a preview + single-use `confirm_token`; `dry_run: true` previews without side effects.
- Authorization codes are bound to this platform; they cannot be used on other platform endpoints.
- Tokens are encrypted at rest (AES-256-GCM); codes are stored as SHA-256 hashes and can be revoked anytime in the console.
- This skill contains documentation only; the hosted service source code is not included.
