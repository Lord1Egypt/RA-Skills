---
name: skverity-tron-wire-preflight
description: "9-chain USDT & USDC freeze, OFAC SDN & vanity address-poisoning preflight across TRON (TRC-20), Solana (SPL/Token-2022), Ethereum, Base, BNB, Arbitrum, Polygon, OP Mainnet & Avalanche. Includes 3 free live checks/day, Whop API keys & Remote MCP."
---

# 9-Chain USDT / USDC Freeze & Address-Poisoning Preflight (`mcp@2.0.0`)

Inspect destination stablecoin wallets across **9 blockchains** in 1 second before signing payouts.

## Live Zero-Login Terminal & Interfaces
- **Free Browser Terminal (3 live checks/day, zero signup):** `https://skdatalabs.com/usdt-firewall`
- **Open-Source Python CLI:** `https://github.com/Stayfinmatch/9-chain-usdt-preflight-guard`
- **Streamable HTTP Remote MCP:** `https://api.skdatalabs.com/mcp` -> tools `preflight_tron_evm_stablecoin_wire` & `detect_address_poisoning_dust`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]`
- **REST Endpoint (`?sample=1` free preview, Whop `$29/$79/mo` key, or `$0.14` x402):**
  `GET https://api.skdatalabs.com/v1/kyb/wire-preflight?wallet=0xFDdE13D4E1503aB8b559681509F9Ab3Cf5F1cF6A&chain=arbitrum&token=USDT0&chains=all_evm&sample=1`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates strictly over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`, Remote MCP at `https://api.skdatalabs.com/mcp`, and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or wallet private keys.
- **Human Authorization Boundary:** Unauthenticated queries use read-only preview quotas (`?sample=1` or free browser scans at `https://skdatalabs.com`); authenticated Whop/API-key or `x402` calls execute only when explicitly configured by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
