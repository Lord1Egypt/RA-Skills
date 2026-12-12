---
name: shopify-app-store-chrome-web-store-listings-mcp
description: "MCP server for Shopify App Store and Chrome Web Store Listings. Shopify apps and Chrome extensions by category, keyword, or URL, with rating, reviews, pricing or users, and the developer's website, domain, address, and email. Runs on Apify. Clay-ready out. Use when you want an AI agent to call the Shopify App Store Chrome Web Store Listings MCP server (list_store_apps) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Shopify App Store Chrome Web Store Listings MCP"
  source: "https://github.com/mambalabsdev/mcp-shopify-app-store-chrome-web-store-listings"
  npm: "@mambalabsdev/mcp-shopify-app-store-chrome-web-store-listings"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Shopify App Store Chrome Web Store Listings MCP

## What this does

- **Shopify App Store**: apps per category (24 per page, paged), or by keyword matched against every app name in the store's app list. Rating, reviews, pricing line, Built for Shopify flag, launch date, developer page, website, address.
- **Chrome Web Store**: extensions per category (about 32 per category page), or by keyword across the categories. Rating, exact rating count, users, version, last update, developer website, address, email, and phone.
- **Developer domain**: the registrable domain of the developer website on every row, ready to join to a company list.

Apps below your rating or review filter are skipped and never billed. Input with nothing to run comes back as one free row whose `error_reason` starts with `input_invalid:`.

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
    "mamba-shopify-app-store-chrome-web-store-listings": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-shopify-app-store-chrome-web-store-listings"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `list_store_apps`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `categories` | array | One per line. Shopify App Store: a category URL or slug from apps.shopify.com/categories, for example marketing-and-conversion-marketing-email-marketing. Chrome Web Store: a category URL or one of productivity/communication, productivity/developer, productivity/education, productivity/tools, productivity/workflow, lifestyle/art, lifestyle/entertainment, lifestyle/fun, lifestyle/games, lifestyle/household, lifestyle/news, lifestyle/shopping, lifestyle/social, lifestyle/travel, lifestyle/well_being, make_chrome_yours/accessibility, make_chrome_yours/functionality, make_chrome_yours/privacy |
| `keywords` | array | Optional. Shopify: matched against every app name in the Shopify App Store app list. Chrome: matched against the name and summary of the extensions on the categories you gave, or on all 18 categories when you gave none. Every word of the keyword must match |
| `app_urls` | array | Optional. apps.shopify.com or chromewebstore.google.com listing URLs to read directly. Always read, outside the max apps cap |
| `stores` | array | Which stores a keyword is searched in: shopify_app_store, chrome_web_store, or both. Default both. Categories and listing URLs name their own store |
| `max_apps` | string | Most apps per category and per keyword. Default 50, up to 500. A Chrome category page lists about 32 extensions |
| `include_details` | string | Default true. Keyword and URL rows always read the listing page |
| `min_rating` | string | Optional. Skip apps rated below this, for example 4 |
| `min_reviews` | string | Optional. Skip apps with fewer reviews or ratings than this |
| `max_charge_usd` | string | Optional. The run stops before it would charge more than this |
| `proxy_mode` | string | A reliability choice. Default auto |

## Example prompts

- "List the top 20 email marketing apps in the Shopify App Store with their developer websites."
- "Which productivity extensions in the Chrome Web Store have over 100,000 users, and how do I contact their developers?"
- "Find Shopify apps with 'reviews' in the name rated 4.5 or higher."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `app-listing`, one Shopify app or Chrome extension returned, with its listing page read unless include_details is false | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.0006313 | $0.0006313 | $0.0006313 | $0.0006313 |

Rows for a category, sitemap, or listing that could not be read are free, and so is the no_results row.

## Source

- Repository: https://github.com/mambalabsdev/mcp-shopify-app-store-chrome-web-store-listings
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-shopify-app-store-chrome-web-store-listings
- Publisher: Mamba Labs (mambalabsdev)
