# Phase Checklists

Apply only items relevant to the authorized task; record factual reasons for inapplicable items.

## Requirement

- [ ] Project name (one sentence)
- [ ] Core user stories (≤5)
- [ ] MVP feature list (P0/P1/P2 labeled)
- [ ] Explicitly out-of-scope items
- [ ] Non-functional requirements summary
- [ ] MVP validation method

## Architecture

- [ ] Entity relationship description → DDL
- [ ] `snake_case` singular table/column names with `created_at`, `updated_at`
- [ ] API contract: RESTful, unified `{"data": ..., "error": ...}`
- [ ] Pagination strategy (cursor or offset/limit) + rationale
- [ ] Tech stack selection + rationale

## Backend

- [ ] All input validated and sanitized; no SQL concatenation
- [ ] Auth checks on sensitive operations
- [ ] Single-responsibility functions with complete error handling
- [ ] Structured logging at key points (never inside loops)
- [ ] Comments explain WHY, not WHAT
- [ ] No secrets/passwords in output; use env var placeholders
- [ ] Curl verification command provided
- [ ] Invoke `/qa-suite` for strict work or strategy/setup/integration execution
- [ ] Unit tests via `/coding-tactics`

## Frontend

- [ ] Async requests handle Loading / Data / Error states
- [ ] Immediate user action feedback and form validation
- [ ] Empty state placeholder UI (never blank)
- [ ] Props types defined
- [ ] Split files only when >200 lines; extra state lib only for complex shared state
- [ ] Browser verification steps provided
- [ ] Invoke `/qa-suite` for strict work or E2E strategy/setup/execution
- [ ] Unit tests via `/coding-tactics`

## DevOps

- [ ] Environment isolation via env vars (never detect env in code)
- [ ] Integration tests on critical business paths; no production test data
- [ ] DB migrations include rollback
- [ ] CI minimum: Lint → Unit tests → Build → Staging deploy (see `/qa-suite` `references/ci-integration.md`)
- [ ] E2E regression on critical flows via `/qa-suite`
- [ ] Health check verification command
- [ ] First deployment: monitoring recommendations
