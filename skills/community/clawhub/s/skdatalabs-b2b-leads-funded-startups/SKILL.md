---
name: skdatalabs-b2b-leads-funded-startups
description: "US Daily B2B Buying-Triggers Vault & 40+ Official Registries: freshly funded SEC Form D startups, USAspending federal contract winners, 50-state USDOT FMCSA trucking fleets & CMS NPI healthcare clinics. Includes 3 free scans/day, CSV exports, Whop keys & MCP."
---

# US Daily B2B Buying-Triggers Vault & Official Registries (`mcp@2.0.0`)

Pull freshly funded US startups, federal contract winners, active trucking fleets, and healthcare clinics directly from official public registries across all 50 US states + DC.

## Live Zero-Login Terminal & Product Suite
- **US B2B Buying-Triggers Vault (3 free scans/day):** `https://skdatalabs.com/vault` (Whop `$49/mo` 2,500 batches or `$79` one-time 1,500-batch kit)
- **Open-Source Python CLI:** `https://github.com/Stayfinmatch/us-b2b-triggers-vault-cli`
- **Streamable HTTP Remote MCP:** `https://api.skdatalabs.com/mcp`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]`
- **Key Endpoints:** `/v1/sec/form-d-daily`, `/v1/b2b/federal-award-winners`, `/v1/kyb/usdot-carrier`, `/v1/kyb/us-healthcare-npi`, `/v1/b2b/leads`, `/v1/b2b/sample-leads`

## Companion Standalone Terminals
- **SKArbitra Quant Pro (Polymarket vs Kalshi & L2 Slippage):** `https://skdatalabs.com/arbitrage`
- **9-Chain USDT / USDC Preflight:** `https://skdatalabs.com/usdt-firewall`
- **Supplier Invoice IBAN & VIES Firewall:** `https://skdatalabs.com/iban-firewall`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates strictly over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`, Remote MCP at `https://api.skdatalabs.com/mcp`, and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or wallet private keys.
- **Human Authorization Boundary:** Unauthenticated queries use read-only preview quotas (`?sample=1` or free browser scans at `https://skdatalabs.com`); authenticated Whop/API-key or `x402` calls execute only when explicitly configured by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
