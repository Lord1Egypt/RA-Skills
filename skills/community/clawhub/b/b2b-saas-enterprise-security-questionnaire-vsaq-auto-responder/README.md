# B2B SaaS Security Questionnaire & VSAQ Auto-Responder

A **zero-dependency, 100% offline** Python 3.10+ enterprise security sales-acceleration engine for SIG Lite, CAIQ, and VSAQ questionnaires using exact `decimal.Decimal` confidence scoring.

## Key Features
- **Zero-Hallucination Trust KB Matching:** Strictly maps buyer questions to verified Trust Knowledge Base controls and escalates unmatched items to `NEEDS_SME_REVIEW`.
- **6 Deal Security Readiness Rules (`SECQ-001` to `SECQ-006`):** Catches unresolved deal-blockers, low coverage, stale controls (`>180d`), missing evidence artifacts, partial gaps, and low-confidence matches.
- **Buyer-Ready Exports:** Outputs Markdown (`security_questionnaire_response.md`), JSON (`security_questionnaire_response.json`), and filled CSV spreadsheets (`security_questionnaire_filled.csv`).

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter questionnaire + Trust KB JSON
python3 app.py --init-sample vsaq_input.json

# 3. Auto-respond and export reports
python3 app.py --input vsaq_input.json --output-md security_questionnaire_response.md --output-json security_questionnaire_response.json --output-csv security_questionnaire_filled.csv
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
