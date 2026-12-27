# Context-Aware Customer Support Triage & Auto-Resolver

A **100% zero-dependency** enterprise customer support triage, SLA routing, and Knowledge Base auto-resolution skill (`SKILL.md`) and Python 3.10+ CLI (`app.py`) built by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost).

Classify incoming tickets by intent, sentiment, customer tier (`free`, `pro`, `enterprise`), and risk flags (`SECURITY_RISK`, `LEGAL_RISK`, `CHARGEBACK_RISK`, `SYSTEM_OUTAGE`), enforce P0–P3 SLAs (`15m` to `24h`), safely auto-resolve routine KB-grounded inquiries, and escalate high-risk tickets with structured human handoff notes.

## Quick Start

```bash
# 1. Run all 5 built-in isolated verification tests
python app.py self-test

# 2. Triage an Enterprise P0 outage ticket
python app.py triage \
  --subject "Critical 500 Outage" \
  --body "Our production cluster is down and returning 500 errors." \
  --customer-tier enterprise \
  --json

# 3. Triage a routine password-reset ticket (auto-resolved from KB)
python app.py triage \
  --subject "Password reset help" \
  --body "How do I reset my password because I forgot how to sign in?" \
  --customer-tier free

# 4. Batch-triage a JSON list of tickets (sorted P0 -> P3 with metrics)
python app.py batch-triage ./tickets.json --json
```

## License
MIT — Free forever (`$0.00` operating cost, Python 3.10+ stdlib only).
