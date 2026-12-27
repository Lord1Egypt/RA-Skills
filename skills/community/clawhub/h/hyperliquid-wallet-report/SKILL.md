---
name: hyperliquid-wallet-report
description: Explain why a Hyperliquid trader is losing or winning - 30-day wallet report from a public address (net result, fees, funding, revenge trades, oversized losses, worst hours, discipline score), funding compared with Binance and Bybit, and a spread, slippage and funding check for a planned position. Free, read-only, no keys, never advice.
---

# Hyperliquid wallet report

Run by the operator of this gateway as a separate free site. Not affiliated with Hyperliquid. It holds no keys, sends no orders and gives no investment advice.

MCP (Streamable HTTP, no auth): `https://gethirepulse.xyz/mcp`

```
claude mcp add --transport http hirepulse https://gethirepulse.xyz/mcp
```

HTTP: `GET https://gethirepulse.xyz/v1/hyperliquid/wallet-report?wallet_address=0x...`

## When to use
The person asks why they lose money on Hyperliquid, what fees or funding cost them, how a public wallet trades, which markets have high funding, or what a planned position would cost to open and hold.

## Workflow
1. Ask for the public address of the main Hyperliquid account. An API wallet address shows no trades.
2. Call `hyperliquid_wallet_report`. Say the net result first, then the biggest cost, then one habit with its numbers.
3. Give the person `human_report_url` to see it as a page.
4. For holding costs, call `hyperliquid_compare_funding`. For a position they already chose, call `hyperliquid_position_check`.

## Rules
- Never ask for private keys, seed phrases or API secrets.
- Report numbers and risks. Never say that a trade is a good idea.
- Costs can overlap with the net result: do not add them to it.

## Tools
- `hyperliquid_wallet_report`: Free: what trading habits cost a public Hyperliquid wallet in the last 30 days: net result, fees, funding, revenge trades, oversized losses, worst hours and a discipline score. Public address only, no keys, not advice.
- `hyperliquid_compare_funding`: Free: funding on the most traded Hyperliquid perps next to Binance and Bybit, with what a $10,000 long pays or receives per day. Read-only.
- `hyperliquid_position_check`: Free: spread, slippage and funding for a planned Hyperliquid position, with a losing-streak warning. Read-only, never sends orders, not advice.
