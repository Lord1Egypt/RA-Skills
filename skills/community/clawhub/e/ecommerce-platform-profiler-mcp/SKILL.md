---
name: ecommerce-platform-profiler-mcp
description: "MCP server for the Mamba Labs Ecommerce Platform Profiler actor on Apify. Detect the ecommerce platform, payment providers and catalogue size behind a storefront. Use when you want an AI agent to call the Ecommerce Platform Profiler MCP server (profile_ecommerce_platform) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Ecommerce Platform Profiler MCP"
  source: "https://github.com/mambalabsdev/mcp-ecommerce-platform-profiler"
  npm: "@mambalabsdev/mcp-ecommerce-platform-profiler"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Ecommerce Platform Profiler MCP

## What this does

Give it a company domain and it reads the storefront and returns which ecommerce platform it runs on, which payment providers it loads, whether it sells subscriptions, roughly how many products it lists, and which currencies and shipping destinations it takes. One flat row per company.

Detected platforms include Shopify, WooCommerce, Magento, BigCommerce, Salesforce Commerce, Squarespace, Wix, PrestaShop and commercetools. Reads are static: the homepage, the sitemap, and optionally the public cart page. No browser is used, so a storefront that reveals its platform only after JavaScript runs is reported as `not_extractable` rather than labeled with the nearest guess. Confidence follows the kind of evidence, so a vendor header is high and a substring in the HTML is low.

All of the detection runs on Apify. This package is a thin client that calls the actor and hands back the result unchanged.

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
    "mamba-ecommerce-platform-profiler": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-ecommerce-platform-profiler"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `profile_ecommerce_platform`.

## Inputs

- `company_domain` (optional): bare company domain, for example `allbirds.com`. This is the storefront that gets read, and it is the join key against every other actor in the fleet.
- `company_domains` (optional): Optional. A list of bare company domains, one per line, for example stripe.com. Each domain becomes its own row, so a list of 500 is one run and one start charge instead of 500. Per company fields above (name, handle, ids) apply only to the single Company Domain row, never to the list.
- `company_name` (optional but strongly recommended): what the identity gate checks a discovered record against, so supplying it is the cheapest way to reduce wrong matches.
- `includeProductCount` (optional): when true (the default) the catalog size is estimated, from the Shopify products endpoint where the store is Shopify and from the sitemap otherwise. It costs one or two extra requests.
- `includePaymentProviders` (optional): when true (the default) the payment provider scripts loaded on the storefront are detected. Providers that load only inside a real checkout are invisible from the homepage, which is why `checkCheckout` exists.
- `checkCheckout` (optional): when true the public cart page is also read, because several payment and buy now pay later providers load there and not on the homepage. This never adds an item, never starts a checkout and never submits anything. It is a plain read of a public URL and costs one extra request.
- `escalateOnBlock` (optional): when true (the default) a storefront that answers 403 or 429 is retried once from a residential exit, because a bot challenge on a first read is common. Set false to fail fast and cheap.
- `skipCache` (optional): when false (the default) a successful lookup is cached for seven days and reused. Set true to force a fresh fetch.
- `max_charge_usd` (optional): a cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit it to rely on the maximum cost per run set in Apify.

## Example prompts

- "What ecommerce platform does allbirds.com run on?"
- "Profile gymshark.com and include the payment providers loaded on the cart page."
- "Does this storefront sell subscriptions, and roughly how many products does it list?"
- "Check the platform for this domain but fail fast if the site blocks us."

## Pricing

Price per event on the Apify FREE plan, from the live pricing record; paid Apify plans pay less per event.

| Event | Price (USD) |
| --- | --- |
| Actor Start (`apify-actor-start`) | 0.00005 |
| Company checked (`company-checked`) | 0.0035 |
| Platform detected (`platform-detected`) | 0.003 |
| Product count estimated (`product-count-estimated`) | 0.0025 |

## Source

- Repository: https://github.com/mambalabsdev/mcp-ecommerce-platform-profiler
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-ecommerce-platform-profiler
- Publisher: Mamba Labs (mambalabsdev)
