---
name: reddit-search-thread-scraper-mcp
description: "MCP server for Reddit Search and Thread Scraper. Reddit posts and comments by keyword, subreddit, or thread URL. Arctic Shift archive plus your own Serper or Brave key for search across all of Reddit. No Reddit login. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Reddit Search Thread Scraper MCP server (search_reddit) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Reddit Search Thread Scraper MCP"
  source: "https://github.com/mambalabsdev/mcp-reddit-search-thread-scraper"
  npm: "@mambalabsdev/mcp-reddit-search-thread-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Reddit Search Thread Scraper MCP

## What this does

Each search term runs inside each subreddit you list through Arctic Shift, or across all of Reddit with your own Serper or Brave key. By default a result is kept only when the search term is in the post's title or text, so loosely related results are dropped and not charged. Subreddits with no search term return their newest posts. Thread URLs return the post and its top comments. Every row names its source in `data_route`, and each query also returns one free summary row with its counts. No Reddit account, login, or Reddit API key is used, and no RSS feed is read.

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
    "mamba-reddit-search-thread-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-reddit-search-thread-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_reddit`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `search_terms` | array | no | Keywords to search Reddit for. With subreddits, each term runs inside each subreddit. |
| `subreddits` | array | no | Subreddits to search in, or to read when there is no search term. |
| `thread_urls` | array | no | Thread URLs to read with their comments, up to 200. |
| `reddit_route` | string | no | Main route: arctic_shift (default, needs a subreddit), search_key (your key, all of Reddit), or both. The other route takes over when the main one fails. |
| `search_provider` | string | no | Provider of your key: serper or brave. Default serper. |
| `search_api_key` | string | no | Your own Serper or Brave key, for keyword search across all of Reddit. Never stored or logged. |
| `read_current_state` | boolean | no | Read each post's current title, score, and comment count from Reddit's embed page. Default true. |
| `sort` | string | no | Search order: new, top, or comments (by stored score or comment count); relevance and hot read as new. Default new. |
| `subreddit_sort` | string | no | Subreddit read order: new, or top by stored score; hot and rising read as new. Default new. |
| `time_window` | string | no | For searches, only posts from the last hour, day, week, month, year, or all. Default month. |
| `since_days` | integer | no | Drop posts older than this many days. |
| `max_posts_per_query` | integer | no | Posts per search or subreddit, up to 1,000. Default 50. |
| `require_term_match` | boolean | no | Keep a search result only when the term is in its title or text. Default true. |
| `include_comments` | boolean | no | Also return the comments of every post found. Default false. |
| `max_comments_per_thread` | integer | no | Comments per thread, top first, up to 500. Default 25. |
| `comment_depth` | integer | no | Reply levels under each top level comment, 1 to 10. Default 3. |
| `only_new` | boolean | no | Skip posts and comments an earlier run returned for the same query. Default false. |
| `state_key` | string | no | Name for the only new results memory. |
| `max_charge_usd` | string | no | Optional cost cap for the run. |
| `proxy_mode` | string | no | auto or residential, for the embed page reads. A reliability setting; it does not get around Reddit's block. Default auto. |

## Example prompts

- "Find Reddit posts from the last week in r/sales and r/startups that mention cold email."
- "Search all of Reddit for posts asking for a cold email agency, using my Serper key."
- "Pull the top comments from this Reddit thread into a table."
- "What are people on r/SaaS posting about this month?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `post-row`, per Reddit post | $0.0015 | $0.001425 | $0.00135 | $0.001275 |
| `comment-row`, per Reddit comment | $0.0015 | $0.001425 | $0.00135 | $0.001275 |
| `apify-actor-start`, per run start | $0.003144 | $0.003144 | $0.003144 | $0.003144 |

Summary rows, refused input, a query no route could answer, search results without the term, and already delivered rows are free. A blocked run charges only the start fee. Mamba Labs pays the platform costs of the run, Apify proxy traffic included. Calls on your own search key are billed to you by your provider.

## Source

- Repository: https://github.com/mambalabsdev/mcp-reddit-search-thread-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-reddit-search-thread-scraper
- Publisher: Mamba Labs (mambalabsdev)
