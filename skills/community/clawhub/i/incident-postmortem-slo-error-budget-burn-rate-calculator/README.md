# Incident Postmortem, SLO Error-Budget & Burn-Rate Calculator

A zero-dependency, 100% offline SRE reliability toolkit using exact `decimal.Decimal` arithmetic. Compute 30-day SLO error budgets (`99.9%`, `99.95%`, `99.99%`), evaluate Google SRE multi-window burn-rate paging thresholds (`14.4x` / `6.0x` / `1.0x`), audit incident write-ups against 5 blameless culture rules (`PM-001` to `PM-005`), and generate executive 5-Whys `POSTMORTEM.md` reports.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Calculate 99.95% SLO error budget & burn rate
python3 app.py calculate-slo --target 99.95 --window-days 30 --downtime-min 12.5 --burn-window-hours 1

# 3. Scaffold & generate a blameless 5-Whys postmortem
python3 app.py init-incident --out ./sre/incident_042.json
python3 app.py generate-postmortem --incident ./sre/incident_042.json --md ./sre/POSTMORTEM.md
```
