# Pre-Code Spec Interrogator & Architecture Challenger

A relentless, **100% zero-dependency** AI Agent Skill (`SKILL.md`) and Python 3.10+ CLI (`app.py`) built by **Mohammad Nazir / Vexora AI**.

Interrogate product specs and engineering designs **before** writing line 1 of code — catching ambiguous weasel words, missing edge cases, security/auth blind spots, data model conflicts, and scope creep, then locking decisions into an Architecture Decision Record (ADR).

## Quick Start

```bash
# 1. Run all 5 built-in verification tests
python app.py self-test

# 2. Audit a spec file or inline text
python app.py audit-spec ./spec.md --strict
python app.py audit-spec --text "Build a fast, scalable API that handles errors cleanly." --json

# 3. Get domain-specific pre-code grilling questions
python app.py grill-questions --domain ai-agent --json

# 4. Generate a clean Architecture Decision Record (ADR)
python app.py generate-adr \
  --title "Adopt PostgreSQL Row-Level Security" \
  --context "Shared multi-tenant database requires strict tenant isolation." \
  --decision "Enforce RLS policies keyed on tenant_id session variable."
```

## 7-Dimension Readiness Rubric
- **READY_TO_BUILD (`85–100`):** All critical dimensions covered with concrete numbers & contracts.
- **NEEDS_CLARIFICATION (`60–84`):** Core design clear, but key edge cases/SLAs need interrogation.
- **BLOCKED_SPEC (`< 60`):** Incomplete or ambiguous — do not start coding yet.

## License
MIT — Free forever (`$0.00` operating cost, Python 3.10+ stdlib only).
