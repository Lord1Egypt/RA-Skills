---
name: unitcostlab-china-supplier-audit
description: "China & HK Supplier Due Diligence, USCC, UFLPA & OFAC Screener — Screen China and Hong Kong factories or trading companies before paying a deposit or issuing a PO. Use when validating an 18-digit GB 32100 USCC checksum, checking factory vs. trading-company scope, screening seller/payee/exporter/factory/owners against DHS UFLPA, OFAC SDN, BIS Entity List, and non-SDN CMIC, checking 50% ownership risk, detecting R13 proxy-export gaps, or verifying GLEIF legal names. Returns risk verdict, sanctions breakdown, and verification gaps. For global non-China vendor email/domain RDAP age or changed wire-payee checks, use check_entity_domain_consistency. Screening only; not legal clearance. ($0.24/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/china-supplier-audit
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: trade-sourcing
  pricing_usd: "0.24"
  mcp_url: https://api.unitcostlab.com/mcp/china-supplier-audit
  openapi_url: https://api.unitcostlab.com/openapi/china-supplier-audit.json
---

# China & HK Supplier Due Diligence, USCC, UFLPA & OFAC Screener

Screen China and Hong Kong factories or trading companies before paying a deposit or issuing a PO. Use when validating an 18-digit GB 32100 USCC checksum, checking factory vs. trading-company scope, screening seller/payee/exporter/factory/owners against DHS UFLPA, OFAC SDN, BIS Entity List, and non-SDN CMIC, checking 50% ownership risk, detecting R13 proxy-export gaps, or verifying GLEIF legal names. Returns risk verdict, sanctions breakdown, and verification gaps. For global non-China vendor email/domain RDAP age or changed wire-payee checks, use check_entity_domain_consistency. Screening only; not legal clearance.

- **Audience**: Procurement agents, risk officers & B2B sourcing platforms
- **Domain**: Supply-Chain Due Diligence
- **Pricing**: 24 credits (`$0.24` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <50ms local / 4s GLEIF timeout
- **Live Tool Page**: https://api.unitcostlab.com/tools/china-supplier-audit
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/china-supplier-audit.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-china-supplier-audit": {
      "url": "https://api.unitcostlab.com/mcp/china-supplier-audit",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `audit_china_supplier`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/china-supplier-audit`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/china-supplier-audit" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"supplier_name":"东莞市华创精密模塑制造有限公司","supplier_name_en":"Dongguan Huachuang Precision Molding Manufacturing Co., Ltd.","uscc":"91441900MA51ABCD10","city_or_address":"Dongguan, Guangdong","business_scope":"塑料制品生产、注塑加工、开模、玩具及包装组装、ISO9001","product_category":"molding","claimed_certifications":["ISO 9001","BSCI"],"claimed_direct_us_exports":false,"provided_bol_count":0}'
```

### Example Input JSON

```json
{
  "supplier_name": "东莞市华创精密模塑制造有限公司",
  "supplier_name_en": "Dongguan Huachuang Precision Molding Manufacturing Co., Ltd.",
  "uscc": "91441900MA51ABCD10",
  "city_or_address": "Dongguan, Guangdong",
  "business_scope": "塑料制品生产、注塑加工、开模、玩具及包装组装、ISO9001",
  "product_category": "molding",
  "claimed_certifications": [
    "ISO 9001",
    "BSCI"
  ],
  "claimed_direct_us_exports": false,
  "provided_bol_count": 0
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
