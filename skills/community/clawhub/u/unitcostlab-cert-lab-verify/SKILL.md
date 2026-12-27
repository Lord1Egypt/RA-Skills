---
name: unitcostlab-cert-lab-verify
description: "UL, FCC, FDA 510(k)/UDI & CPSC Lab Certificate Verifier — Verify supplier safety certificates and test lab credentials before purchasing electronics, medical devices, batteries, or children’s products. Use when auditing UL component-vs-end-product scope (e.g., UL 1642 cell vs. UL 2056 power bank), FCC grants/SDoC and FCC Covered List labs, live openFDA registration/510(k)/De Novo/PMA/UDI/recalls, CPSC accredited lab clauses, or holder-vs-manufacturer mismatches. Returns risk level, scope conflicts, and official verification checklists. For pre-publish product/listing rules and CPSC eFiling dates, use check_us_product_compliance. UL/FCC/BK require manual portal confirmation; records alone do not authenticate PDFs. ($0.24/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/cert-lab-verify
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: trade-sourcing
  pricing_usd: "0.24"
  mcp_url: https://api.unitcostlab.com/mcp/cert-lab-verify
  openapi_url: https://api.unitcostlab.com/openapi/cert-lab-verify.json
---

# UL, FCC, FDA 510(k)/UDI & CPSC Lab Certificate Verifier

Verify supplier safety certificates and test lab credentials before purchasing electronics, medical devices, batteries, or children’s products. Use when auditing UL component-vs-end-product scope (e.g., UL 1642 cell vs. UL 2056 power bank), FCC grants/SDoC and FCC Covered List labs, live openFDA registration/510(k)/De Novo/PMA/UDI/recalls, CPSC accredited lab clauses, or holder-vs-manufacturer mismatches. Returns risk level, scope conflicts, and official verification checklists. For pre-publish product/listing rules and CPSC eFiling dates, use check_us_product_compliance. UL/FCC/BK require manual portal confirmation; records alone do not authenticate PDFs.

- **Audience**: Marketplace gatekeepers, hardware importers & QA auditors
- **Domain**: Quality Assurance & Lab Forensics
- **Pricing**: 24 credits (`$0.24` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <50ms local / <1.5s live openFDA
- **Live Tool Page**: https://api.unitcostlab.com/tools/cert-lab-verify
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/cert-lab-verify.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-cert-lab-verify": {
      "url": "https://api.unitcostlab.com/mcp/cert-lab-verify",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `verify_product_cert_and_lab`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/cert-lab-verify`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/cert-lab-verify" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"product_type":"10000mAh portable lithium power bank with Bluetooth tracker","product_scope":"end_product","has_wireless_rf":true,"claim_type":"certification_mark_listing","fcc_authorization_type":"fcc_sdoc","ul_standard":"UL 1642","lab_name":"Shenzhen Huatongwei Testing Lab","lab_country":"CN","lab_accreditations":["CNAS"],"certificate_holder_name":"Dongguan Xinyuan Energy Co., Ltd.","listing_manufacturer_name":"ApexVolt USA Brand LLC","target_marketplace":"amazon_us","include_live_fda_lookup":false}'
```

### Example Input JSON

```json
{
  "product_type": "10000mAh portable lithium power bank with Bluetooth tracker",
  "product_scope": "end_product",
  "has_wireless_rf": true,
  "claim_type": "certification_mark_listing",
  "fcc_authorization_type": "fcc_sdoc",
  "ul_standard": "UL 1642",
  "lab_name": "Shenzhen Huatongwei Testing Lab",
  "lab_country": "CN",
  "lab_accreditations": [
    "CNAS"
  ],
  "certificate_holder_name": "Dongguan Xinyuan Energy Co., Ltd.",
  "listing_manufacturer_name": "ApexVolt USA Brand LLC",
  "target_marketplace": "amazon_us",
  "include_live_fda_lookup": false
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
