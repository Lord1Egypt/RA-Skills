---
name: trading-risk-rails
description: Pre-trade risk validation with a daily loss circuit breaker — check any proposed crypto order (or a binance-signal-engine trade plan) against your notional caps, leverage ceiling, venue/quote allowlists, position cooldown, and daily order limits. Fully local: zero network calls, zero API keys, stdlib-only Python. Use when user asks "is this trade within my risk limits", "check this trade plan", "am I overleveraged", "set my daily loss limit", "risk check before I buy", or before executing any strategy in the suite.
version: 1.0.1
license: MIT
homepage: https://github.com/eplt/trading-skills-suite
metadata:
  openclaw:
    emoji: "🛑"
    requires:
      bins:
        - python3
    files:
      - "scripts/*"
---

# Trading Risk Rails

The safety layer for the suite: one command turns "should I take this trade?" into a machine **ALLOW/DENY verdict with reasons** — and the exit code itself is the verdict (`0` allow, `1` deny, `2` usage), so agents can gate any action on it. It also keeps a daily ledger so yesterday's discipline survives today's adrenaline: order counts, realized P&L, open positions, per-symbol cooldowns.

**Nothing here talks to an exchange.** No keys, no network — purely local arithmetic against a config file. That is deliberate: a risk checker that needs credentials is a liability.

## When to Use

- Validate a trade plan from `binance-signal-engine` before acting on it (pipe the JSON)
- "Is a $5,000 ETH perp at 3x within my limits?" → instant verdict + which limits bind
- Enforce a daily loss circuit breaker ("stop after −$200") and max orders/day
- Gate an agent's future auto-execution: the rails module is designed to be vendored in-process by execution skills

## Setup

Create a risk config (all fields optional; sensible defaults apply):

```json
{
  "account_balance_usd": 10000,
  "max_notional_per_trade_usd": 1000,
  "max_position_pct_of_account": 10,
  "max_leverage": 1,
  "max_orders_per_day": 20,
  "max_daily_loss_usd": 200,
  "max_open_positions": 5,
  "cooldown_hours_per_symbol": 4,
  "allowed_venues": ["binance", "hyperliquid", "bybit", "okx"],
  "allowed_quote_assets": ["USDT", "USDC"],
  "block_shorts": false
}
```

## Usage

```bash
# Check an explicit order
python3 {baseDir}/scripts/risk_rails.py check --config my_risk.json \
  --venue hyperliquid --symbol "BTC/USDC:USDC" --side long --notional 900

# Validate a signal-engine plan (file or stdin; exit code = verdict)
# (binance_signal_engine.py lives in that skill's own directory)
python3 <signal-engine-dir>/scripts/binance_signal_engine.py BTC/USDT -o json \
  | python3 {baseDir}/scripts/risk_rails.py check --config my_risk.json --plan -

# After executing a trade, update the ledger
python3 {baseDir}/scripts/risk_rails.py record --order --open "BTC/USDC:USDC"
python3 {baseDir}/scripts/risk_rails.py record --pnl -120          # realized loss today
python3 {baseDir}/scripts/risk_rails.py record --close "BTC/USDC:USDC"

# Zero the daily counters without losing position/cooldown history
python3 {baseDir}/scripts/risk_rails.py record --reset
# Nuclear option: wipe the ENTIRE ledger (keep positions/cooldowns intact unless
# you have reconciled against your real account first)
python3 {baseDir}/scripts/risk_rails.py record --full-reset

# Current state / effective limits
python3 {baseDir}/scripts/risk_rails.py status -o json
```

Daily counters (orders, P&L) auto-reset at UTC midnight; **open positions and cooldown history are always preserved** across rollovers and `--reset` (they age out by time, not by calendar). Only `--full-reset` clears them — use it exclusively after reconciling with your actual account. Ledger state lives in
`~/.trading-risk-rails/state.json` (override with `--state`).

## Verdict Example

```
DENY: long BTC/USDC:USDC on hyperliquid for $4,200.00 (0.42x)
  - notional $4,200.00 > cap $1,000.00
  - position 42.0% of account > max 10.0%
  - cooldown: last entry on BTC/USDC:USDC 1.2h ago < 4.0h
```

Every violated limit is listed — no silent partial passes, and ALLOW never hides a near-miss (leverage and % are reported in the verdict line regardless).

## What Each Check Means

| Rule | Mechanism |
|------|-----------|
| Notional cap | `notional > max_notional_per_trade_usd` → deny |
| Position sizing | `notional / account_balance_usd` vs `max_position_pct_of_account` |
| Leverage ceiling | same ratio vs `max_leverage` (notional ÷ balance = effective leverage for an account-order) |
| Venue / quote allowlists | exchange id and quote asset parsed from `BASE/QUOTE[:SETTLE]` |
| Shorts block | rejected when `block_shorts` |
| Cooldown | per-symbol `record --open` timestamp vs `cooldown_hours_per_symbol` |
| Daily order limit / loss breaker / max open positions | daily ledger, UTC reset |

## External Endpoints

**None.** This skill performs no network I/O of any kind — no API keys, no price feeds, no telemetry. It reads two local files (config, ledger) and writes one (ledger, atomically via temp-file swap).

## Security & Privacy

- Fully offline and credential-free by construction; cannot move funds or place orders
- State file stores only your own counters/timestamps in your home directory; writes are atomic
- Zero third-party dependencies (Python ≥3.11 stdlib)

## Limitations

- Effective leverage = notional ÷ configured balance; cross-margin or partially-funded accounts will understate true leverage — keep `account_balance_usd` honest
- P&L must be recorded (`record --pnl`); the rails do not observe fills automatically
- Clock-based cooldown uses local UTC time; multi-machine shared state is out of scope (file-locked merge is on the backlog)
