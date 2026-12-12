---
name: brand-sponsor-finder-mcp
description: "MCP server for Brand Sponsor Finder. Find brands that pay creators in a niche, from YouTube descriptions, podcast show notes, newsletters, event sponsor pages, partnership jobs, and creator programs, with evidence links. Runs on Apify. Use when you want an AI agent to call the Brand Sponsor Finder MCP server (find_brand_sponsors) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Brand Sponsor Finder MCP"
  source: "https://github.com/mambalabsdev/mcp-brand-sponsor-finder"
  npm: "@mambalabsdev/mcp-brand-sponsor-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Brand Sponsor Finder MCP

## What this does

- Reads public YouTube video descriptions (channel feeds, or your own YouTube Data API key), podcast show notes, newsletter issues, and event sponsor pages for sponsor lines, promo codes, and sponsor slots.
- Follows shortlinks and affiliate redirects to the brand's own domain, and merges every sighting into one row per brand domain.
- Checks the brands it found for open partnership job posts (Greenhouse, Lever, Ashby) and creator or affiliate program pages, which become the brand's public contact.
- Returns only sightings inside your date window, each with an evidence link. Instagram, TikTok, and the Meta Ad Library are not read.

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
    "mamba-brand-sponsor-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-brand-sponsor-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_brand_sponsors`.

## Inputs

Every buyer facing input of the actor, unchanged, plus the two paging settings. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `niche` | string | The audience niche, for example "health and fitness", "beauty and skincare", or "food and beverage". Searches for channels, shows, and newsletters use it, and every row carries it. These three niches also start from a list of sources Mamba Labs has read before (turn off with use_niche_presets) |
| `audience_keywords` | string | Optional. More search terms for the audience, one per line or separated by commas, for example "strength training". Each one widens the podcast, newsletter, and (with your key) YouTube channel search. Up to 20. A text field, so a Clay column maps straight in |
| `window_days` | string | Only sightings from the last N days. Whole number, default 90, at most 365. Sent as text so Clay works Default 90 |
| `sources` | string | Optional. Which sources to run, separated by commas, any of: youtube, podcast, event, newsletter, job_post, program. Empty runs all of them. job_post and program check the brands the other sources found |
| `seed_sources` | string | Optional. YouTube channel URLs or @handles, podcast RSS feed URLs, or newsletter URLs to read first, one per line or separated by commas. Each is read even beyond the per source limits |
| `event_calendar` | string | Optional. Events whose sponsor or partner page to read, as a JSON list of objects: [{"name": "...", "url": "sponsor page URL", "date": "YYYY-MM-DD", "city": "...", "audience": "...", "size": "..."}], or one sponsor page URL per line. url is needed; the rest is optional. A dated event inside the window gives dated rows; an undated or upcoming event gives undated rows |
| `use_niche_presets` | string | true or false, default true. For health and fitness, beauty and skincare, and food and beverage, also read the channels, shows, newsletters, and event pages Mamba Labs has read before Default true |
| `include_brands` | string | true or false, default true. One row per brand domain with sighting count, last seen date, sources, creators or events, contact, and recency score Default true |
| `include_sightings` | string | true or false, default true. One row per sighting with its evidence link, date, promo code, placement type, and pitch angle Default true |
| `max_channels` | string | YouTube channels read per run. Whole number, default 20, at most 100. Sent as text so Clay works Default 20 |
| `max_videos_per_channel` | string | Newest uploads read per channel (the public feed holds 15). Whole number, default 15, at most 50. Sent as text so Clay works Default 15 |
| `max_podcasts` | string | Podcast shows read per run. Whole number, default 15, at most 100. Sent as text so Clay works Default 15 |
| `max_episodes_per_podcast` | string | Newest episodes read per show. Whole number, default 8, at most 30. Sent as text so Clay works Default 8 |
| `max_newsletters` | string | Newsletters read per run. Whole number, default 8, at most 50. Sent as text so Clay works Default 8 |
| `max_issues_per_newsletter` | string | Newest issues read per newsletter. Whole number, default 8, at most 30. Sent as text so Clay works Default 8 |
| `max_brands_to_check` | string | Brands, most sighted first, whose job boards and program pages are checked. Whole number, default 25, at most 200. Sent as text so Clay works Default 25 |
| `max_charge_usd` | string | Optional. The run stops before it would charge more than this |
| `max_rows` | string | Wrapper setting, not sent to the actor. Rows returned per call: whole number, default 50, at most 200 |
| `cursor` | string | Wrapper setting, not sent to the actor. The `next_cursor` from the previous call. Starts no run and returns the next page of that run's rows |

## Example prompts

- "Find brands sponsoring health and fitness creators in the last 90 days."
- "Which brands paid beauty YouTubers this month? Brand rows only."
- "List coffee brands sponsoring podcasts and newsletters, with promo codes."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `brand-row`, one brand returned as a row: domain, sighting count, last seen date, sources, creators or events it paid, public contact, and recency score | $0.02 | $0.019 | $0.018 | $0.017 |
| `sighting-row`, one public placement returned as a row: brand, source, creator or event, date, evidence link, promo code, placement type, and pitch angle | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

Free rows: a run with no result writes one free row that says why, and a refused input writes one free row whose error_reason starts with input_invalid:.

## Source

- Repository: https://github.com/mambalabsdev/mcp-brand-sponsor-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-brand-sponsor-finder
- Publisher: Mamba Labs (mambalabsdev)
