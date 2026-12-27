---
name: unitcostlab-citation-freshness-check
description: "RAG & Web Citation Link-Rot, Quote & Number Drift Verifier — Prioritize repairs for 1–10 RAG, report or documentation citations. Check public URLs or snapshots for broken destinations, blocked access, changed titles, quotes, exact figures and deprecation notices. Use expected_figures to bind amounts or rates to a nearby label. Optional include_doi_checks compares Crossref and Europe PMC signals for the exact DOI. Returns decision.priority_order and a per-item action. Matching a page does not establish that a claim is true. Set include_live_fetch=false for offline checks. ($0.05/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/citation-freshness-check
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: devops-software
  pricing_usd: "0.05"
  mcp_url: https://api.unitcostlab.com/mcp/citation-freshness-check
  openapi_url: https://api.unitcostlab.com/openapi/citation-freshness-check.json
---

# RAG & Web Citation Link-Rot, Quote & Number Drift Verifier

Prioritize repairs for 1–10 RAG, report or documentation citations. Check public URLs or snapshots for broken destinations, blocked access, changed titles, quotes, exact figures and deprecation notices. Use expected_figures to bind amounts or rates to a nearby label. Optional include_doi_checks compares Crossref and Europe PMC signals for the exact DOI. Returns decision.priority_order and a per-item action. Matching a page does not establish that a claim is true. Set include_live_fetch=false for offline checks.

- **Audience**: AI research agents, RAG knowledge-base maintainers, editorial & compliance teams
- **Domain**: RAG Knowledge Ops & Fact Verification
- **Pricing**: 5 credits (`$0.05` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <25ms offline / <5s bounded parallel live fetch
- **Live Tool Page**: https://api.unitcostlab.com/tools/citation-freshness-check
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/citation-freshness-check.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-citation-freshness-check": {
      "url": "https://api.unitcostlab.com/mcp/citation-freshness-check",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `check_citation_freshness`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/citation-freshness-check`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/citation-freshness-check" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"include_live_fetch":false,"citations":[{"id":"cit-cpsc-rule","url":"https://docs.example.org/cpsc-efiling-2026","claimed_title":"CPSC eFiling 2026 Timeline","expected_quote":"mandatory eFiling starts July 8, 2026","expected_numbers":["2026","July 8"],"current_http_status":200,"current_html":"<html><head><title>CPSC eFiling 2026 Timeline</title><link rel=\"canonical\" href=\"https://docs.example.org/cpsc-efiling-2026\"></head><body><p>Under the final rule, mandatory eFiling starts July 8, 2026 for standard imports.</p></body></html>"},{"id":"cit-vendor-price","url":"https://vendor.example.com/pricing","claimed_title":"Starter Plan Pricing","expected_quote":"Starter plan is $29 per month","expected_numbers":["$29"],"expected_figures":[{"context":"Starter plan","value":"$29"}],"current_http_status":200,"current_html":"<html><head><title>Updated 2026 Enterprise Plans</title></head><body><p>Notice: Legacy Starter tier deprecated. Starter plan is now $49 per seat.</p></body></html>"},{"id":"cit-old-spec","url":"https://spec.example.net/v1-archive","claimed_title":"v1 Specification","current_http_status":404}]}'
```

### Example Input JSON

```json
{
  "include_live_fetch": false,
  "citations": [
    {
      "id": "cit-cpsc-rule",
      "url": "https://docs.example.org/cpsc-efiling-2026",
      "claimed_title": "CPSC eFiling 2026 Timeline",
      "expected_quote": "mandatory eFiling starts July 8, 2026",
      "expected_numbers": [
        "2026",
        "July 8"
      ],
      "current_http_status": 200,
      "current_html": "<html><head><title>CPSC eFiling 2026 Timeline</title><link rel=\"canonical\" href=\"https://docs.example.org/cpsc-efiling-2026\"></head><body><p>Under the final rule, mandatory eFiling starts July 8, 2026 for standard imports.</p></body></html>"
    },
    {
      "id": "cit-vendor-price",
      "url": "https://vendor.example.com/pricing",
      "claimed_title": "Starter Plan Pricing",
      "expected_quote": "Starter plan is $29 per month",
      "expected_numbers": [
        "$29"
      ],
      "expected_figures": [
        {
          "context": "Starter plan",
          "value": "$29"
        }
      ],
      "current_http_status": 200,
      "current_html": "<html><head><title>Updated 2026 Enterprise Plans</title></head><body><p>Notice: Legacy Starter tier deprecated. Starter plan is now $49 per seat.</p></body></html>"
    },
    {
      "id": "cit-old-spec",
      "url": "https://spec.example.net/v1-archive",
      "claimed_title": "v1 Specification",
      "current_http_status": 404
    }
  ]
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
