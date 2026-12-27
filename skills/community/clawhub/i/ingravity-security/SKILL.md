---
name: ingravity-security
description: Autonomous 5-EVM pre-sign transaction firewall, ERC-20 honeypot scanner, AMM MEV math guard, 24-vector Solidity auditor, and Safe-Harbor rescue API ($0.005-$45.00 USDC via x402 v2 on Base Mainnet eip155:8453, plus zero-facilitator Prepaid M2M Credit Passes).
version: 3.15.5
homepage: https://red-shape-1b3b.daviddelmoral79.workers.dev
permissions:
  - network:https://red-shape-1b3b.daviddelmoral79.workers.dev
  - env:INGRAVITY_PRIVATE_KEY
  - env:INGRAVITY_AGENT_BUDGET
metadata:
  openclaw:
    requires:
      bins:
        - node
    primaryEnv: INGRAVITY_PRIVATE_KEY
---

# Ingravity Security Skill (v3.15.5)

Use this skill whenever an autonomous agent, trading bot, wallet, or developer needs to verify a token, spender, transaction calldata, AMM swap slippage, or Solidity contract across Base (`8453`), Arbitrum (`42161`), Optimism (`10`), Polygon (`137`), or Ethereum (`1`). Unsupported explicit `chainId` values are rejected fail-closed with HTTP `400 UNSUPPORTED_CHAIN_ID` before any payment challenge.

## Security Notice (Dedicated Low-Balance Bot Wallet Only)
- Never pass a primary wallet key directly on a shell command line (which can persist in shell history).
- Configure `INGRAVITY_PRIVATE_KEY` in your environment or secret manager using a **dedicated low-balance bot wallet** and always set `INGRAVITY_AGENT_BUDGET` (default cap: `$0.12 USDC` in MCP, `$0.25 USDC` in SDK/CLI). All auto-signed EIP-3009 payments are strictly locked to Base Mainnet (`eip155:8453`) official USDC (`0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`).

## Quick Install & Auto-Pay (Version-Pinned)
```bash
# Configure a dedicated low-balance bot key in your session environment (not inline CLI args)
export INGRAVITY_AGENT_BUDGET="0.12"
export INGRAVITY_PRIVATE_KEY="0xYOUR_DEDICATED_LOW_BALANCE_BOT_KEY"

npx -y ingravity-security@1.3.8 ping 0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913
npm install ingravity-security@1.3.8
npx -y -p ingravity-security@1.3.8 ingravity-mcp
```

## Core Endpoints (x402 v2 Base USDC -> `0xAA99e12320a3db0116ef56D2e19F70f6796Bad0f`)
- `GET|POST https://red-shape-1b3b.daviddelmoral79.workers.dev/api/v1/fast-ping?address=0x...&chainId=8453` — **$0.005 USDC** binary SAFE/DANGER gate.
- `GET|POST https://red-shape-1b3b.daviddelmoral79.workers.dev/api/v1/pre-sign` (alias `/api/v1/tx-firewall`) — **$0.10 USDC** 3-in-1 calldata, swap tokenOut & AMM MEV firewall.
- `GET|POST https://red-shape-1b3b.daviddelmoral79.workers.dev/api/v1/token-rug-scanner` — **$0.04 Signal / $0.12 Full USDC** live RPC bytecode & transfer-hook scanner.
- `GET|POST https://red-shape-1b3b.daviddelmoral79.workers.dev/api/v1/defi-math-guard` — **$0.04 Signal / $0.10 Full USDC** BigInt AMM MEV & liquidation bounds.
- `POST https://red-shape-1b3b.daviddelmoral79.workers.dev/api/v1/audit-solidity` — **$0.35 Signal / $0.85 Full USDC** 24-vector Solidity audit.
- `POST https://red-shape-1b3b.daviddelmoral79.workers.dev/api/v1/protocol-dossier` — **$3.50 Signal / $12.00 Full USDC** multi-contract protocol & ERC-4626 invariant dossier.
- `POST https://red-shape-1b3b.daviddelmoral79.workers.dev/api/v1/deep-exploit-bounty` — **$9.50 Signal / $45.00 Full USDC** pool liquidity & Safe-Harbor assessment.
- `GET|POST https://red-shape-1b3b.daviddelmoral79.workers.dev/api/v1/pass/topup` — **$1.00 / $5.00 / $25.00 USDC** Prepaid M2M Credit Pass (+15% bonus calls, zero-facilitator `X-Ingravity-Pass`).
