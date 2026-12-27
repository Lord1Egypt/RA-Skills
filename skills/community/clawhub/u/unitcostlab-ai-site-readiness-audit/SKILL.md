---
name: unitcostlab-ai-site-readiness-audit
description: "AI crawler and structured data readiness — Audit root access and gate one HTTPS publication path across redirects, robots, headers, canonical, sitemap and optional rendered HTML. No indexing guarantee. ($0.05/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/ai-site-readiness-audit
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: devops-software
  pricing_usd: "0.05"
  mcp_url: https://api.unitcostlab.com/mcp/ai-site-readiness-audit
  openapi_url: https://api.unitcostlab.com/openapi/ai-site-readiness-audit.json
---

# AI crawler and structured data readiness

Audit root access and gate one HTTPS publication path across redirects, robots, headers, canonical, sitemap and optional rendered HTML. No indexing guarantee.

- **Audience**: Web publishers and SEO teams
- **Domain**: Public website publishing
- **Pricing**: 5 credits (`$0.05` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <2s snapshot
- **Live Tool Page**: https://api.unitcostlab.com/tools/ai-site-readiness-audit
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/ai-site-readiness-audit.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-ai-site-readiness-audit": {
      "url": "https://api.unitcostlab.com/mcp/ai-site-readiness-audit",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `ai_site_readiness_audit`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/ai-site-readiness-audit`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/ai-site-readiness-audit" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"domain":"example.com","snapshot":{"dns_public":true,"rdap":"OK","robots":{"status":200,"body":"User-agent: GPTBot\nDisallow: /\nUser-agent: *\nAllow: /"},"llms":{"status":200,"body":"# Example\n## Docs\n- [Help](https://example.com/help)"},"home":{"status":200,"body":"<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"Organization\"}</script>"},"sitemap":{"status":404,"body":""}}}'
```

### Example Input JSON

```json
{
  "domain": "example.com",
  "snapshot": {
    "dns_public": true,
    "rdap": "OK",
    "robots": {
      "status": 200,
      "body": "User-agent: GPTBot\nDisallow: /\nUser-agent: *\nAllow: /"
    },
    "llms": {
      "status": 200,
      "body": "# Example\n## Docs\n- [Help](https://example.com/help)"
    },
    "home": {
      "status": 200,
      "body": "<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"Organization\"}</script>"
    },
    "sitemap": {
      "status": 404,
      "body": ""
    }
  }
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
