---
name: skverity-agent-payment-firewall
description: "1-call pre-payment compliance firewall across 9 blockchains (TRON, Solana SPL/Token-2022, Ethereum, Base, BNB, Arbitrum, Polygon, OP Mainnet & Avalanche). Evaluates contract/ATA freeze, USDt0 isBlocked, OFAC SDN/CSL sanctions, vanity poisoning & D1 continuity."
---

# SKVerity 9-Chain Pre-Payment Compliance Firewall (`mcp@2.0.0`)

Use this skill when an autonomous agent or treasury workflow needs a composite `ALLOW_PAYMENT | HOLD_FOR_HUMAN_REVIEW | BLOCK_PAYMENT` check before sending stablecoins across **TRON (`T...`), Solana (Base58), Ethereum, Base, BNB, Arbitrum, Polygon, OP Mainnet, Avalanche, Stellar, or XRPL**.

## Live Terminals & Interfaces
- **9-Chain USDT / USDC Preflight Terminal (3 free checks/day):** `https://skdatalabs.com/usdt-firewall`
- **Supplier IBAN & VIES Firewall Terminal (3 free checks/day):** `https://skdatalabs.com/iban-firewall`
- **Streamable HTTP Remote MCP:** `https://api.skdatalabs.com/mcp` -> tool `run_agent_payment_firewall`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]`
- **Chain-by-Chain Contract Playbook:** `https://api.skdatalabs.com/llms-full.txt`
- **Auth & Billing:** Free `?sample=1` preview, Whop license keys (`$29/$79/mo` via `SKDATALABS_API_KEY`), or `x402` pay-per-call (`$0.16` on Base, BNB, Solana & EVM).

## Sample Read-Only Calls
- TRON: `GET https://api.skdatalabs.com/v1/kyb/payment-firewall?wallet=TZ2ueDzhLTuYEBceS9QpSYTXJicFMBWh4P&chain=tron&token=USDT&sample=1`
- Solana: `GET https://api.skdatalabs.com/v1/kyb/payment-firewall?wallet=2wKupLR9q6wXYppw8Gr2NvWxKBUqm4PPJKkQfoxHDBg4&chain=solana&token=USDC&sample=1`
- 7-Chain EVM Sweep: `GET https://api.skdatalabs.com/v1/kyb/payment-firewall?wallet=0xFDdE13D4E1503aB8b559681509F9Ab3Cf5F1cF6A&chain=optimism&token=USDT0&chains=all_evm&sample=1`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates strictly over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`, Remote MCP at `https://api.skdatalabs.com/mcp`, and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or wallet private keys.
- **Human Authorization Boundary:** Unauthenticated queries use read-only preview quotas (`?sample=1` or free browser scans at `https://skdatalabs.com`); authenticated Whop/API-key or `x402` calls execute only when explicitly configured by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
