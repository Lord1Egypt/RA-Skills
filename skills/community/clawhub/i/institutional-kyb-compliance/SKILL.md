---
name: institutional-kyb-compliance
description: "Corporate KYB and sanctions verification across 26,342+ OFAC SDN & Trade.gov CSL entries, GLEIF Level-2 Parent ownership trees (OFAC 50% Rule), EU 27-state VIES VAT, French INSEE, US Secretary of State, USDOT FMCSA, and CMS NPPES Healthcare NPI (SKVerity v3.7.2)."
---

# SKVerity Global KYB & Sanctions Compliance Suite (`v3.7.2`)

Provides read-only corporate verification and sanctions screening attested by Base ERC-8004 Registered Service `#1234430`.

## Supported Interfaces
- **Remote HTTP MCP (`36` tools):** `https://api.skdatalabs.com/mcp`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]`

## Reference Endpoints (`https://api.skdatalabs.com`, add `?sample=1` for `$0.00` preview)
- `GET /v1/kyb/sanctions-check` (`$0.01`) — Fast OFAC SDN + Trade.gov CSL entity & crypto wallet check
- `GET /v1/kyb/verify` (`$0.04`) — Quick corporate lookup across EU VIES VAT, France INSEE, GLEIF LEI & SEC EDGAR
- `GET /v1/kyb/us-healthcare-npi` (`$0.05`) — 7M+ US CMS NPPES Clinics & Doctors + HHS OIG screening
- `GET /v1/kyb/us-new-businesses` (`$0.05`) — 15M+ US Multi-State Secretary of State corporate filings
- `GET /v1/kyb/usdot-carrier` (`$0.05`) — 4.54M USDOT FMCSA Motor Carrier & Freight Broker authority check
- `GET /v1/kyb/gatekeeper` (`$0.06`) — OFAC/CSL + GLEIF Level-2 Direct & Ultimate Parent ownership tree (`CLEAR | REVIEW | BLOCK`)
- `GET /v1/kyb/invoice-risk` (`$0.06`) — ISO-13616 IBAN `MOD-97` + VIES/GLEIF domicile match + OFAC check
- `GET /v1/kyb/wire-preflight` (`$0.14`) & `GET /v1/kyb/payment-firewall` (`$0.16`) — Stablecoin & supplier payout preflight
- `GET /v1/research/company-pack` (`$0.16`) & `GET /v1/kyb/full-report` (`$0.20`) — Multi-registry due diligence dossier

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
