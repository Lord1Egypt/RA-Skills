# AI Agent Cost, Token-Budget & FinOps Guardrail Engine

A zero-dependency, 100% offline LLM and multi-agent FinOps cost auditor using exact `decimal.Decimal` arithmetic. Detect runaway tool-call loops, per-run USD budget breaches, context-window bloat, 0% prompt-cache hit rates, and premium model overuse before autonomous agents drain your API budget.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold starter budget policy & agent run logs
python3 app.py init-demo --out ./agent_finops

# 3. Audit runs & generate FinOps Markdown/JSON reports
python3 app.py audit-runs \
  --logs ./agent_finops/agent_runs.json \
  --policy ./agent_finops/budget_policy.json \
  --md ./agent_finops/finops_report.md
```
