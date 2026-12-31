# Options Greeks, Covered-Call & Spread Payoff Risk Engine

A zero-dependency, 100% offline Black-Scholes-Merton pricing, Greeks (`Delta`, `Gamma`, `Theta`, `Vega`, `Rho`), and multi-leg spread payoff risk analyzer implemented in pure Python stdlib. Verify exact Max Profit, Max Loss, Breakeven prices, net portfolio Greeks, and 5 risk-sizing guardrails (`OPT-001` to `OPT-005`) before entering Covered Calls, Vertical Spreads, or Iron Condors.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite (includes Put-Call Parity check)
python3 app.py self-test

# 2. Price a single option & compute all 5 Greeks
python3 app.py price-option --type call --spot 100 --strike 105 --dte 30 --iv 0.30

# 3. Scaffold & analyze a multi-leg strategy
python3 app.py init-demo --out ./options_lab/strategy.json
python3 app.py analyze-strategy --strategy ./options_lab/strategy.json --md ./options_lab/report.md
```
