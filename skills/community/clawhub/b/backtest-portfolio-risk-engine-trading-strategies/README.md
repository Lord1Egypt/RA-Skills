# Backtest & Portfolio Risk-Engine for Trading Strategies

A **100% zero-dependency**, offline quantitative backtesting & portfolio risk-management skill (`SKILL.md`) and Python 3.10+ CLI (`app.py`) built with exact `decimal.Decimal` arithmetic by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost).

> **Educational Notice:** Strictly for quantitative research and education — NOT financial advice. Executes zero live orders and uses zero broker API keys.

## Quick Start

```bash
# 1. Run all 5 isolated built-in verification tests
python app.py self-test

# 2. Backtest an OHLCV CSV file with realistic fees & slippage
python app.py backtest ./ohlcv.csv --strategy sma_cross --capital 10000 --fee-bps 10 --slippage-bps 5 --report tearsheet.md --json

# 3. Calculate exact Decimal Fixed-Fractional & Half-Kelly position size
python app.py position-size --capital 10000 --risk-pct 1.0 --entry 100.00 --stop 95.00 --win-rate 0.55 --rr 2.0 --json
```

## License
MIT — Free forever (`$0.00` operating cost, Python 3.10+ stdlib only).
