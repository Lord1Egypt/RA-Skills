---
name: skdatalabs-supplier-invoice-iban-risk
description: "Validate supplier invoices and vendor bank accounts before wire payment using ISO 13616 IBAN MOD-97 checksums, EU 27-country VIES VAT, GLEIF Global LEI, France INSEE, 26,340+ US OFAC SDN sanctions, and cross-border IBAN vs supplier domicile mismatch detection."
---

# Supplier Invoice & IBAN Bank Account Risk Gate (`SKVerity v2.6.1`)

Use in **Accounts Payable (AP), Procurement, Vendor Onboarding, and Autonomous Treasury Agents** before releasing any wire transfer or USDC payment.

- **Remote MCP (`0` keys):** `https://sk-global-kyb-b2b-x402.injured187.workers.dev/mcp` -> tool `check_supplier_invoice_risk`
- **Local Stdio MCP:** `npx -y skdatalabs-b2b-mcp`
- **x402 Base Mainnet USDC (`$0.05`):** `GET https://sk-global-kyb-b2b-x402.injured187.workers.dev/v1/kyb/invoice-risk?query=Danone&country=FR&iban=FR7630006000011234567890189`
- **Deterministic Verdicts:** `PASS` (`APPROVE_INVOICE_PAYMENT`), `REVIEW` (`MANUAL_AP_VERIFICATION_REQUIRED` on IBAN country mismatch or inactive VAT), `BLOCK` (`HOLD_PAYMENT_IMMEDIATELY` on invalid IBAN MOD-97 checksum or OFAC hit).
