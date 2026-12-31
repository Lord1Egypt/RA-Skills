# Agency Proposal, SOW, Pricing-Tier & Margin Calculator

A zero-dependency, 100% offline agency deal-desk margin calculator, scope-creep risk auditor, 3-tier pricing generator, and Statement of Work (`SOW.md`) builder using exact `decimal.Decimal` arithmetic. Protect `>= 45%` gross margins, upfront deposits, revision caps, and reconciled milestone payments (`AGY-001` to `AGY-005`).

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a healthy agency deal brief
python3 app.py init-deal --out ./deal_desk/deal.json

# 3. Audit margin & generate client-ready SOW.md
python3 app.py analyze-deal --deal ./deal_desk/deal.json
python3 app.py generate-sow --deal ./deal_desk/deal.json --out ./deal_desk/SOW.md
```
