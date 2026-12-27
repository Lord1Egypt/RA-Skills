---
name: unitcostlab-shopify-catalog-diff
description: "Shopify Store Catalog Price, Promo & Stockout Diff API — Diff authorized Shopify snapshots by product and variant ID within one market and currency. Send arrays, Storefront API data.products or a permitted store_domain for one /products.json page. Compare matched prices with items in stock both times. Track price cuts, compare_at_price promotions, stockouts, restocks and renames. Partial pages suppress unconfirmed additions and removals. Set include_compact_snapshot=true to save the snapshot and context. Use diff_saas_pricing for subscriptions or check_promo_price_compliance for discount rules. ($0.05/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/shopify-catalog-diff
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: ecommerce-intel
  pricing_usd: "0.05"
  mcp_url: https://api.unitcostlab.com/mcp/shopify-catalog-diff
  openapi_url: https://api.unitcostlab.com/openapi/shopify-catalog-diff.json
---

# Shopify Store Catalog Price, Promo & Stockout Diff API

Diff authorized Shopify snapshots by product and variant ID within one market and currency. Send arrays, Storefront API data.products or a permitted store_domain for one /products.json page. Compare matched prices with items in stock both times. Track price cuts, compare_at_price promotions, stockouts, restocks and renames. Partial pages suppress unconfirmed additions and removals. Set include_compact_snapshot=true to save the snapshot and context. Use diff_saas_pricing for subscriptions or check_promo_price_compliance for discount rules.

- **Audience**: DTC brands, pricing agents, merchandising analysts & automated store trackers
- **Domain**: E-Commerce Competitive Intelligence & Catalog Monitoring
- **Pricing**: 5 credits (`$0.05` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <25ms snapshot / <3s live /products.json
- **Live Tool Page**: https://api.unitcostlab.com/tools/shopify-catalog-diff
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/shopify-catalog-diff.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-shopify-catalog-diff": {
      "url": "https://api.unitcostlab.com/mcp/shopify-catalog-diff",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `diff_shopify_catalog`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/shopify-catalog-diff`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/shopify-catalog-diff" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"price_change_threshold_pct":1,"baseline_context":{"currency":"USD","market":"US","complete":true},"current_context":{"currency":"USD","market":"US","complete":true},"baseline_products":[{"id":"p-1","handle":"merino-runner-black","title":"Merino Runner — Obsidian Black","vendor":"StrideLab","variants":[{"id":"v-9","title":"US 9","price":"110.00","compare_at_price":null,"available":true},{"id":"v-10","title":"US 10","price":"110.00","compare_at_price":null,"available":true}]},{"id":"p-2","handle":"canvas-slip-sand","title":"Canvas Slip-On — Sand","vendor":"StrideLab","variants":[{"id":"v-s9","title":"US 9","price":"88.00","compare_at_price":null,"available":false}]}],"current_products":[{"id":"p-1","handle":"merino-runner-black","title":"Merino Runner — Obsidian Black","vendor":"StrideLab","variants":[{"id":"v-9","title":"US 9","price":"95.00","compare_at_price":"110.00","available":true},{"id":"v-10","title":"US 10","price":"110.00","compare_at_price":null,"available":false}]},{"id":"p-2","handle":"canvas-slip-sand","title":"Canvas Slip-On — Sand","vendor":"StrideLab","variants":[{"id":"v-s9","title":"US 9","price":"92.00","compare_at_price":null,"available":true}]},{"id":"p-3","handle":"trail-knit-olive","title":"Trail Knit Waterproof — Olive","vendor":"StrideLab","variants":[{"id":"v-t10","title":"US 10","price":"138.00","compare_at_price":null,"available":true}]}]}'
```

### Example Input JSON

```json
{
  "price_change_threshold_pct": 1,
  "baseline_context": {
    "currency": "USD",
    "market": "US",
    "complete": true
  },
  "current_context": {
    "currency": "USD",
    "market": "US",
    "complete": true
  },
  "baseline_products": [
    {
      "id": "p-1",
      "handle": "merino-runner-black",
      "title": "Merino Runner — Obsidian Black",
      "vendor": "StrideLab",
      "variants": [
        {
          "id": "v-9",
          "title": "US 9",
          "price": "110.00",
          "compare_at_price": null,
          "available": true
        },
        {
          "id": "v-10",
          "title": "US 10",
          "price": "110.00",
          "compare_at_price": null,
          "available": true
        }
      ]
    },
    {
      "id": "p-2",
      "handle": "canvas-slip-sand",
      "title": "Canvas Slip-On — Sand",
      "vendor": "StrideLab",
      "variants": [
        {
          "id": "v-s9",
          "title": "US 9",
          "price": "88.00",
          "compare_at_price": null,
          "available": false
        }
      ]
    }
  ],
  "current_products": [
    {
      "id": "p-1",
      "handle": "merino-runner-black",
      "title": "Merino Runner — Obsidian Black",
      "vendor": "StrideLab",
      "variants": [
        {
          "id": "v-9",
          "title": "US 9",
          "price": "95.00",
          "compare_at_price": "110.00",
          "available": true
        },
        {
          "id": "v-10",
          "title": "US 10",
          "price": "110.00",
          "compare_at_price": null,
          "available": false
        }
      ]
    },
    {
      "id": "p-2",
      "handle": "canvas-slip-sand",
      "title": "Canvas Slip-On — Sand",
      "vendor": "StrideLab",
      "variants": [
        {
          "id": "v-s9",
          "title": "US 9",
          "price": "92.00",
          "compare_at_price": null,
          "available": true
        }
      ]
    },
    {
      "id": "p-3",
      "handle": "trail-knit-olive",
      "title": "Trail Knit Waterproof — Olive",
      "vendor": "StrideLab",
      "variants": [
        {
          "id": "v-t10",
          "title": "US 10",
          "price": "138.00",
          "compare_at_price": null,
          "available": true
        }
      ]
    }
  ]
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
