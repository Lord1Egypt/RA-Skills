---
name: gogcli-mcp-searchconsole
description: Use when the user asks about Google Search Console — verified sites, search performance (clicks, impressions, queries), sitemaps, or URL inspection. Requires gogcli (`gog`) installed and authorised for the `searchconsole` service.
---

# gogcli-mcp-searchconsole

Google Search Console MCP server via [gogcli](https://github.com/openclaw/gogcli) — auth + sites, search analytics queries, sitemaps and URL inspection.

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated: `gog auth add your@gmail.com --services searchconsole`
- Node.js 22 or later

## Setup

```json
{
  "mcpServers": {
    "gogcli-searchconsole": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-searchconsole"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Tools (17)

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
| `gog_searchconsole_sites_list` | List the Search Console properties the account can access |
| `gog_searchconsole_sites_get` | Get one Search Console property and your permission level |
| `gog_searchconsole_query` | Query search analytics (clicks, impressions, CTR, position) by dimension |
| `gog_searchconsole_inspect` | Inspect a URL's Google index status under a property |
| `gog_searchconsole_sitemaps_list` | List the sitemaps submitted for a property |
| `gog_searchconsole_sitemaps_get` | Get one submitted sitemap's status, errors and counts |
| `gog_searchconsole_sitemaps_submit` | Submit (or resubmit) a sitemap for a property |
| `gog_searchconsole_sitemaps_delete` | Remove a submitted sitemap from a property |
| `gog_searchconsole_run` | Run any gog searchconsole subcommand (escape hatch) |
