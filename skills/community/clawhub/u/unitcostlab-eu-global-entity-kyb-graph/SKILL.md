---
name: unitcostlab-eu-global-entity-kyb-graph
description: "LEI, EU VAT & Corporate Lineage Screening — Check a payee and claimed direct parent against LEIs, VAT holder, UK history, domain and local sanctions data. Read decision.action for the next verification. A name alone cannot confirm identity. Stale or incomplete sanctions data stops the check. ($0.08/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/eu-global-entity-kyb-graph
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: compliance-legal
  pricing_usd: "0.08"
  mcp_url: https://api.unitcostlab.com/mcp/eu-global-entity-kyb-graph
  openapi_url: https://api.unitcostlab.com/openapi/eu-global-entity-kyb-graph.json
---

# LEI, EU VAT & Corporate Lineage Screening

Check a payee and claimed direct parent against LEIs, VAT holder, UK history, domain and local sanctions data. Read decision.action for the next verification. A name alone cannot confirm identity. Stale or incomplete sanctions data stops the check.

- **Audience**: Supplier onboarding and accounts payable teams
- **Domain**: Business identity and compliance
- **Pricing**: 8 credits (`$0.08` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <2s snapshot
- **Live Tool Page**: https://api.unitcostlab.com/tools/eu-global-entity-kyb-graph
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/eu-global-entity-kyb-graph.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-eu-global-entity-kyb-graph": {
      "url": "https://api.unitcostlab.com/mcp/eu-global-entity-kyb-graph",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `eu_global_entity_kyb_graph`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/eu-global-entity-kyb-graph`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/eu-global-entity-kyb-graph" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"payee_name":"Harbor Paper GmbH","lei":"5493001KJTIIGC8Y1R12","gleif_records":[{"lei":"5493001KJTIIGC8Y1R12","legal_name":"Harbor Paper GmbH","status":"ACTIVE","registration_status":"ISSUED","former_names":["Harbor Stationery GmbH"],"parent":{"lei":"549300PARENT00000001","legal_name":"Harbor Office Group AG"}}]}'
```

### Example Input JSON

```json
{
  "payee_name": "Harbor Paper GmbH",
  "lei": "5493001KJTIIGC8Y1R12",
  "gleif_records": [
    {
      "lei": "5493001KJTIIGC8Y1R12",
      "legal_name": "Harbor Paper GmbH",
      "status": "ACTIVE",
      "registration_status": "ISSUED",
      "former_names": [
        "Harbor Stationery GmbH"
      ],
      "parent": {
        "lei": "549300PARENT00000001",
        "legal_name": "Harbor Office Group AG"
      }
    }
  ]
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
