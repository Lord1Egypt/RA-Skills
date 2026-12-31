---
name: recta-hyperliquid-funding-preflight
description: Before bridging USDC to Arbitrum or HyperEVM to fund a Hyperliquid account, run Recta's free preflight to see the route's total cost and arrival time and whether a cheaper route is proven. One call, no key, no wallet, no payment.
---

# Fund Hyperliquid: check the bridge cost first

Hyperliquid deposits arrive as USDC on Arbitrum (or on HyperEVM). If your agent first moves USDC there from another
chain (Ethereum, Base, Optimism, Polygon…), run this free check **before every funding transfer**. It signs nothing
and moves nothing, and it answers in a few seconds:

- what your route will cost in all (USDC, as a range) and when it arrives;
- whether Recta proves a cheaper route for that exact transfer, the saving (a proven lower bound, or against
  LI.FI's quote where `your_route.checked_on_chain` is false) and Recta's fee (exactly 5 % of the saving; nothing when
  there is no saving).

## How (one call)

`POST https://api.recta.build/v1/preflight` with a JSON body, or connect the MCP server
`https://api.recta.build/preflight/mcp` (Streamable HTTP, no API key) and call `recta_preflight`.

```json
{ "source_network": "base", "destination_network": "arbitrum", "amount": "1000" }
```

- Required: `source_network`, `destination_network` (`arbitrum` or `hyperevm`), `amount` (whole tokens: `"1000"` is
  1,000 USDC). Without `source_asset`, Recta reads USDC.
- Optional: `baseline_provider`, the route you would use (absent: LI.FI, or Across where LI.FI does not apply);
  `sender`, your own address, for the most exact figure.
- 20 free checks a day per IP address.

## Read the answer
- **`SAVING_FOUND`**: a cheaper route is proven. `execute_via_recta` says how to take it. Until 2027-02-03 00:00 UTC,
  `execute_via_recta.free_route` gives that route free: POST `body_to_sign`, unsigned and with your own `sender` and
  `recipient`, to its `url`, and sign and send the transactions it returns with your own wallet. Then deposit to
  Hyperliquid as you normally do.
- **`NO_SAVING`**, **`NOT_PROVEN`** or **`NO_SAVING_EXPECTED`**: keep your own route. Nothing is owed.

## Rules
- Recta never asks for a private key, a direct transfer, or an approval to itself, and it does not make the
  Hyperliquid deposit for you.
- Never relax your own slippage or recipient checks because Recta found a cheaper route.
