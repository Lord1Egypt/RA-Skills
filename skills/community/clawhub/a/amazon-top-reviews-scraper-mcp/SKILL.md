---
name: amazon-top-reviews-scraper-mcp
description: "MCP server for Amazon Top Reviews Scraper. Top Amazon reviews and rating summary by ASIN on 8 marketplaces outside the US. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Amazon Top Reviews Scraper MCP server (get_amazon_top_reviews) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Amazon Top Reviews Scraper MCP"
  source: "https://github.com/mambalabsdev/mcp-amazon-top-reviews-scraper"
  npm: "@mambalabsdev/mcp-amazon-top-reviews-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Amazon Top Reviews Scraper MCP

## What this does

Give ASINs or product URLs on 8 Amazon marketplaces outside the US. You get one row per product with the rating, ratings count, and star split, and one flat row per top review: about 8 from the marketplace country and up to 5 from other countries, with date, stars, title, full text, variant, verified purchase, and helpful votes.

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
    "mamba-amazon-top-reviews-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-amazon-top-reviews-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_amazon_top_reviews`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `products` | array | no | ASINs or Amazon product URLs. A URL sets its own marketplace; an ASIN uses Marketplace below. From Clay, put the column inside a one item list. |
| `marketplace` | string | no | Marketplace for ASINs given without a URL. amazon.co.uk (default), amazon.de, amazon.fr, amazon.it, amazon.es, amazon.ca, amazon.co.jp, or amazon.in. amazon.com is not supported: its logged out pages show no reviews. |
| `include_other_countries` | boolean | no | yes (default) or no. The page also shows about 3 to 5 top reviews from other countries, which can include the United States. No keeps only the marketplace's own country. |
| `include_reviewer_names` | boolean | no | no (default) or yes. Yes adds the public display name Amazon shows on each review. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get the top reviews for ASIN B01N5IB20Q on amazon.de."
- "What do UK buyers say about this Amazon product?"
- "Compare the star split of these ASINs on amazon.co.jp."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `product-read`, one product page read, with up to about 13 top reviews | $0.03 | $0.0285 | $0.027 | $0.0255 |
| `product-not-found`, one ASIN Amazon reports as not on that marketplace | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.006 | $0.006 | $0.006 | $0.006 |

Review rows, blocked products, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-amazon-top-reviews-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-amazon-top-reviews-scraper
- Publisher: Mamba Labs (mambalabsdev)
