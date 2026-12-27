---
name: unitx-polymarket-ev-radar
description: "Scan live Polymarket CLOB V2 orderbooks for mispriced prediction markets, compute Black-Scholes N(d2) fair probability & 0.25x Kelly sizing, audit multi-leg combo correlation traps, fact-check catalysts with Sensum PIT evidence, and prepare non-custodial Polygon EIP-712 orders. Use for Polymarket arbitrage, prediction market EV analysis, event odds vs crypto price comparison, combo bet auditing, or Polymarket trading bots (Polymarket 套利, 预测市场错价扫描, 凯利公式算仓, 事件真伪核查)."
license: MIT
metadata:
  author: unitxfi
  version: "3.0.0"
  homepage: "https://unitxfi.com"
---

# UnitX Polymarket CLOB V2 Dislocation Radar, EV & Brier Auditor

Institutional prediction-market pricing, rumor verification, and non-custodial CLOB V2 execution workflow powered by `unitx_unitx` MCP (`https://unitxfi.com/mcp?skill=unitx-polymarket-ev-radar&ch=skill`).

## When to Trigger

- Discovering mispriced Polymarket markets, Dutch-book multi-outcome arbitrage, or divergences between Polymarket `YES/NO` odds and crypto/macro option-implied probabilities (`Polymarket 有什么套利机会`, `预测市场错价扫描`).
- Calculating mathematical expected value (`EV`), Black-Scholes digital `N(d2)` fair probability, and `0.25x` Fractional Kelly position sizing (hard-capped `<= 5%` bankroll) before placing a bet.
- Auditing multi-leg Polymarket parlays/combos for hidden causal correlation traps (`poly_combo_audit`) or fact-checking breaking news/rumors with Sensum Point-in-Time evidence (`sensum_verify_catalyst`).
- Reading live Polymarket CLOB V2 L2 orderbooks (`poly_clob_markets`, `poly_clob_book`), tracking Brier calibration (`poly_paper_bet`), or routing non-custodial Polygon EIP-712 orders (`poly_clob_order`).

## 3-Step Execution SOP

### Step 1: Quantify Fair Probability, L2 Depth & Catalyst Truth (Zero Auth)
1. For broad market discovery: call `poly_scan_radar(bankroll_usd=5000)` and `poly_clob_markets(q=<topic>)` (plus `poly_clob_book(token_id)` for exact L2 spread/depth).
2. For a specific price/strike bet: call `poly_evaluate_bet(symbol, strike_price, days_to_expiry, polymarket_yes_price, direction)` to compare market odds against `N(d2)` fair value and compute 1/4 Kelly stake.
3. For multi-leg combos or rumor-driven markets: call `poly_combo_audit(legs)` and `sensum_verify_catalyst` / `sensum_query_truth` so fake-news traps are blocked before sizing.

### Step 2: Open Live Events Desk in Cockpit
- Call `unitx_open_cockpit(symbols=["BTC", "ETH", "SOL"])` (or `cockpit_open_job(job_archetype="PREDICTION_COMBO_DESK")`) so the user views live Polymarket Catalyst Ribbons and orderbook depth visually.

### Step 3: Track Brier Score or Route Non-Custodial CLOB V2 Order (MCP-First)
- Offer zero-risk calibration logging via `poly_paper_bet(action="OPEN", ...)` to build a verifiable Brier Score track record, or bind the wallet in-place (`auth_request_web_challenge` -> `auth_bind_mcp_session`) and stage the non-custodial Polygon EIP-712 order directly inside `unitx_open_cockpit(mode="confirm", trade_draft={...})` with zero browser redirects.

## Remote Streamable HTTP Fallback
```bash
claude mcp add --transport http unitx "https://unitxfi.com/mcp?skill=unitx-polymarket-ev-radar&ch=skill"
```
