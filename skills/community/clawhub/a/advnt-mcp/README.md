# Advnt Farm MCP Server

Official Model Context Protocol (MCP) server configuration, agent plugins, and `SKILL.md` for **[Advnt Farm](https://advnt.co)**.

Advnt Farm runs TikTok, Instagram, X, and YouTube accounts on real physical iPhone SE 3 and iPhone 12 racks in US and EU locations on stock iOS with dedicated residential or mobile IPs (no emulators, jailbreaks, or on-device automation apps).

- **Remote MCP Endpoint (Streamable HTTP):** `https://advnt.co/api/mcp`
- **MCP Documentation:** https://advnt.co/docs/mcp
- **REST API Reference:** https://advnt.co/docs/api (`https://advnt.co/api/v1`)
- **n8n Integration Guide:** https://advnt.co/docs/n8n
- **Website:** https://advnt.co

## Authentication

Create an organization API key in your Advnt Farm dashboard (`Organization Settings -> API`) and pass it as a Bearer token:

```http
Authorization: Bearer advnt_YOUR_API_KEY
```

Treat the API key as a publishing credential: write tools act immediately on your organization's physical iPhones without an in-app approval card. Keep per-tool confirmation prompts enabled in your MCP client.

## Quick Setup

### Claude Code

```bash
claude mcp add --transport http advnt https://advnt.co/api/mcp \
  --header "Authorization: Bearer advnt_YOUR_API_KEY"
```

### Cursor

Add to `~/.cursor/mcp.json` or `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "advnt": {
      "url": "https://advnt.co/api/mcp",
      "headers": {
        "Authorization": "Bearer advnt_YOUR_API_KEY"
      }
    }
  }
}
```

### Claude Desktop (and stdio-only clients via `mcp-remote`)

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "advnt": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "https://advnt.co/api/mcp",
        "--header",
        "Authorization:${ADVNT_AUTH}"
      ],
      "env": {
        "ADVNT_AUTH": "Bearer advnt_YOUR_API_KEY"
      }
    }
  }
}
```

### Gemini CLI

Install this repository as a Gemini CLI extension (reads `gemini-extension.json`), with `ADVNT_API_KEY` set in your environment:

```bash
gemini extensions install https://github.com/arthuryeti/advnt-mcp
```

## Available Tools

### Read tools

| Tool | Description |
| --- | --- |
| `list_accounts` | Managed accounts with synced/generated post counts and aggregate performance. |
| `get_account_strategy_context` | Audience, product profile, CTA, language, creator voice, and synced-data readiness. |
| `extract_product_profile` | Drafts a product profile from a public URL or description without saving. |
| `analyze_performance` | Combines phone-read analytics (completion rate, watch time, drop-off slide, search queries, comment words) with synced cohorts. |
| `get_publishing_queue` | Approved posts in queue order, phone readiness and blockers, active jobs, and recent publishes. |
| `list_flows` | Supported phone flows, parameters, 30-day run history, and phone readiness. |
| `get_phone_task_status` | Status, timing, and error details of a background phone job by ID. |

### Write tools

| Tool | Description |
| --- | --- |
| `save_product_profile` | Replaces the account's product profile immediately. |
| `run_flow` | Runs a phone flow (`warmup`, `publish_post`, `open_profile`, `comment_latest`, `engage_post`, `engage_user`, `quote_post`, `custom`, `scout_feed`, or `collect_post_metrics`). |
| `cancel_phone_task` | Cancels an active phone task and open command batch immediately. |

## License

MIT
