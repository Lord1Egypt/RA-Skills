---
name: gogcli-mcp-youtube
description: Use when the user asks to search YouTube, read video, channel, playlist or comment details, or manage their own playlists and subscriptions. Requires gogcli (`gog`) installed and authorised for the `youtube` service.
---

# gogcli-mcp-youtube

YouTube MCP server via [gogcli](https://github.com/openclaw/gogcli) — auth + videos, channels, playlists, comments, subscriptions and search (YouTube Data API v3).

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated: `gog auth add your@gmail.com --services youtube`
- Node.js 22 or later

Reads use the `youtube.readonly` scope. Comments and every write (playlists, subscriptions) need `youtube.force-ssl`: add `--extra-scopes https://www.googleapis.com/auth/youtube.force-ssl` to `gog auth add`, or pass it as `extraScopes` to `gog_auth_add_url`.

## Setup

```json
{
  "mcpServers": {
    "gogcli-youtube": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-youtube"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Tools (23)

### YouTube Tools (15)

Reads use the selected account (OAuth `youtube.readonly`) when one is set; otherwise gog falls back to its configured `youtube_api_key`. Comments and every write need `youtube.force-ssl` (see Requirements). A public or unlisted `gog_youtube_playlists_create` and every `gog_youtube_playlists_delete` ask the user to confirm first.

| Tool | Description |
|------|-------------|
| `gog_youtube_run` | Run any gog youtube subcommand (escape hatch) |
| `gog_youtube_search` | Search YouTube for videos, channels or playlists |
| `gog_youtube_videos_list` | Get videos by ID, the most-popular chart, or your liked/disliked videos |
| `gog_youtube_channels_list` | Get channels by ID, or your own channel |
| `gog_youtube_activities_list` | List a channel's recent activity, or your own |
| `gog_youtube_comments_list` | List comment threads on a video, or comments mentioning a channel |
| `gog_youtube_playlists_list` | List a channel's playlists, or your own |
| `gog_youtube_playlists_items_list` | List the videos in a playlist (LL = your liked videos) |
| `gog_youtube_playlists_create` | Create a playlist (asks first when public or unlisted) |
| `gog_youtube_playlists_add` | Add a video to one of your playlists |
| `gog_youtube_playlists_remove` | Remove a video from one of your playlists |
| `gog_youtube_playlists_delete` | Permanently delete one of your playlists (asks first) |
| `gog_youtube_subscriptions_list` | List the channels you're subscribed to |
| `gog_youtube_subscriptions_subscribe` | Subscribe to a channel |
| `gog_youtube_subscriptions_unsubscribe` | Unsubscribe from a channel |

### Auth Tools (8)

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
