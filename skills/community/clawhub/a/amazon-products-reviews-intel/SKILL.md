---
name: amazon-products-reviews-intel
description: "Extract Amazon product prices, Best Sellers Rank, Buy Box specs, and verified customer reviews across 12 marketplaces in 256 MB RAM without login."
version: 1.2.0
---

# Amazon Products, Pricing & Verified Reviews Intel

Powered by **ClearStream** (`clearstream/amazon-reviews-products-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $3.90/1k products ($1.90/1k reviews); every free Apify account includes `$5/mo` free credit).

- **Apify Store:** https://apify.com/clearstream/amazon-reviews-products-api
- **MCP Server:** `npx -y clearstream-mcp`
- **n8n Node:** `n8n-nodes-clearstream`

## Quick Run

```bash
export APIFY_TOKEN="your_apify_token"
python3 scripts/run_actor.py '{"searchQueries": ["wireless earbuds"], "marketplace": "amazon.com", "sortBy": "bestsellers", "maxProductsPerQuery": 10, "enrichProductDetails": true, "extractReviews": true, "maxReviewsPerProduct": 5}'
```

## Valid Input Keys

- `searchQueries` (`array`)
- `marketplace` (`string`)
- `sortBy` (`string`)
- `maxProductsPerQuery` (`integer`)
- `enrichProductDetails` (`boolean`)
- `extractReviews` (`boolean`)
- `maxReviewsPerProduct` (`integer`)
