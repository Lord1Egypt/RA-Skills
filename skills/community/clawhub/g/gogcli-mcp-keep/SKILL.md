---
name: gogcli-mcp-keep
description: Use when the user asks to list, search, read, create or delete Google Keep notes on a Google Workspace account. Keep works only through a Workspace service account with domain-wide delegation, configured out of band with `gog auth keep`. Requires gogcli (`gog`) installed and authorised for the `people` service (Keep itself: `gog auth keep --key <sa.json> <email>`).
---

# gogcli-mcp-keep

Google Keep MCP server via [gogcli](https://github.com/openclaw/gogcli) — auth + notes and attachments (Workspace only, via a service account with domain-wide delegation).

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated: `gog auth keep --key /path/to/service-account.json you@yourdomain.com`
- Node.js 22 or later

Keep is **Google Workspace only**. Consumer (`@gmail.com`) accounts cannot use it: the Keep API accepts no consumer OAuth and works only through a service account with domain-wide delegation, which a Workspace admin configures once, outside this server:

1. Create a service account in a Google Cloud project with the Keep API enabled, and download its JSON key.
2. In the Workspace Admin console, grant it domain-wide delegation for the `https://www.googleapis.com/auth/keep` scope.
3. Store it in gog for the user it acts as:

```bash
gog auth keep --key /path/to/service-account.json you@yourdomain.com
```

gog then looks the key up by `--account` (each tool's `account` param, or `GOG_ACCOUNT`) and acts as that user. To act as another user in the domain, store the same key for their email too (`gog auth keep --key … them@yourdomain.com`) and pass `account`.

This server never takes a key path: gog's `--service-account` flag is deliberately not exposed (and so neither is `--impersonate`, which gog reads only alongside it). The re-auth tools default to the `people` service (gog cannot request a `keep` scope through `gog auth add`, and an empty service list would request every scope).

## Setup

```json
{
  "mcpServers": {
    "gogcli-keep": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-keep"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Tools (15)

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
| `gog_keep_list` | List notes (100 per page by default; `filter` takes a Keep API filter such as `trashed = true`) |
| `gog_keep_get` | Get one note: title, body or checklist items, timestamps and attachment names |
| `gog_keep_search` | Find notes whose title or body contains a text (case-insensitive, matched client-side over every note) |
| `gog_keep_create` | Create a text note (`text`) or a checklist (`items`), not both |
| `gog_keep_delete` | Permanently delete a note (no trash); shows the user its title and the first 200 characters and asks first |
| `gog_keep_attachment` | Download an attachment (`notes/<id>/attachments/<id>`) to a file inside the allowed file roots; overwrites an existing file |
| `gog_keep_run` | Run any gog keep subcommand not covered by the other tools (refuses `delete`; use `gog_keep_delete`) |
