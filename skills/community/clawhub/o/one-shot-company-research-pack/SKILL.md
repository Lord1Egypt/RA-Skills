---
name: one-shot-company-research-pack
description: "Retrieve a consolidated 5-source corporate due diligence brief in one read-only call (GLEIF Level-2 ownership tree, EU VIES VAT / France INSEE, US SEC EDGAR & Form D filings, US SOS registrations, USAspending federal awards, and OFAC/CSL screening)."
---

# One-Shot Parallel Company Research & KYB Dossier (`SKVerity v3.7.2`)

Aggregates 5 official corporate, tax, procurement, and sanctions registries in parallel into a single structured JSON report with SHA-256 provenance.

## Supported Interfaces
- **Remote HTTP MCP:** `https://api.skdatalabs.com/mcp` -> tool `get_company_research_pack`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]`
- **REST Endpoint (`$0.16` x402 / 1 API credit; `?sample=1` free preview):**
  `GET https://api.skdatalabs.com/v1/research/company-pack?query=Danone&country=FR&sample=1`

## Output Sections
- `executiveSummary`: `overallComplianceVerdict` (`CLEAR | REVIEW | BLOCK`), `kybTrustScore` (`0-100`), `matchedOfficialSources[]`.
- `corporateKybDossier`: GLEIF LEI, EU VIES VAT, France INSEE directors, US SEC EDGAR filings.
- `sanctionsAndOwnershipTree`: Direct & Ultimate Parent entities + 26,342-record OFAC/CSL screening.
- `usStateRegistrations`, `secFormDFundingFilings`, `usFederalContractAwards`, and `_provenance`.

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
