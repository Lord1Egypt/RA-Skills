# Startup Cashflow Runway, Burn-Rate & Break-Even Engine

A zero-dependency, 100% offline CFO financial modeling engine powered by exact `decimal.Decimal` math. Compute Gross Burn, Net Burn, Cash Runway Months, Burn Multiple, Break-Even MRR, Default-Alive vs. Default-Dead verdicts, and 12-month Base/Upside/Downside cashflow projections (`CFO-001` to `CFO-005`).

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a starter startup financial model
python3 app.py init-model --out ./cfo_model/startup.json

# 3. Run 12-month forecast & export board-ready Markdown report
python3 app.py forecast --model ./cfo_model/startup.json --md ./cfo_model/board_report.md
```
