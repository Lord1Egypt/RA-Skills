---
name: multi-platform-social-posts-comments-mcp
description: "MCP server for Multi Platform Social Posts and Comments. Public posts and comments from 6 platforms in one row layout. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Multi Platform Social Posts Comments MCP server (get_social_posts_comments) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Multi Platform Social Posts Comments MCP"
  source: "https://github.com/mambalabsdev/mcp-multi-platform-social-posts-comments"
  npm: "@mambalabsdev/mcp-multi-platform-social-posts-comments"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Multi Platform Social Posts Comments MCP

## What this does

Give keywords or post addresses. The actor reads public posts and their comments from Bluesky, Hacker News, Mastodon, Lemmy, Reddit, and YouTube, with no login, and returns one row layout for all of them. Reddit is read from the Arctic Shift archive for the subreddits you name, or across all of Reddit with your own Serper or Brave key. A free status row per query and platform says what each returned or why it was blocked. Instagram, X, Facebook, TikTok, and LinkedIn are not covered.

All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

## Requirements

| Requirement | Needed | Used for |
| --- | --- | --- |
| Apify account and API token (`APIFY_TOKEN`) | Required | The server runs the Mamba Labs actor on Apify, billed to your own account |
| Node.js 18 or newer | Required | Starts the MCP server with `npx` |

Missing a required item? Stop and tell the user what is missing. Keys come from the environment and are never written into a file, a prompt, or the output.

## Setup

Add the server to your MCP client config:

```json
{
  "mcpServers": {
    "mamba-multi-platform-social-posts-comments": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-multi-platform-social-posts-comments"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_social_posts_comments`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `queries` | array | no | Keywords to search on each platform, up to 20. Mastodon reads a query as a hashtag, so crm tools becomes #crmtools. |
| `post_urls` | array | no | Addresses of posts to read comments from, such as your own posts, up to 100. Bluesky, Hacker News, Mastodon, Lemmy, Reddit, and YouTube. |
| `platforms` | array | no | Any of bluesky, hackernews, mastodon, lemmy, reddit, youtube. Default all 6. Used for queries; a post address picks its own platform. |
| `max_posts_per_platform` | number | no | Up to 500. Default 25. YouTube returns its first results page, about 20 videos. |
| `include_comments` | boolean | no | yes or no. Default yes. Each comment is a charged row. |
| `max_comments_per_post` | number | no | Up to 200. Default 20. YouTube returns its first comment page, about 20. |
| `since_date` | string | no | Only posts from this date, such as 2026-10-01. YouTube gives relative dates only, so YouTube rows are not filtered. |
| `mastodon_instance` | string | no | Host name to read hashtags from. Default mastodon.social. |
| `lemmy_instance` | string | no | Host name to search. Default lemmy.world. |
| `reddit_subreddits` | array | no | Subreddits to search for each query on Reddit, such as sales or r/sales, up to 10. Without your own search key, Reddit is searched through the Arctic Shift archive, which needs a subreddit. Leave empty to search all of Reddit with `search_api_key`. |
| `reddit_route` | string | no | `arctic_shift` (default): the Arctic Shift archive, free, needs `reddit_subreddits`. `search_key`: your own Serper or Brave key, searches all of Reddit. `both`: both, deduped. When the chosen route fails or cannot run, the actor uses the other one if it can and says so in `route_note`. |
| `search_provider` | string | no | `serper` or `brave`, the provider of `search_api_key`. Default `serper`. |
| `search_api_key` | string | no | Optional. Your own Serper or Brave Search key, used only to find Reddit posts across all of Reddit. Sent only to that provider, never logged or written to a row. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "What are people saying about CRM migrations on Hacker News and Bluesky?"
- "Collect the comments on these post addresses into one table."
- "Find recent public posts about cold email deliverability since October."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `social-row`, one post or comment | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.007 | $0.007 | $0.007 | $0.007 |

Platform status rows and refused input are free, and a blocked run charges only the start fee. Mamba Labs pays the platform costs of the run, Apify proxy traffic included. Search calls made with your own key are billed to you by your provider.

## Source

- Repository: https://github.com/mambalabsdev/mcp-multi-platform-social-posts-comments
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-multi-platform-social-posts-comments
- Publisher: Mamba Labs (mambalabsdev)
