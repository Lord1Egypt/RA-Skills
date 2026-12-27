---
name: gogcli-mcp-photos
description: Use when the user asks to list or download Google Photos media or albums the app created, upload photos, create albums, or pick photos from their library through the Photos Picker. Requires gogcli (`gog`) installed and authorised for the `photos,photospicker` services.
---

# gogcli-mcp-photos

Google Photos MCP server via [gogcli](https://github.com/openclaw/gogcli) — auth + app-created media and albums, uploads, and the Photos Picker.

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated: `gog auth add your@gmail.com --services photos,photospicker`
- Node.js 22 or later

Since Google's 2025 Photos Library API change, the Library API sees only media and albums **this app created**. To choose from the rest of your library, use the Photos Picker tools (`photospicker`, an explicit opt-in service).

Uploading and creating albums need the `photoslibrary.appendonly` scope: add `--extra-scopes https://www.googleapis.com/auth/photoslibrary.appendonly` to `gog auth add`, or pass it as `extraScopes` to `gog_auth_add_url`.

## Setup

```json
{
  "mcpServers": {
    "gogcli-photos": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-photos"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Picking from the whole library

The Library tools only see app-created media. To work with the user's other photos:
`gog_photos_picker_create` → give the user the returned `pickerUri` to open in their own browser →
`gog_photos_picker_wait` (repeat until the selection is done) → `gog_photos_picker_list` →
`gog_photos_picker_download`. End with `gog_photos_picker_delete`.

## Uploading on a hosted deployment

A hosted (remote) server cannot read paths on your machine. Call `gog_upload_slots`, PUT each file to
its `uploadUrl`, then pass the `blobKeys` to `gog_photos_upload` (up to 25 MiB a file; deleted after
success, kept on failure). Locally, pass `localPaths` inside `GOG_FILE_ROOTS`; a small file can also go
as base64 `content` + `name`.

## Tools (23)

| Tool | Description |
|------|-------------|
| `gog_photos_list` | List app-created media items, newest first |
| `gog_photos_search` | Search app-created media by album, date range, media type, archive state and order |
| `gog_photos_get` | Get one media item's metadata, including its short-lived `baseUrl` |
| `gog_photos_download` | Download a media item's bytes to a file on the gog server |
| `gog_photos_upload` | Upload photos/videos (`localPaths`, `blobKeys` or `content` + `name`), optionally into an album |
| `gog_photos_albums_list` | List app-created albums |
| `gog_photos_albums_create` | Create an album |
| `gog_photos_picker_create` | Start a Picker session; returns the `pickerUri` for the user to open |
| `gog_photos_picker_get` | Get a Picker session's state |
| `gog_photos_picker_wait` | Wait up to 25 s for the user to finish picking; call again if not done |
| `gog_photos_picker_list` | List the media items picked in a session |
| `gog_photos_picker_download` | Download one picked item to a file on the gog server |
| `gog_photos_picker_delete` | End a Picker session |
| `gog_photos_run` | Run any `gog photos` subcommand (escape hatch) |
| `gog_upload_slots` | Get signed upload URLs so a hosted server can receive files you hold |
| `gog_auth_add` | Authorize a Google account via browser-based OAuth |
| `gog_auth_health` | Live per-account token health: validity, age, and pre-expiry warnings (detects invalid_grant) |
| `gog_auth_add_url` | Begin remote/headless OAuth (step 1): return a sign-in URL to open in any browser |
| `gog_auth_add_complete` | Complete remote/headless OAuth (step 2): exchange the pasted redirect URL and store the token |
| `gog_auth_list` | List all Google accounts stored in gogcli |
| `gog_auth_status` | Show gogcli auth configuration |
| `gog_auth_services` | List Google services and OAuth scopes supported by gogcli |
| `gog_auth_run` | Run any gog auth subcommand (escape hatch) |
