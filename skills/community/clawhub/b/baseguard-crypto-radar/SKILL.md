---
name: baseguard-crypto-radar
description: Real-time crypto arbitrage, perpetual liquidation clusters, Polymarket binary surebets, smart-money wallet PnL, and breaking catalyst signals via BaseGuard x402 APIs. Use when an agent scans cross-exchange spreads, perp squeeze risk, prediction-market mispricings, wallet copy-trade scores, or live radar feeds. Accepts ticker symbols, wallet addresses, or market queries; returns structured JSON signals with Paid-on-Proof billing (chargeOnError: false). Do not use for smart-contract bytecode auditing (use baseguard-token-risk) or MCP server security evaluations (use baseguard-mcp-security-eval).
---

# BaseGuard Crypto Radar & Alpha Signals

Real-time market microstructure, arbitrage, derivatives, and on-chain smart-money intelligence via `https://baseguard.xyz`.

## Endpoints & Pricing (USDC on Base Mainnet)

| Endpoint | Method | Price (USDC) | Primary Input | Output |
| :--- | :---: | :---: | :--- | :--- |
| `https://baseguard.xyz/api/v1/cex-arb-scanner` | `POST` | `$0.003` | `{ "symbol": "BTC" }` | Cross-exchange spot prices, `bestBuyVenue`, `bestSellVenue`, `spreadBps`, `actionableArb` |
| `https://baseguard.xyz/api/v1/perp-liquidation-radar` | `POST` | `$0.008` | `{ "symbols": ["BTC","ETH","SOL"], "minRiskScore": 0 }` | Liquidation clusters, squeeze direction, open interest & funding APR |
| `https://baseguard.xyz/api/v1/polymarket-arb-detector` | `POST` | `$0.01` | `{ "query": "fed", "minLiquidityUsd": 5000, "minEdgePct": 0.2, "limit": 15 }` | Binary surebets (`YES+NO < 1.0`), overpriced books, net edge % & actionable strategy |
| `https://baseguard.xyz/api/v1/smart-money-pnl` | `POST` | `$0.015` | `{ "wallet": "0x...\|<base58>", "chain": "base\|solana" }` | Wallet activity score, trader archetype classification & copy-trade signal |
| `https://baseguard.xyz/api/v1/crypto-catalyst-signal` | `POST` | `$0.008` | `{ "symbol": "BTC", "limit": 8 }` | Deduplicated breaking crypto catalysts scored by ticker, direction & impact |
| `https://baseguard.xyz/api/v1/radar/feed` | `GET` | Free preview / `$0.002` unlocked | Optional `X-API-Key` header | Unified multi-category radar feed (2 items/category free; 8 items/category unlocked) |

## Payment & Reliability

- **Protocol:** `x402` (Base Mainnet `eip155:8453` USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`) or prepaid API key (`X-API-Key: bg_live_...`).
- **Recipient (`payTo`):** `0xaE4B6B1CbDAe767D27d2C5D906FF578f60b584D5`
- **Paid-on-Proof (`chargeOnError: false`):** Upstream market-data failures return `HTTP 503` and settle `$0`.

## Quickstart: `curl`

```bash
# 1. Free radar feed preview (2 items per category; add -H "X-API-Key: $BASEGUARD_API_KEY" for 8 items at $0.002)
curl -s https://baseguard.xyz/api/v1/radar/feed

# 2. Cross-exchange CEX spot arbitrage ($0.003)
curl -s -X POST https://baseguard.xyz/api/v1/cex-arb-scanner \
  -H "Content-Type: application/json" \
  -d '{"symbol":"BTC"}'

# 3. Perpetual futures liquidation & squeeze radar ($0.008)
curl -s -X POST https://baseguard.xyz/api/v1/perp-liquidation-radar \
  -H "Content-Type: application/json" \
  -d '{"symbols":["BTC","ETH","SOL","DOGE"],"minRiskScore":20}'

# 4. Polymarket binary arbitrage detector ($0.01)
curl -s -X POST https://baseguard.xyz/api/v1/polymarket-arb-detector \
  -H "Content-Type: application/json" \
  -d '{"minLiquidityUsd":5000,"minEdgePct":0.2,"limit":10}'

# 5. Smart-money wallet PnL & archetype ($0.015)
curl -s -X POST https://baseguard.xyz/api/v1/smart-money-pnl \
  -H "Content-Type: application/json" \
  -d '{"wallet":"0xaE4B6B1CbDAe767D27d2C5D906FF578f60b584D5","chain":"base"}'

# 6. Real-time crypto catalyst feed ($0.008)
curl -s -X POST https://baseguard.xyz/api/v1/crypto-catalyst-signal \
  -H "Content-Type: application/json" \
  -d '{"symbol":"SOL","limit":8}'
```

## Node.js Example (`@x402/fetch`)

```ts
import { wrapFetchWithPayment } from "@x402/fetch";
import { privateKeyToAccount } from "viem/accounts";

const account = privateKeyToAccount(process.env.AGENT_PRIVATE_KEY as `0x${string}`);
const x402Fetch = wrapFetchWithPayment(fetch, account, {
  maxValue: BigInt(20_000), // $0.02 USDC cap per call
});

export async function scanCexAndPerps(symbol = "BTC") {
  const [arbRes, liqRes] = await Promise.all([
    x402Fetch("https://baseguard.xyz/api/v1/cex-arb-scanner", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol }),
    }),
    x402Fetch("https://baseguard.xyz/api/v1/perp-liquidation-radar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbols: [symbol], minRiskScore: 0 }),
    }),
  ]);

  if (arbRes.status === 503 || liqRes.status === 503) {
    throw new Error("Upstream feed unavailable (HTTP 503, $0 charged)");
  }

  return {
    cexArb: await arbRes.json(),
    perpLiquidation: await liqRes.json(),
  };
}
```

## Operating Guidelines

- Poll `GET /api/v1/radar/feed` first to identify top movers across CEX arb, perps, Polymarket, and catalysts before drilling into symbol-specific paid endpoints.
- Always check `actionableArb` and `estimatedNetBpsAfterFees` (for CEX arb) or `netEdgePct` (for Polymarket) before routing orders.
- Combine wallet signals from `/api/v1/smart-money-pnl` with `/api/v1/pre-trade-bundle` (see `baseguard-token-risk`) before copying on-chain token entries.

## References

- Live Catalog: `https://baseguard.xyz`
- OpenAPI Spec: `https://baseguard.xyz/openapi.json`
- Methodology: `https://baseguard.xyz/methodology`
