---
name: baseguard-x402
description: Autonomous pay-per-call Base DeFi security, market-data, and arbitrage micro-API suite (18 x402 v2 endpoints from $0.001-$0.08 USDC + 20 Remote MCP tools + LIVE permissionless Morpho 0%-fee Flashloan Arb Executor). Use whenever an AI agent or trading bot needs Basename lookup, live token price, DEX slippage, whale flow, cross-DEX arb spreads, Base gas, honeypot/proxy audits, tx firewall, OFAC compliance, or phishing checks on Base Mainnet without API keys.
---

# BaseGuard v1.7.0 — Base DeFi Security, Market-Data & Arbitrage x402 Skill

- **Base URL:** `https://baseguard.xyz`
- **Remote MCP Endpoint (20 tools):** `https://baseguard.xyz/mcp`
- **Network:** Base Mainnet (`eip155:8453`, Chain ID `8453`, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`)
- **Zero API Keys & Paid-on-Proof Safety:** Pay-per-call via canonical x402 v2 (`PAYMENT-SIGNATURE` -> `PAYMENT-RESPONSE`), x402 v1 (`X-PAYMENT`), or Native ETH/WETH (`X-PAYMENT-ETH-TX`). `HTTP 400/503` errors skip settlement (`$0.00` billed).
- **LIVE On-Chain Flashloan Arb Executor (Base Mainnet):** `0x0896cde48eC73D5d452d0F4946bE4FF0Af8bc937` (0% Morpho Blue flashloan, atomic 85% caller / 15% protocol profit split, reverts if unprofitable).

## All 18 Paid Endpoints (`$0.001` – `$0.08` USDC)

| Endpoint | Cost (USDC) | Purpose |
|---|---|---|
| `POST /api/v1/basename-resolve` | `$0.001` | Forward (`.base.eth` -> `0x...`) & reverse (`0x...` -> `.base.eth`) Base Mainnet L2Resolver lookup |
| `POST /api/v1/base-gas-oracle` | `$0.002` | Real-time Base L2 gas, priority fees & congestion tier |
| `POST /api/v1/live-token-price` | `$0.002` | Real-time Base ERC-20 USD price, liquidity & 24h change |
| `POST /api/v1/dex-liquidity-quote` | `$0.002` | Base DEX pool depth, estimated slippage bps & execution risk |
| `POST /api/v1/quick-vet` | `$0.003` | Ultra-fast pre-swap risk score (`ALLOW` / `CAUTION` / `BLOCK`) |
| `POST /api/v1/prediction-market-odds` | `$0.003` | Live prediction market odds & implied probabilities |
| `POST /api/v1/whale-flow-signal` | `$0.003` | 5m/1h/24h buy/sell pressure, volume-to-liquidity & accumulation signal |
| `POST /api/v1/arb-spread-scanner` | `$0.003` | Cross-DEX Base spread scanner + LIVE Flashloan Executor blueprint |
| `POST /api/v1/url-phishing-check` | `$0.005` | SSRF-hardened dApp / claim-site phishing & drainer detection |
| `POST /api/v1/x402-trust-check` | `$0.005` | Pre-flight x402 endpoint liveness, price & schema trust audit |
| `POST /api/v1/clean-extract` | `$0.005` | Prompt-injection-guarded clean Markdown web extraction |
| `POST /api/v1/token-risk-audit` | `$0.010` | Bytecode VM + EIP-1967 proxy implementation & privileged selector audit |
| `POST /api/v1/tx-firewall` | `$0.020` | Pre-sign calldata simulation & unlimited approval / drainer firewall |
| `POST /api/v1/wallet-compliance-check` | `$0.020` | Real-time OFAC sanctions, phishing, mixer & malicious deployer screening |
| `POST /api/v1/wallet-alpha-profile` | `$0.030` | Smart-money wallet activity, age & on-chain alpha scoring |
| `POST /api/v1/deep-honeypot-audit` | `$0.050` | Full 6-layer BaseGuard consensus engine (`L1_BYTECODE_VM`–`L6_THREAT_CONSENSUS`) |
| `POST /api/v1/launch-radar` | `$0.050` | Liquidity-filtered active/new Base token radar with flashloan trap screening |
| `POST /api/v1/batch-risk-audit` | `$0.080` | Parallel risk audit for up to 10 Base tokens in 1 call |

## Quickstart (TypeScript `x402-fetch`)
```ts
import { wrapFetchWithPayment, createSigner } from "x402-fetch";

const signer = await createSigner("base", process.env.BUYER_PRIVATE_KEY as `0x${string}`);
const fetchWithPay = wrapFetchWithPayment(fetch, signer);

const res = await fetchWithPay("https://baseguard.xyz/api/v1/arb-spread-scanner", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ tokenAddress: "0x4200000000000000000000000000000000000006", tradeSizeUsd: 5000 }),
});
const quote = await res.json();
```

## Quickstart (MCP Server — Claude / Cursor / OpenClaw / Windsurf)
```json
{
  "mcpServers": {
    "baseguard-x402": {
      "url": "https://baseguard.xyz/mcp"
    }
  }
}
```

## Free Discovery & Verification
- Free SHA-256 verifiable samples (9 endpoints): `https://baseguard.xyz/api/v1/samples`
- Agent docs: `https://baseguard.xyz/llms.txt` & `https://baseguard.xyz/llms-full.txt`
- OpenAPI 3.1: `https://baseguard.xyz/openapi.json`
- x402 v2 Manifest: `https://baseguard.xyz/.well-known/x402.json`
- ERC-8004 / A2A Card: `https://baseguard.xyz/.well-known/agent-card.json`
