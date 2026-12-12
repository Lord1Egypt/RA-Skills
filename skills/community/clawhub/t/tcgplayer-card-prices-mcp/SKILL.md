---
name: tcgplayer-card-prices-mcp
description: "MCP server for TCGplayer Card Prices: market prices for Pokemon, Magic, Yu-Gi-Oh!, and more. Use when you want an AI agent to call the Tcgplayer Card Prices MCP server (get_tcgplayer_card_prices) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Tcgplayer Card Prices MCP"
  source: "https://github.com/mambalabsdev/mcp-tcgplayer-card-prices"
  npm: "@mambalabsdev/mcp-tcgplayer-card-prices"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Tcgplayer Card Prices MCP

## What this does

Takes card names, a set, a product line, or TCGplayer product IDs, and returns one row per product with market price, lowest listing, listing count, set, card number, and rarity. Price points add market and median prices per printing.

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
    "mamba-tcgplayer-card-prices": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-tcgplayer-card-prices"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_tcgplayer_card_prices`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `search_terms` | array | no | Card or product names to search on TCGplayer, for example charizard, black lotus, or blue-eyes white dragon. Each term is one search. Wrap a Clay column in a one item list. |
| `product_ids` | array | no | Optional. TCGplayer product numbers or product URLs, for example 219059 or https://www.tcgplayer.com/product/219059. Returns each product's current prices. |
| `product_line` | string | no | Optional. Limits every search to one game, for example pokemon, magic, yugioh, lorcana-tcg, one-piece-card-game, flesh-and-blood-tcg, or digimon-card-game. Alone, with no search term, it lists the whole line. |
| `set_name` | string | no | Optional. Limits every search to one set, as TCGplayer names it, for example Foundations or Battle Academy. Alone, with no search term, it lists the whole set. |
| `sort` | string | no | relevance (default), price_high, price_low, or name. Sorting is by market price. |
| `max_results_per_search` | number | no | Products to return for each search term, set, or product line. Default 100, maximum 9999. |
| `include_price_points` | boolean | no | yes reads each product's market price, listed median, and buylist market price for each printing, such as Normal and Foil, charged as a product row with price points instead of a product row. Default no. |
| `dedupe` | boolean | no | yes (default) returns each product once per run, so a product found by two searches is charged once. no returns it again for each search, charged each time. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount, counting the run start. Summary rows are always returned. |

## Example prompts

- "What is the TCGplayer market price of Charizard cards from Pokemon?"
- "List the most expensive cards in the Magic Foundations set on TCGplayer."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `product-row`, one product with its market price | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `product-detail-row`, one product with price points per printing | $0.008 | $0.0076 | $0.0072 | $0.0068 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Repeats, empty searches, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-tcgplayer-card-prices
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-tcgplayer-card-prices
- Publisher: Mamba Labs (mambalabsdev)
