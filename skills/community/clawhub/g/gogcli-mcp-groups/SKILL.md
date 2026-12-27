---
name: gogcli-mcp-groups
description: Use when the user asks which Google Groups exist in their Workspace organization or who belongs to a group. Requires a Google Workspace account. Requires gogcli (`gog`) installed and authorised for the `people` service (Groups itself: `gog auth service-account set <email> --key <sa.json>`).
---

# gogcli-mcp-groups

Google Groups MCP server via [gogcli](https://github.com/openclaw/gogcli) — auth + Google Groups and their members via the Cloud Identity API (Workspace only).

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated: `gog auth service-account set you@yourdomain.com --key /path/to/service-account.json`
- Node.js 22 or later

Groups is **Google Workspace only** (Cloud Identity API). gog refuses `groups` in `gog auth add --services`: it works only through a service account with domain-wide delegation, configured once outside this server:

```bash
gog auth service-account set you@yourdomain.com --key /path/to/service-account.json
```

This server never takes a key path. The re-auth tools default to the `people` service (gog cannot request a `groups` scope through `gog auth add`, and an empty service list would request every scope).

## Setup

```json
{
  "mcpServers": {
    "gogcli-groups": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-groups"],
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
| `gog_groups_run` | Run any gog groups subcommand not covered by the other tools |
| `gog_groups_list` | List the Google Groups you belong to (Workspace only) |
| `gog_groups_members` | List the members of a Google Group (Workspace only) |
