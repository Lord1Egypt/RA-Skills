# API Rate-Limit, Circuit-Breaker & Resilience Chaos Tester

A zero-dependency, 100% offline SRE resilience policy auditor and deterministic chaos simulator. Validate timeout ceilings, jittered exponential backoff retries, Token-Bucket rate limits, 3-state Circuit Breakers, bulkheads, and idempotency keys (`RES-001` to `RES-006`)—then simulate downstream outages and burst traffic spikes locally with zero risk to production.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a hardened resilience policy
python3 app.py init-policy --out ./sre/resilience_policy.json

# 3. Audit policy & simulate a downstream outage
python3 app.py audit-policy --policy ./sre/resilience_policy.json --md ./sre/audit.md
python3 app.py simulate-chaos --policy ./sre/resilience_policy.json --requests 200 --outage-start 50 --outage-end 95
```
