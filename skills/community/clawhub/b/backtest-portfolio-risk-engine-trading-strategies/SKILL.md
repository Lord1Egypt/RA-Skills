---
name: backtest-portfolio-riREDACTED-SECRET
description: 100% offline, zero-dependency Python 3.10+ quantitative backtesting and portfolio risk-management CLI tool and AI Agent Skill using exact Decimal arithmetic for OHLCV CSV price series, institutional risk metrics, position sizing, and educational Markdown/JSON tear sheets.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
tags:
  - trading
  - backtesting
  - risk-management
  - portfolio
  - quant
  - finance
  - sharpe-ratio
author: Mohammad Nazir / Vexora AI
---

# Backtest & Portfolio Risk-Engine for Trading Strategies

## 1. Overview & Educational Disclaimer
This skill provides a **100% offline**, zero-dependency quantitative backtesting and portfolio risk-management CLI (`app.py`) using Python 3.10+ standard library modules and exact `decimal.Decimal` arithmetic (`$0.00` operating cost).

> **Educational & Research Notice:** This software is strictly for educational, quantitative research, and backtesting analysis. It does **not** constitute financial, investment, tax, or legal advice, and executes zero live broker orders.

---

## 2. Quantitative Risk Guardrails
1. **Look-Ahead Bias Prevention:** Signals computed at bar `t` execute only on bar `t + 1` (never on bar `t`'s close).
2. **Fee & Slippage Friction:** Every entry and exit deducts configurable commission (`--fee-bps`) and slippage (`--slippage-bps`).
3. **Half-Kelly Allocation Cap:** Kelly Criterion sizing is strictly capped at Half-Kelly (`f* / 2`) and bounded by max portfolio exposure.
4. **Drawdown Visibility:** Computes exact peak-to-trough Max Drawdown % across the full equity curve.

---

## 3. Institutional Tear Sheet Metrics
- **Total Return %** — Net equity percentage change over the backtest window.
- **Max Drawdown %** — Largest peak-to-trough equity decline.
- **Sharpe Ratio** — Annualized return-to-volatility ratio (252 trading bars/year).
- **Sortino Ratio** — Annualized return divided by downside deviation only.
- **Win Rate % & Profit Factor** — Winning trade ratio and gross profit / gross loss ratio.

---

## 4. Exact CLI Execution Commands (`app.py`, Python 3.10+ Stdlib Only)
1. **Run an OHLCV CSV backtest (`sma_cross` or `rsi_reversion`) and export a Tear Sheet:**
   `python app.py backtest ./ohlcv.csv --strategy sma_cross --capital 10000 --fee-bps 10 --slippage-bps 5 --report tearsheet.md --json`
2. **Calculate exact `Decimal` Fixed-Fractional & Half-Kelly position sizing:**
   `python app.py position-size --capital 10000 --risk-pct 1.0 --entry 100.00 --stop 95.00 --win-rate 0.55 --rr 2.0 --json`
3. **Run the built-in 5-case isolated self-test suite:**
   `python app.py self-test`

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline CSV math engine; zero exchange/broker API keys, zero live order placement).
- **Isolated Self-Tests:** All 5 self-tests run inside `tempfile.TemporaryDirectory()`.
