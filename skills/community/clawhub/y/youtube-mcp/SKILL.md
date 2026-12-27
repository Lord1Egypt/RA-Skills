---
name: youtube-mcp
description: "Connect OpenClaw to YouTube MCP — a hosted remote MCP server with 43 tools for YouTube videos, captions, comments, playlists, search and YouTube Analytics. Use when the user wants an AI agent to upload or manage YouTube videos, moderate comments, organize playlists or analyze channel performance. All write tools require preview + confirm_token; codes are platform-scoped and revocable."
homepage: https://honetrue.top/youtube-mcp
---

# YouTube MCP

Hosted remote MCP server (Streamable HTTP) with **43 tools** for YouTube MCP. Part of Google MCP at https://honetrue.top.

- Platform page: https://honetrue.top/youtube-mcp
- MCP endpoint: `https://honetrue.top/mcp/youtube`

## When to use this skill

Use this when the user asks the agent to work with YouTube MCP (for example: Video management, Captions and comments, Playlists and channel, YouTube Analytics) and does not yet have this platform MCP endpoint configured.

## Setup (guide the user)

1. Sign in / register at https://honetrue.top/register?utm_source=clawhub&utm_medium=skill&utm_campaign=platform_youtube
2. Open the **YouTube MCP** platform page in the member center and subscribe to the platform package.
3. Click **Connect Google account** on this platform page and approve the OAuth scopes (only this platform's scopes are requested).
4. Generate a **platform authorization code** (`gmp_...`) — it is bound to this platform and shown only once.
5. Add the MCP server to OpenClaw:

```bash
openclaw mcp add youtube-mcp \
  --url https://honetrue.top/mcp/youtube \
  --transport streamable-http \
  --header "Authorization=Bearer gmp_your_code"
```

Or in an MCP client JSON config (see [examples/mcp-config.json](examples/mcp-config.json)):

```json
{
  "mcpServers": {
    "youtube-mcp": {
      "type": "http",
      "url": "https://honetrue.top/mcp/youtube",
      "headers": {
        "Authorization": "Bearer gmp_your_code"
      }
    }
  }
}
```

## Tools (43)

- **Video management** — Upload videos, update title/description/tags, set thumbnails, delete videos, rate and list categories. - **Captions and comments** — Upload, update and delete captions; list comments, reply, moderate and mark spam. - **Playlists and channel** — Create and manage playlists, playlist items, subscriptions, channel info and search. - **YouTube Analytics** — Channel analytics reports and group management. - **Google Account** — Connected Google account identity for context.

Full tool list: [references/tools.md](references/tools.md).

## Example prompts

- "Upload product-demo.mp4 to my YouTube channel and set title, description and tags."
- "Reply to unanswered comments from the last 7 days."
- "Show watch time and the top 10 videos for the last 28 days."
- "Add the new product video to the "Product demos" playlist and set its thumbnail."

## Safety

- Write/delete tools require a preview + single-use `confirm_token`; `dry_run: true` previews without side effects.
- Authorization codes are bound to this platform; they cannot be used on other platform endpoints.
- Tokens are encrypted at rest (AES-256-GCM); codes are stored as SHA-256 hashes and can be revoked anytime in the console.
- This skill contains documentation only; the hosted service source code is not included.
