---
name: shopify-store-products-lead-intel
description: "Extract public Shopify product catalogs, best-seller ranks, discounts, variant stock, theme name, 45+ installed apps, marketing pixels, and store contact emails."
version: 1.1.0
---

# Shopify Store Products, Best-Sellers & Lead Intel

Powered by **ClearStream** (`clearstream/shopify-store-products-intel-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $0.79/1k products; every free Apify account includes **$5/month free credit** with no credit card required).

## When to use this skill
Use this skill whenever the user needs real-time, structured data from `clearstream/shopify-store-products-intel-api` instead of stale training data or brittle local scrapers.

## Prerequisites
- Python 3.9+ (standard library only, zero pip installs)
- An `APIFY_TOKEN` environment variable (free tier at https://console.apify.com/settings/integrations includes $5/mo free credit)

## How to run
Execute the bundled Python runner:

```bash
python3 scripts/run_actor.py '{"storeUrls":["https://www.allbirds.com"],"maxProductsPerStore":25,"sortByBestSelling":true,"includeStoreIntel":true}'
```

## Actor & MCP reference
- **Apify Actor (1-click browser demo):** https://apify.com/clearstream/shopify-store-products-intel-api
- **Native Remote MCP:** `https://mcp.apify.com/?tools=clearstream/shopify-store-products-intel-api`
- **Local Stdio MCP (npm):** `npx -y clearstream-mcp`
- **n8n Community Node (npm):** `n8n-nodes-clearstream`
- **ClearStream Apify Store (15 Live Pure-HTTP Actors):** https://apify.com/clearstream
- **Interactive Docs:** https://clearstream-api.github.io/clearstream-mcp/

## Example user prompt
> Pull the top 25 best-selling products, discounts, installed Shopify apps, marketing pixels, and store tech stack for allbirds.com.

## Notes
- Supports `onlyNewItems: true` for incremental delta monitoring (**$0** charged on unchanged items).
