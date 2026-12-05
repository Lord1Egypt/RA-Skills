---
name: bluepostr
description: Schedule and publish social media posts to Facebook, Instagram, LinkedIn, TikTok, YouTube, X, Threads, Pinterest and Bluesky through the BluePostr MCP server. Use when the user wants to write, schedule, post, check or reply to social media posts.
homepage: https://bluepostr.com
metadata: {"openclaw":{"requires":{"env":["BLUEPOSTR_API_KEY"]},"primaryEnv":"BLUEPOSTR_API_KEY"}}
---

# BluePostr

BluePostr is a social media scheduler for small businesses. Its remote MCP server lets an agent write, schedule and post to 9 social networks, check results and answer comments.

- Official website: https://bluepostr.com
- Setup guide: https://bluepostr.com/help/topic/claude-chatgpt
- Docs on GitHub: https://github.com/postbluehq/bluepostr-mcp

## Setup

1. The user needs a BluePostr account (the Free plan covers 2 social accounts) with at least one social account connected at https://bluepostr.com.
2. In BluePostr, open **Connect AI / MCP** and create a key. Store it as `BLUEPOSTR_API_KEY`.
3. Add the remote MCP server `https://bluepostr.com/mcp` (Streamable HTTP) with the header `Authorization: Bearer $BLUEPOSTR_API_KEY`. Clients that support OAuth can connect to the same URL and sign in instead of using a key.

## Tools

| Tool | What it does |
| --- | --- |
| `list_accounts` | Connected social accounts and groups |
| `create_post` | Draft, schedule or publish a post |
| `list_posts`, `get_post` | See scheduled, sent and failed posts |
| `update_post`, `delete_post`, `retry_post` | Change, remove or retry a post |
| `upload_media`, `request_upload_link`, `list_media`, `preview_media`, `delete_media` | Pictures and videos for posts |
| `get_analytics` | Results for sent posts |
| `list_inbox`, `get_inbox_thread`, `reply_inbox` | Comments and replies |

## How to use

1. Call `list_accounts` first. If nothing is connected, ask the user to connect an account at https://bluepostr.com and stop.
2. Write the post for the networks the user picked. Keep each network's length limit in mind.
3. Before posting or scheduling, show the exact text, media, accounts and time, and wait for the user's OK.
4. Use `create_post`. Save as a draft when the user wants to look first.
5. Afterwards, `list_posts` or `get_post` confirms it went out. Use `retry_post` for a failed post only after telling the user why it failed.
6. Never reply to comments with `reply_inbox` without showing the reply to the user first.
