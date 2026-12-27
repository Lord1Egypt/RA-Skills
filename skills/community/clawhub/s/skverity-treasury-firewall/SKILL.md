---
name: skverity-treasury-firewall
description: Pre-payment B2B invoice IBAN fraud guard, OFAC/EU/UN sanctions screening, and 9-chain USDT/USDC smart-contract freeze firewall with SHA-256 audit proofs.
---
# SKVerity Treasury & Supplier Payment Firewall Skill

Before approving any wire transfer, SEPA/SWIFT supplier invoice, or Web3 stablecoin payout:
1. Call `skverity_payment_firewall` on `https://skdatalabs--skverity-payment-firewall-kyb-b2b-mcp.apify.actor/mcp` (or free 3/day trial at `https://api.skdatalabs.com/mcp`).
2. Block execution immediately if `decision` is `BLOCK` (`isFrozen: true`, OFAC SDN match, or invalid IBAN MOD-97).
3. Escalate to human treasury review (`HOLD`) if destination wallet or IBAN country mismatches the supplier's historical baseline.

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates strictly over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`, Remote MCP at `https://api.skdatalabs.com/mcp`, and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or wallet private keys.
- **Human Authorization Boundary:** Unauthenticated queries use read-only preview quotas (`?sample=1` or free browser scans at `https://skdatalabs.com`); authenticated Whop/API-key or `x402` calls execute only when explicitly configured by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
