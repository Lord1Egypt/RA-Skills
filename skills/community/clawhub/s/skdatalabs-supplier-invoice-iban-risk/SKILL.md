---
name: skdatalabs-supplier-invoice-iban-risk
description: "Supplier invoice fraud, IBAN swap & vendor KYB verification (SKVerity v3.9.0). Validates ISO-13616 IBAN MOD-97, EU 27-state VIES VAT, Global GLEIF LEI Level-2 parents, France INSEE, SEC EDGAR & 26,342+ OFAC/CSL records alongside 9-chain crypto supplier continuity."
---

# SKVerity Supplier Invoice IBAN, EU VAT & Vendor KYB Gatekeeper (`v3.9.0`)

Verify supplier invoices and review vendor bank IBAN or 9-chain crypto wallet continuity before user-approved SEPA, SWIFT, ACH, or stablecoin payouts.

## Supported Interfaces
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@1.9.0"]`
- **Invoice Risk Endpoint (`$0.06` x402 / 1 API credit; `?sample=1` free preview):** `GET https://api.skdatalabs.com/v1/kyb/invoice-risk?iban=DE89370400440532013000&query=Vendor&sample=1`
- **Apify Batch Invoice Actor #46 (`v1.2`):** `https://apify.com/skdatalabs/supplier-invoice-iban-vendor-kyb`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json` and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.
