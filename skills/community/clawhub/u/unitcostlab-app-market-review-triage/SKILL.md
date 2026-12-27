---
name: unitcostlab-app-market-review-triage
description: "App release review triage by region and platform — Triage release-specific reviews, optionally verify iOS versions with Apple, or check a rollout with App Store Connect exports and concurrent crashed-session counts. Reviews alone never authorize expansion. ($0.05/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/app-market-review-triage
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: devops-software
  pricing_usd: "0.05"
  mcp_url: https://api.unitcostlab.com/mcp/app-market-review-triage
  openapi_url: https://api.unitcostlab.com/openapi/app-market-review-triage.json
---

# App release review triage by region and platform

Triage release-specific reviews, optionally verify iOS versions with Apple, or check a rollout with App Store Connect exports and concurrent crashed-session counts. Reviews alone never authorize expansion.

- **Audience**: Mobile QA and app store teams
- **Domain**: Mobile releases
- **Pricing**: 5 credits (`$0.05` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <2s snapshot
- **Live Tool Page**: https://api.unitcostlab.com/tools/app-market-review-triage
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/app-market-review-triage.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-app-market-review-triage": {
      "url": "https://api.unitcostlab.com/mcp/app-market-review-triage",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `app_market_review_triage`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/app-market-review-triage`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/app-market-review-triage" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"app_id":"design-notes","stores":[{"platform":"ios","version":"3.2","country":"US","release_id":"R7","features":["sync","offline"],"reviews":[{"id":"us-0","version":"3.2","rating":5,"body":"Works"},{"id":"us-1","version":"3.2","rating":4,"body":"Works"},{"id":"us-2","version":"3.2","rating":3,"body":"Works"},{"id":"us-3","version":"3.2","rating":1,"body":"Sync crash"},{"id":"us-4","version":"3.2","rating":5,"body":"Works"}]},{"platform":"ios","version":"3.2","country":"JP","release_id":"R7","features":["sync","offline"],"reviews":[{"id":"jp-0","version":"3.2","rating":2,"body":"Sync"},{"id":"jp-1","version":"3.2","rating":2,"body":"Sync"},{"id":"jp-2","version":"3.2","rating":2,"body":"Sync"},{"id":"jp-3","version":"3.2","rating":5,"body":"Sync"},{"id":"jp-4","version":"3.2","rating":5,"body":"Sync"}]}],"min_reviews":5}'
```

### Example Input JSON

```json
{
  "app_id": "design-notes",
  "stores": [
    {
      "platform": "ios",
      "version": "3.2",
      "country": "US",
      "release_id": "R7",
      "features": [
        "sync",
        "offline"
      ],
      "reviews": [
        {
          "id": "us-0",
          "version": "3.2",
          "rating": 5,
          "body": "Works"
        },
        {
          "id": "us-1",
          "version": "3.2",
          "rating": 4,
          "body": "Works"
        },
        {
          "id": "us-2",
          "version": "3.2",
          "rating": 3,
          "body": "Works"
        },
        {
          "id": "us-3",
          "version": "3.2",
          "rating": 1,
          "body": "Sync crash"
        },
        {
          "id": "us-4",
          "version": "3.2",
          "rating": 5,
          "body": "Works"
        }
      ]
    },
    {
      "platform": "ios",
      "version": "3.2",
      "country": "JP",
      "release_id": "R7",
      "features": [
        "sync",
        "offline"
      ],
      "reviews": [
        {
          "id": "jp-0",
          "version": "3.2",
          "rating": 2,
          "body": "Sync"
        },
        {
          "id": "jp-1",
          "version": "3.2",
          "rating": 2,
          "body": "Sync"
        },
        {
          "id": "jp-2",
          "version": "3.2",
          "rating": 2,
          "body": "Sync"
        },
        {
          "id": "jp-3",
          "version": "3.2",
          "rating": 5,
          "body": "Sync"
        },
        {
          "id": "jp-4",
          "version": "3.2",
          "rating": 5,
          "body": "Sync"
        }
      ]
    }
  ],
  "min_reviews": 5
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
