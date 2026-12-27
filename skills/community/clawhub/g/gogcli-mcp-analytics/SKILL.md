---
name: gogcli-mcp-analytics
description: Use when the user asks about Google Analytics (GA4) — which properties they can see, or traffic and engagement reports. Read-only. Requires gogcli (`gog`) installed and authorised for the `analytics` service.
---

# gogcli-mcp-analytics

Google Analytics MCP server via [gogcli](https://github.com/openclaw/gogcli) — auth + read-only GA4 account summaries and reports (Analytics Admin + Data APIs).

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated: `gog auth add your@gmail.com --services analytics`
- Node.js 22 or later

## Setup

```json
{
  "mcpServers": {
    "gogcli-analytics": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-analytics"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Tools (11)

| Tool | Description |
|------|-------------|
| `gog_auth_add` | Authorize a Google account via browser-based OAuth |
| `gog_auth_health` | Live per-account token health: validity, age, and pre-expiry warnings (detects invalid_grant) |
| `gog_auth_add_url` | Begin remote/headless OAuth (step 1): return a sign-in URL to open in any browser |
| `gog_auth_add_complete` | Complete remote/headless OAuth (step 2): exchange the pasted redirect URL and store the token |
| `gog_auth_list` | List all Google accounts stored in gogcli |
| `gog_auth_status` | Show gogcli auth configuration |
| `gog_auth_services` | List Google services and OAuth scopes supported by gogcli |
| `gog_auth_run` | Run any gog auth subcommand (escape hatch) |
| `gog_analytics_run` | Run any gog analytics subcommand not covered by the other tools |
| `gog_analytics_accounts` | List GA4 account summaries and their properties |
| `gog_analytics_report` | Run a GA4 report for a property over a date range (dimensions, metrics, row paging) |
