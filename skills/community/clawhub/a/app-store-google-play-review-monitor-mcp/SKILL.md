---
name: app-store-google-play-review-monitor-mcp
description: "MCP server for App Store and Google Play Review Monitor. App Store and Google Play reviews by country store, newest first, only new ones on a schedule, plus a rating trend row per app. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the App Store Google Play Review Monitor MCP server (monitor_app_reviews) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "App Store Google Play Review Monitor MCP"
  source: "https://github.com/mambalabsdev/mcp-app-store-google-play-review-monitor"
  npm: "@mambalabsdev/mcp-app-store-google-play-review-monitor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# App Store Google Play Review Monitor MCP

## What this does

- **Reviews**: Apple App Store and Google Play, in one row layout: stars, title, text, author, app version, date, helpful votes, and the developer reply where Google Play shows one.
- **Only new reviews**: with a `state_key`, each run skips the reviews an earlier run returned, per app and country.
- **Rating trend**: one `app_summary` row per app and country store with the app rating, rating count, the change since the last run, and the star split of the new reviews.
- **Developer domain**: every row carries the developer name, website, and domain.

Input with no app comes back as one free row whose `error_reason` starts with `input_invalid:`.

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
    "mamba-app-store-google-play-review-monitor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-app-store-google-play-review-monitor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `monitor_app_reviews`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `apps` | array | One per line: an App Store URL (https://apps.apple.com/us/app/slack/id618783545), an App Store id (id618783545), a Google Play URL, or a Google Play package name (com.Slack). Up to 100 apps per run |
| `countries` | array | Two letter store codes, one per line, for example us, gb, de. Default us. Up to 10. App Store reviews are separate per country. Google Play shows the same reviews in every country for one language, so its reviews are returned once, under the first country, and each other country gets its own rating row |
| `max_reviews_per_app` | string | Most reviews returned per app and country store in one run, newest first. Default 100. The App Store feed serves at most 500 per country; Google Play up to 2000 |
| `since` | string | Optional. Only reviews on or after this date (YYYY-MM-DD), or within this many days (30) |
| `star_ratings` | array | Optional. Only return reviews with these star ratings, for example 1 and 2 for complaints. Empty returns all |
| `only_new` | string | Default true. Each run remembers the reviews it returned, per app and country, under the state key |
| `state_key` | string | Names the saved state. Use one key per schedule, for example competitor-apps-daily |
| `reset_state` | string | true forgets the reviews returned before, so this run starts over |
| `include_summary` | string | Default true: one row per app and country store with the rating, rating count, change since the last run, and the stars of the new reviews |
| `language` | string | Language code for Google Play reviews and pages. Default en |
| `max_charge_usd` | string | Optional. The run stops before it would charge more than this |
| `proxy_mode` | string | A reliability choice. Default auto |

## Example prompts

- "Pull the 50 newest App Store and Google Play reviews for Slack in the US."
- "Which 1 and 2 star reviews did Notion get in the UK App Store in the last 30 days?"
- "Check my competitors' apps every morning and tell me what new reviews came in and whether their rating moved."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `review-row`, one App Store or Google Play review returned | $0.0001 | $9.5e-05 | $9e-05 | $8.5e-05 |
| `app-summary`, one app and country store checked: the app rating, rating count, change since the last run, and the stars of the new reviews. Off when include_summary is false | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `apify-actor-start`, per run start | $0.0006563 | $0.0006563 | $0.0006563 | $0.0006563 |

Rows for an app or input that could not be read are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-app-store-google-play-review-monitor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-app-store-google-play-review-monitor
- Publisher: Mamba Labs (mambalabsdev)
