---
name: unitcostlab-entity-domain-consistency
description: "B2B Vendor Payee, Email Domain, RDAP Age & Sanctions Check — Screen B2B vendor claims and changed payment instructions before a wire. Compare the company, payee, sender, Reply-To domain and website to verified records. Check for business email compromise (BEC), lookalikes, RDAP age, MX/SPF/DMARC issues and possible DHS UFLPA or OFAC SDN matches. Read payment_review.action and evidence gaps. Set require_live_evidence=true to reject incomplete public checks. Use audit_china_supplier for USCC and BIS screening. Never send account numbers. No payment authorization. ($0.08/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/entity-domain-consistency
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: ecommerce-intel
  pricing_usd: "0.08"
  mcp_url: https://api.unitcostlab.com/mcp/entity-domain-consistency
  openapi_url: https://api.unitcostlab.com/openapi/entity-domain-consistency.json
---

# B2B Vendor Payee, Email Domain, RDAP Age & Sanctions Check

Screen B2B vendor claims and changed payment instructions before a wire. Compare the company, payee, sender, Reply-To domain and website to verified records. Check for business email compromise (BEC), lookalikes, RDAP age, MX/SPF/DMARC issues and possible DHS UFLPA or OFAC SDN matches. Read payment_review.action and evidence gaps. Set require_live_evidence=true to reject incomplete public checks. Use audit_china_supplier for USCC and BIS screening. Never send account numbers. No payment authorization.

- **Audience**: B2B buyers, marketplace trust & safety teams, procurement & compliance agents
- **Domain**: Counterparty & Vendor Risk Verification
- **Pricing**: 8 credits (`$0.08` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <50ms local / <4s live RDAP+DNS
- **Live Tool Page**: https://api.unitcostlab.com/tools/entity-domain-consistency
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/entity-domain-consistency.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-entity-domain-consistency": {
      "url": "https://api.unitcostlab.com/mcp/entity-domain-consistency",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `check_entity_domain_consistency`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/entity-domain-consistency`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/entity-domain-consistency" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"claimed_entity_name":"Shenzhen BrightCore Precision Co., Ltd.","website_domain":"brightcore-precision.com","contact_email":"sales.brightcore@gmail.com","payee_or_beneficiary_name":"Hong Kong Apex Universal Trading Limited","claimed_country":"CN","claimed_founded_year":2009,"include_live_checks":false,"include_website_probe":false}'
```

### Example Input JSON

```json
{
  "claimed_entity_name": "Shenzhen BrightCore Precision Co., Ltd.",
  "website_domain": "brightcore-precision.com",
  "contact_email": "sales.brightcore@gmail.com",
  "payee_or_beneficiary_name": "Hong Kong Apex Universal Trading Limited",
  "claimed_country": "CN",
  "claimed_founded_year": 2009,
  "include_live_checks": false,
  "include_website_probe": false
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
