---
name: options-greeks-covered-call-spread-payoff-risk-engine
description: Zero-dependency offline Black-Scholes-Merton options pricing, Greeks (Delta, Gamma, Theta, Vega, Rho), and multi-leg spread payoff risk engine. Calculates exact theoretical option prices, net portfolio Greeks, max profit, max loss, breakeven prices, and probability of profit for Covered Calls, Bull Call Spreads, Iron Condors, and custom multi-leg positions, and audits position sizing against 5 risk rules (OPT-001 to OPT-005) with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Options Greeks, Covered-Call & Spread Payoff Risk Engine

A production-grade, 100% offline, zero-dependency quantitative options analytics engine implemented in pure Python `math` (`math.erf`, `math.exp`, `math.log`)—no `numpy`, `scipy`, or broker API keys required. Computes exact Black-Scholes-Merton fair value and all 5 Greeks (`Delta`, `Gamma`, `Theta`, `Vega`, `Rho`), analyzes multi-leg payoff curves (Covered Calls, Vertical Spreads, Iron Condors), and enforces 5 risk-management rules (`OPT-001` to `OPT-005`) before placing any trade.

## When to Use This Skill

- Before entering a Covered Call, Bull Call Spread, Bear Put Spread, or Iron Condor to verify exact Max Loss, Max Profit, and Breakeven price(s).
- To audit portfolio-level net `Delta`, `Gamma`, `Theta` (daily decay), and `Vega` exposure offline.
- To enforce strict account-risk sizing (`max_loss <= 2%` of equity) and guard against undefined-risk naked short options.

## Options Risk-Management Rule Matrix (OPT-001 to OPT-005)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `OPT-001` | Undefined / Unlimited Naked Short Risk | Critical | Net short call quantity exceeds long call/stock hedge (infinite upside loss exposure). |
| `OPT-002` | Account Risk Ceiling Breach (`> 2%` Equity) | Critical | Strategy `max_loss_usd` exceeds `max_risk_pct` (default `2.0%`) of total account equity. |
| `OPT-003` | Gamma / Pin Risk Near Expiration (`DTE <= 7`) | High | Short option legs with `<= 7` days to expiration (DTE) carrying sharp gamma-spike risk. |
| `OPT-004` | Poor Risk-Reward Asymmetry | Medium | Defined-risk spread where `max_loss_usd / max_profit_usd > 4.0` (unfavorable payoff skew). |
| `OPT-005` | Negative Daily Theta Drag on Longs | Low | Net daily `Theta` decay exceeds `0.15%` of account equity per day on directional long positions. |

## CLI Usage

### 1. Scaffold a Demo Multi-Leg Strategy (Bull Call Spread)
```bash
python3 app.py init-demo --out ./options_lab/strategy.json
```

### 2. Price a Single Option & Compute All 5 Greeks
```bash
python3 app.py price-option --type call --spot 100 --strike 105 --dte 30 --iv 0.30 --rate 0.045
```

### 3. Audit Multi-Leg Strategy Payoff, Net Greeks & Risk Rules
```bash
python3 app.py analyze-strategy \
  --strategy ./options_lab/strategy.json \
  --out ./options_lab/report.json \
  --md ./options_lab/report.md
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline Quantitative Math:** Zero brokerage API keys, zero live order routing, and zero telemetry. All calculations are educational/analytical and run strictly locally.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
