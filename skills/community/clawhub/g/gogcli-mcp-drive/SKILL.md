---
name: gogcli-mcp-drive
description: Use when the user asks to browse, upload, download, share, or manage Google Drive files and folders. Triggers for requests involving Drive uploads/downloads, file permissions, shared drives (Team Drives), comments on files, copying or moving files, or any Drive operation. Includes auth and Drive tools only.
---

# gogcli-mcp-drive

Extended Google Drive MCP server via [gogcli](https://github.com/openclaw/gogcli) — 27 tools: auth + 9 base Drive + 13 extra dedicated Drive tools.

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated
- Node.js 22 or later

## Setup

```json
{
  "mcpServers": {
    "gogcli-drive": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-drive"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Extra Drive Tools

| Tool | What it does |
|------|-------------|
| `gog_drive_download` | Download a file (Google Docs → pdf/docx/xlsx/etc.) |
| `gog_drive_upload` | Upload a local file, replace existing (optionally only at a given version), or convert to Google format |
| `gog_drive_sync_push` | Recursively push a local directory into a Drive folder (additive; no remote deletes) |
| `gog_drive_copy` | Copy a file to a new file |
| `gog_drive_url` | Print shareable URLs for one or more files |
| `gog_drive_permissions` | List permissions on a file |
| `gog_drive_unshare` | Remove a permission |
| `gog_drive_drives_list` | List shared drives (Team Drives) |
| `gog_drive_comments_list` | List comments on a file |
| `gog_drive_comments_get` | Get a comment by ID |
| `gog_drive_comments_add` | Add a new comment |
| `gog_drive_comments_update` | Edit a comment |
| `gog_drive_comments_delete` | Delete a comment |
| `gog_drive_comments_reply` | Reply to a comment |
| `gog_drive_raw` | Raw Drive API file resource as lossless JSON (e.g. `fields: "version"`) |
| `gog_drive_inventory` | Read-only inventory of every file under a folder |
| `gog_drive_bulk_remove_public` | Remove every public link permission across a tree (asks first, listing them) |
| `gog_drive_bulk_update_role` | Change matching permission roles across a tree (asks first, with a fresh dry-run) |
| `gog_drive_changes_poll` | Drive changes since the previous call (one poll; state file keeps the cursor) |
| `gog_drive_changes_watch` | Notify an HTTPS webhook of Drive changes (asks first) |
| `gog_drive_changes_stop` | Stop a Drive changes webhook channel |

Plus the remaining extra tools (see `manifest.json`), 8 auth tools, 11 base Drive tools and `gog_upload_slots`.

## Files on a hosted deployment

When this server is hosted (remote), it cannot read paths on your machine. Call
`gog_upload_slots` with `files: [{filename}]`, PUT each file to its `uploadUrl`
with the slot's `curl` command, then pass the returned `blobKeys` to `gog_drive_upload` (instead of `localPath` or `content`).
Files up to 25 MiB; each is deleted from the upload store after the call succeeds
and kept if it fails. On a local install, pass a path as before.
