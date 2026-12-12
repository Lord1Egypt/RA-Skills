---
name: tiktok-shop-products-mcp
description: "MCP server for TikTok Shop Products: TikTok Shop US products by keyword or category with price and units sold. Use when you want an AI agent to call the Tiktok Shop Products MCP server (search_tiktok_shop_products) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Tiktok Shop Products MCP"
  source: "https://github.com/mambalabsdev/mcp-tiktok-shop-products"
  npm: "@mambalabsdev/mcp-tiktok-shop-products"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Tiktok Shop Products MCP

## What this does

Takes keywords or TikTok Shop category links and returns one row per product with price, discount, rating, reviews, units sold, and shop, sorted by units sold.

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
    "mamba-tiktok-shop-products": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-tiktok-shop-products"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_tiktok_shop_products`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `keywords` | array | no | What to search for on TikTok Shop US, for example lipstick or air fryer. One search per keyword; each returns up to 30 products from the first page TikTok Shop shows. |
| `category_urls` | array | no | Optional. US TikTok Shop category pages, such as https://shop.tiktok.com/us/c/pet-supplies/602118. A category page lists 10 to 15 products, and TikTok Shop shows a different set on each read. |
| `sort` | string | no | Order of the products from each search or category page: best_sellers (default, most units sold first), relevance (TikTok Shop's order), price_low, or price_high. |
| `max_products_per_search` | number | no | Products to return for each keyword, after sorting. Default 30, which is the most a search page holds. |
| `category_reads` | number | no | How many times to read each category page. Each read can show different products; repeats are skipped and free. Default 1, maximum 5. |
| `dedupe` | boolean | no | yes (default) returns each product once per run, so a product found twice is charged once. no returns it again. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find the best selling lipsticks on TikTok Shop with prices and units sold."
- "List the products on the TikTok Shop pet supplies category page with their units sold."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `product-row`, one product from a search or category page | $0.0045 | $0.004275 | $0.00405 | $0.003825 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Repeats, unmatched searches, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-tiktok-shop-products
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-tiktok-shop-products
- Publisher: Mamba Labs (mambalabsdev)
