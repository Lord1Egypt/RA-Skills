---
name: ship-it
description: >-
  Pre-launch operational-readiness checklist for a feature, release or branch - a fixed 10-category gate reported as PASS / GAP / N-A per item, every PASS backed by a file-and-line citation, grouped into Blocking / Should-fix / N-A with reason / Passing. Use this skill whenever the user says "is this ready to ship?", "ship-it check", "/ship-it", "production checklist", "pre-launch checklist", "production readiness", "release readiness", "launch checklist", or asks whether a release is operationally safe - even if they do not name the skill. Use `code-review` for diff-level code quality; this is cross-cutting operational readiness. Never edits code unprompted.
---

# Ship It

Audit whether a change can be operated safely in production. Diff quality, dead code and test coverage belong to [`code-review`](../code-review/SKILL.md). If the request is ambiguous (a bare "ready to ship?" over uncommitted edits), ask once which of the two they want.

This is an audit: produce the report, then ask before changing any code.

## Evidence

- **PASS** needs a `file:line` and the probe that produced it: the search pattern and path, the file you read, or the command you ran.
- **GAP** covers everything unproven. Label it `couldn't verify`, `not checked`, or `no evidence found at <path>`. Partial credit is a GAP that names the unmet clause ("structured logs verified, PII sweep not run").
- **N/A** needs a fact about this scope and the probe behind it ("no files under `migrations/` in `git diff --stat`"), not a guess from the project type.
- Dashboards, runbooks and rollout plans usually live outside the repo, so ask the user. Their answer is a probe, written as "user confirmed" so nobody mistakes it for something you observed. An unanswered question stays a GAP.
- A sub-agent's result counts only when it names its own probes and citations.

## Workflow

### Phase 1 — Name the unit being shipped

The scope is a PR or branch, a feature flag (the code it gates), a release tag (diff from the previous tag), or a module. Ask if it isn't clear; auditing a whole repo gives nothing anyone can act on. Take the base from the PR (`gh pr view --json baseRefName`), else `git merge-base HEAD <default-branch>`. If a name or base doesn't resolve, stop and ask rather than fall back to `main`.

State the scope in one line: *"Auditing branch `feat/billing-v2` against base `main` — 14 files changed."*

### Phase 2 — Audit the 10 categories

The list is fixed. A category passes only when every clause that applies to the scope has evidence. Hand a category to an `Explore` sub-agent when it needs more than 3 searches; without sub-agents, search inline.

| # | Category | What good looks like |
| --- | --- | --- |
| 1 | **Logging** | Structured logs with a request id inherited from upstream; sensible levels; errors logged with stack and context; no secrets or PII in log arguments. |
| 2 | **Error handling** | Each failure mode handled; nothing swallowed; safe messages for users; retry with backoff on external calls, and idempotency wherever there is a retry. |
| 3 | **Telemetry** | A counter and a latency histogram for each new or changed external boundary (handler, consumer, job, outbound call); trace context propagated; dashboards and alerts updated (ask). |
| 4 | **Feature flags** | New behavior gated; an owner; a documented production default, normally `off`; a ramp and removal plan (ask if the PR doesn't say). |
| 5 | **Migrations** | The deployed code tolerates both old and new schema for at least one release; a backfill plan for added columns; runtime estimated at production size. Treat a table of unknown size as large, and say so. |
| 6 | **Rollback strategy** | Redeploying the previous artifact, or turning the flag off, reverts the change; migrations ship separately from the code that needs them; a runbook line. |
| 7 | **Secrets** | None in code, config or logs; new variables exist in the secret store (Terraform, Helm values or similar), not only in `.env.example`; a documented rotation path. |
| 8 | **Local-first storage** | Offline behavior defined; a conflict rule for sync; a schema version in the local store and an upgrade path from older clients. N/A for pure server code. |
| 9 | **Auth** | Every new route or screen checks authorization, not only login; the resource is loaded scoped to the session's identity and tenant, never to a client-sent id. |
| 10 | **Update strategy** | How users get the version is named and tested. Web: hashed assets and the service-worker update. Desktop: a signed update channel and the right manifest. Mobile: store review time, and a minimum-version check in the backend for breaking API changes. CLI or SDK: a major bump for breaking changes. |

[`migration-safety`](../migration-safety/SKILL.md) and [`security-review`](../security-review/SKILL.md) (if installed) go deeper on 5 and 9 when a finding needs it.

### Phase 3 — Produce the report

```markdown
# Ship-It Report — <scope>

## Blocking
- **<category>:** <one-line problem> — `<file:line>` or `no evidence found at <path>`

## Should-fix (non-blocking)
- **<category>:** <one-line problem> — `<file:line>`

## N/A
- **<category>:** <one-line reason grounded in the scope> (probe: `<what established it>`)

## Passing
- **<category>:** <one-line evidence> — `<file:line>` (probe: `<search / file read / command / user answer>`)
```

A Passing line should let someone rerun the probe and land in the same place: `**Logging:** new invoice paths log through the structured logger with a request ID — src/billing/invoice.ts:31 (probe: grep -n "logger\." src/billing/ → 6 call sites, all pass ctx.reqId; secret or PII arguments → 0 hits)`.

**Blocking** is any of these; everything else is should-fix, including a missing dashboard or runbook line:

- Secrets in code, logs or committed config.
- Missing authorization on a new endpoint or screen.
- A destructive migration with no rollback plan.
- No way to disable the new behavior in production (no flag, no quick revert).
- No update strategy at all for the artifact type.

Each of the ten categories appears exactly once, under its most severe result. One you didn't audit is a GAP labeled `not checked`, and it is Blocking when it could hide one of the items above.

### Phase 4 — Offer to fix

Ask: *"Want me to draft fixes for the blocking items, or stop at the report?"* Wait for a clear go-ahead. If shipping is deferred, [`handoff`](../handoff/SKILL.md) (if installed) can carry the report into the next session.
