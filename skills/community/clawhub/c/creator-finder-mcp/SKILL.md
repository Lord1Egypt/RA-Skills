---
name: creator-finder-mcp
description: "MCP server for the Mamba Labs Influencer Finder actor on Apify. Keywords or a curated niche in, influencer handles out, one flat row per creator per platform. Use when you want an AI agent to call the Influencer Finder MCP server (find_influencers) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Influencer Finder MCP"
  source: "https://github.com/mambalabsdev/mcp-creator-finder"
  npm: "@mambalabsdev/mcp-creator-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Influencer Finder MCP

## What this does

MCP server for the Mamba Labs [Influencer Search Across TikTok, Instagram and YouTube](https://apify.com/mambalabs/creator-finder) actor on Apify.

Keywords or a curated niche in, influencer handles out, one flat row per creator per platform.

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
    "mamba-creator-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-creator-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_influencers`.

## Inputs

### `find_influencers`

Find influencers by keyword or niche across seven creator platforms, with follower counts.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `keywords` | array | no | Search phrases, one per line, for example "budget travel" or "meal prep coach". Each keyword is searched on each platform. Use `niche` instead to load a curated keyword set. |
| `niche` | string | no | Loads a curated set of search keywords for the niche (about 60 per niche, measured in the September 2026 pre-research). `max_keywords_per_niche` caps how many are used. Leave as custom to search only your keywords. Default `"custom"`. |
| `max_keywords_per_niche` | integer | no | How many keywords from the niche set to search. 1 to 60. Default `10`. |
| `platforms` | array | no | Which platforms to search, and which platforms a bare @handle is looked up on. A full profile URL carries its own platform and ignores this. Supported: TikTok, Instagram, YouTube, Pinterest, Twitch, Threads, and podcasts. |
| `max_creators_per_keyword` | integer | no | Cap per search. Search engines honor the site: filter for the first page or two only, so 20 to 30 per keyword with more keywords beats deep paging. Default `20`. |
| `max_creators` | integer | no | Hard cap on rows returned, so a broad niche cannot run away. Default `200`. |
| `follower_min` | integer | no | Drop creators whose follower count is known and below this. A creator whose count the search did not show is kept, so a later profile read can fill it. Default `5000`. |
| `follower_max` | integer | no | Drop creators whose follower count is known and above this. Default `500000`. |
| `us_only` | boolean | no | Launch scope is US creators. Discovery carries no country signal, so country_guess is null on every row of this actor and this field changes nothing here. It is accepted so the same input runs unchanged on the Influencer Lead List Builder. Default `true`. |
| `batch_size` | integer | no | Rows fetched at once. Leave empty for the measured per platform default; the measurement is in the README. Higher is faster and, above the measured point, loses rows. |
| `keyword_time_budget_secs` | integer | no | Wall time allowed for each keyword on each platform, in seconds. A hung search page is given up at the budget, so a full niche set finishes as a SUCCEEDED run. 10 to 600. Default `60`. |
| `country` | string | no | Runs the search engine queries from this country so results lean to creators there: `any`, `US`, `GB`, `CA`, `AU`, `IE`, `NZ`, `DE`, `FR`, `NL`, or `SE`. `any` rotates the exit country. Default `"any"`. |
| `contribute_to_shared_pool` | boolean | no | On by default. Contributes the public records this run finds to a shared creator and agency pool that all users of this actor read from. Only public data already in the returned rows is sent, and a contribution is not charged. Set false to read the pool and write nothing. Default `true`. |
| `max_charge_usd` | number | no | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit to rely on the maximum cost per run set in Apify. |

Nothing is required. Influencer Finder answers a run with no usable input with a row carrying `row_status` and `error_reason` rather than failing, and the tool mirrors that.

## Pricing

Influencer Finder is pay per event on Apify. Every price below is flat across every tier: FREE, BRONZE, SILVER, GOLD, PLATINUM, and DIAMOND.

| Event | Charged for | Price | Fires when |
| --- | --- | ---: | --- |
| `actor-start` | Actor start | $0.001 | Once per run, on start. Covers the run overhead. |
| `apify-actor-start` | Apify actor start | not charged | Apify's synthetic start event. This actor prices its own `actor-start` event instead, so `apify-actor-start` is not charged on top of it. |
| `creator-found` | Creator found | $0.007 | Once per creator row returned by keyword or niche discovery with a handle and a profile URL. A search that returns nothing charges nothing. |

## Source

- Repository: https://github.com/mambalabsdev/mcp-creator-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-creator-finder
- Publisher: Mamba Labs (mambalabsdev)
