---
name: reddit-brand-presence-mapper-mcp
description: "MCP server for the Mamba Labs Reddit Brand Presence and Mention Monitor actor on Apify. Resolve a company domain to its subreddit and sample public mentions of the brand. Use when you want an AI agent to call the Reddit Brand Presence Mapper MCP server (map_reddit_brand_presence) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Reddit Brand Presence Mapper MCP"
  source: "https://github.com/mambalabsdev/mcp-reddit-brand-presence-mapper"
  npm: "@mambalabsdev/mcp-reddit-brand-presence-mapper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Reddit Brand Presence Mapper MCP

## What this does

Give it a company domain and it returns that company's subreddit, how alive that subreddit is, and, with your own search key, a sample of how much the brand is talked about across Reddit as a whole. One flat row per company.

Read these limits before you build on it. Arctic Shift searches only inside a named subreddit, so mentions across all of Reddit need your own Serper or Brave key; without one, `mentions_status` reads `needs_search_key` and no mention event is charged. Arctic Shift is an outside archive run by an independent open source project, and it rate limits fast repeat calls: on 2026-11-12, 1 company in each of two runs of 10 read `blocked` after 5 retries. A `blocked` row charges nothing and is worth retrying.

All of the lookup runs on Apify. This package is a thin client that calls the actor and hands back the result unchanged.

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
    "mamba-reddit-brand-presence-mapper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-reddit-brand-presence-mapper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `map_reddit_brand_presence`.

## Inputs

- `company_domain` (optional): bare company domain, for example `shopify.com`. Supply this or a handle. With a domain the actor runs full discovery; with a handle it skips straight to the fetch.
- `company_domains` (optional): a list of bare company domains. Each becomes its own row, so a list of 500 is one run and one start charge.
- `company_name` (optional): improves search accuracy and is what the identity gate checks a discovered profile against, so supplying it reduces wrong matches.
- `handle` (optional): the subreddit name with or without the `r/` prefix, for example `stripe`. Skips discovery. Read from Arctic Shift, no key needed.
- `mentionQuery` (optional): what to search for site wide brand mentions. Needs `search_api_key`, because Arctic Shift searches only inside a named subreddit. Defaults to your domain in quotes, which is more precise than the brand name.
- `includeMentions` (optional): true (the default) pulls a mention sample when a search key is given; without one the row says `needs_search_key` and charges nothing for mentions. False for the subreddit only.
- `includeFollowerCounts` (optional): kept so saved calls still validate. No effect in actor version 0.3.
- `skipCache` (optional): kept so saved calls still validate. No effect in actor version 0.3.
- `reddit_route` (optional): main route. `arctic_shift` (default, free archive, no key), `search_key` (your Serper or Brave key searches `site:reddit.com` for the subreddit and the mentions), or `both`. The run falls back to the other route on its own when the main one fails and the other can run. With no key, every choice runs as `arctic_shift`.
- `search_provider` (optional): `serper` or `brave`, the provider of your key. Defaults to `serper` when a key is given. Exa is not offered: it returned 0 reddit.com results in testing on 2026-11-12.
- `search_api_key` (optional): your own Serper or Brave key. Used for that run only, never stored, never written to a row. Your provider bills you for up to 2 searches per company.
- `redditClientId` (optional): your own Reddit app client id, for a live subscriber count and as a fallback when Arctic Shift fails. Only for apps Reddit approved before 2026-10-31; this route ends when Reddit closes its API by March 2027.
- `redditClientSecret` (optional): your own Reddit app client secret, paired with the client id. Used for that run only and never stored.
- `max_charge_usd` (optional): spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged.

Supply either `company_domain` or `handle`.

## Example prompts

- "Find the subreddit for monzo.com and tell me how active it is."
- "Map the Reddit presence for stripe.com and search mentions for \"stripe.com\" rather than the brand name."
- "Look up r/monzo and skip the site wide mention sample."
- "Map the Reddit presence for notion.com with my Serper key and tell me which subreddit talks about it most."
- "Is there an official subreddit for figma.com?"

## Pricing

You pay per event on Apify, billed to your own Apify account. Prices from the live pricing record, read 2026-10-16:

| Event | Price per event (USD) | Fires when |
| --- | --- | --- |
| `apify-actor-start` | $0.00005 | Charged when the Actor starts running. Number of events charged depends on Actor memory (one event per GB, minimum one event). |
| `company-checked` | $0.0095 on the Free plan, down to $0.00665 on higher Apify plans | Once per company where at least one source answered and a non degraded row was produced, whether or not a subreddit was found. Does not fire on a degraded row or on a company where every source failed. |
| `profile-resolved` | $0.0065 on the Free plan, down to $0.00455 on higher Apify plans | Once per company whose subreddit passed the identity gate and returned its newest posts. |
| `mention-sample-collected` | $0.008 on the Free plan, down to $0.0056 on higher Apify plans | Once per company for which the search returned at least one Reddit post. Does not fire without a search key, on a refused key, or when mentions are turned off. |

A blocked run charges only the start fee. From actor version 0.3, a company where every source failed charges no `company-checked` and no `profile-resolved`; up to 0.2.15 such a company still charged `company-checked`. Your search key and Reddit app are billed by their own providers.

The [actor's Apify page](https://apify.com/mambalabs/reddit-brand-presence-mapper) carries the current prices. Running this server consumes Apify credits.

## Source

- Repository: https://github.com/mambalabsdev/mcp-reddit-brand-presence-mapper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-reddit-brand-presence-mapper
- Publisher: Mamba Labs (mambalabsdev)
