---
name: website-traffic-rank-estimator-mcp
description: "MCP server for the Mamba Labs Website Traffic Rank Estimator actor on Apify. Get a research grade Tranco popularity rank and trend for any company domain. Use when you want an AI agent to call the Website Traffic Rank Estimator MCP server (estimate_website_traffic_rank) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Website Traffic Rank Estimator MCP"
  source: "https://github.com/mambalabsdev/mcp-website-traffic-rank-estimator"
  npm: "@mambalabsdev/mcp-website-traffic-rank-estimator"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Website Traffic Rank Estimator MCP

## What this does

Give it a company domain and it returns that domain's position on the public Tranco list, the date of that position, a band from `top_1k` through `beyond_1m`, and whether the domain has been rising, falling or stable over roughly forty daily observations. One flat row per company.

These are ranks, not traffic. A Tranco rank does not convert to visits, sessions or a monthly number, and this tool will never return a visit count. A lower rank number is better, so the trend is given in words rather than as a signed number. Most B2B domains are not on the list at all and return `not_found`, which is normal rather than disqualifying. Cloudflare Radar and Chrome UX Report are available as extra sources with your own free keys, and a source you did not supply a key for reports `skipped` rather than `not_found`, because nobody looked.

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
    "mamba-website-traffic-rank-estimator": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-website-traffic-rank-estimator"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `estimate_website_traffic_rank`.

## Inputs

- `company_domain` (optional): bare company domain, for example `stripe.com`. This is the lookup key and the join key for every other actor in the fleet.
- `company_domains` (optional): Optional. A list of bare company domains, one per line, for example stripe.com. Each domain becomes its own row, so a list of 500 is one run and one start charge instead of 500. Per company fields above (name, handle, ids) apply only to the single Company Domain row, never to the list.
- `company_name` (optional): carried through to the output row for joining. Rank lookup is keyed on the domain alone, so the name does not change the answer.
- `sources` (optional): which rank sources to query. One of `tranco`, `tranco_radar`, `tranco_crux` or `all`. Tranco is free and needs no key. Cloudflare Radar and Chrome UX Report each need your own free key, and a source you did not supply a key for reports `skipped` rather than `not found`.
- `includeTrend` (optional): when true (the default) the rank history Tranco already returns is used to say whether the domain is rising, falling or stable. It costs nothing extra, because the history arrives in the same response.
- `minRank` (optional): one of `none`, `1000`, `10000`, `100000` or `1000000`. It sets `rank_meets_threshold` on the row, so you can filter a list to established sites without writing the comparison yourself. It never drops a row and never changes the rank returned.
- `cloudflareApiToken` (optional): your own Cloudflare API token, free to create at dash.cloudflare.com. Used only when `sources` includes Radar.
- `cruxApiKey` (optional): your own Google API key with the Chrome UX Report API enabled, free at console.cloud.google.com. Used only when `sources` includes CrUX.
- `skipCache` (optional): when false (the default) a successful lookup is cached for seven days and reused. Set true to force a fresh fetch.
- `max_charge_usd` (optional): spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged.

## Example prompts

- "What is the Tranco rank for stripe.com, and is it rising or falling?"
- "Give me the popularity band for this domain and skip the trend."
- "Rank these domains and flag the ones inside the top 100,000."
- "Look up figma.com on Tranco and Cloudflare Radar. Here is my Cloudflare token."

## Pricing

You pay per event on Apify, billed to your own Apify account. Prices from the live pricing record, read 2026-10-16:

| Event | Price per event (USD) | Fires when |
| --- | --- | --- |
| `apify-actor-start` | $0.00005 | Charged when the Actor starts running. Number of events charged depends on Actor memory (one event per GB, minimum one event). |
| `company-checked` | $0.0025 on the Free plan, down to $0.00175 on higher Apify plans | Once per company for which the rank lookup completed and a non degraded row was produced, whether or not anything was found. A not_found row fires this event, because looking and finding nothing is a real answer and it is the work you asked for. A degraded row, where the lookup could not run at all, fires nothing. |
| `rank-resolved` | $0.002 on the Free plan, down to $0.0014 on higher Apify plans | Once per company where a numeric rank was returned by at least one source and banded. Does not fire when the domain is absent from every source queried, which is a real answer and is covered by the check event. |

The [actor's Apify page](https://apify.com/mambalabs/website-traffic-rank-estimator) carries the current prices. Running this server consumes Apify credits.

## Source

- Repository: https://github.com/mambalabsdev/mcp-website-traffic-rank-estimator
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-website-traffic-rank-estimator
- Publisher: Mamba Labs (mambalabsdev)
