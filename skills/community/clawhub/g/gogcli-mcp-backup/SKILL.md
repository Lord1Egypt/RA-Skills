---
name: gogcli-mcp-backup
description: Use when the user asks to create, push, inspect, verify or export an encrypted backup of their Google account (Gmail, Drive) with gog backup. Requires gogcli (`gog`) installed and authorised for the `gmail` and `drive` services.
---

# gogcli-mcp-backup

Google account backups MCP server via [gogcli](https://github.com/openclaw/gogcli) — auth + encrypted Google account backups (gog backup: init, push, status, verify, export).

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated: `gog auth add your@gmail.com --services gmail,drive`
- Node.js 22 or later

## Setup

```json
{
  "mcpServers": {
    "gogcli-backup": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-backup"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Tools (15)

Pushing (`gog_backup_init`, `gog_backup_push`, `gog_backup_gmail_push`) sends the account's data, encrypted, to a remote, so the host shows the user a confirmation prompt first; a client that cannot show it is refused. Pass `noPush` (without `remote` or `recipients`) to commit to the local repository only; `noPush` with a `remote` or `recipients` is still confirmed, because that stores the remote a later push uses, or commits shards encrypted to keys a later push sends. For a large mailbox or Drive, suggest the user run `gog backup push` from a shell.

| Tool | Description |
|------|-------------|
| `gog_backup_status` | Inspect the encrypted backup without decrypting it: repo, services, shard and row counts |
| `gog_backup_verify` | Decrypt and verify every backup shard against the manifest |
| `gog_backup_init` | Set up the encrypted backup (identity, config, repo, remote); confirmation-gated unless `noPush` without `remote` or `recipients` |
| `gog_backup_push` | Export Google services into encrypted shards and push to the backup remote; confirmation-gated unless `noPush` without `remote` or `recipients` |
| `gog_backup_gmail_push` | Export Gmail only into encrypted shards and push to the backup remote; confirmation-gated unless `noPush` without `remote` or `recipients` |
| `gog_backup_export` | Decrypt the backup into a local plaintext export directory (Gmail as eml/Markdown) |
| `gog_backup_cat` | Decrypt one backup shard and return its JSONL rows, or write them to a file |
| `gog_auth_add` | Authorize a Google account via browser-based OAuth |
| `gog_auth_health` | Live per-account token health: validity, age, and pre-expiry warnings (detects invalid_grant) |
| `gog_auth_add_url` | Begin remote/headless OAuth (step 1): return a sign-in URL to open in any browser |
| `gog_auth_add_complete` | Complete remote/headless OAuth (step 2): exchange the pasted redirect URL and store the token |
| `gog_auth_list` | List all Google accounts stored in gogcli |
| `gog_auth_status` | Show gogcli auth configuration |
| `gog_auth_services` | List Google services and OAuth scopes supported by gogcli |
| `gog_auth_run` | Run any gog auth subcommand (escape hatch) |
