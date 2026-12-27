---
name: test-plan
description: >-
  Pre-production test plan and coverage audit for a feature, branch, or PR - the test-side complement to code-review (diff quality) and ship-it (release safety). Classifies the surfaces a change touches and applies a fixed 20-type pre-production matrix, from unit, contract and regression tests to property-based, fuzz, performance and threat modeling, marking each Required / Recommended / N-A by surface, never by taste. Plan mode lists the tests to write in risk order before any code exists; audit mode reports each Required type covered, with the test's run quoted, or missing. Zero missing is a valid outcome. Never edits code unprompted. Use this skill whenever the user says "test plan", "test strategy", "what tests do I need", "which tests should I write", "pre-production checklist", "am I missing tests", "test coverage audit", or asks what to test before merging - even if they don't name the skill. Not for diff-level quality (code-review), writing the tests (write-tests), or release safety (ship-it).
---

# Test Plan

Decide which tests a change owes. **Plan mode**, before the code exists, lists what to write and in what order. **Audit mode**, before merge, reports what exists and what is missing. On a branch with code, "is this tested?" means audit; for something unbuilt or half-built, plan. Ask once if it isn't clear.

The output is a list or a report. Don't write tests or edit code until the user says so. Flags, canary, rollback, monitoring and secrets are the release half and belong to [`ship-it`](../ship-it/SKILL.md).

## Evidence

- **Covered** needs the test's `file:line`, the command that runs it and its quoted summary: `tests/contracts/invoices.test.ts:18 — npm test -- contracts → "12 passed, 0 failed"`. A test you found but didn't run is `not run`. A type with no test is `missing — no test found at <path>`.
- **N-A** needs a fact about this scope and the probe behind it ("`git diff --stat` shows no files under `src/components/`"), not "backend project".
- Zero missing is a valid result. A missing Recommended type is a suggestion and never blocks, but it is always listed so the user can decide.

## Workflow

### Phase 1 — Scope and surfaces

Name the unit: a PR, branch, tag or module. Take the base from `gh pr view --json baseRefName`, else `git merge-base HEAD <default-branch>`; if neither resolves and no diff file was supplied, stop and ask. A diff or patch file the user hands you is itself the scope: its files are the changed set and there is no base to resolve, so say so instead of hunting for a checkout. State the scope in one line: *Planning tests for `feat/billing-v2` against `main` — 14 files changed.*

Then list the surfaces touched, with the file that shows each. The surfaces decide what is Required.

| Surface | Signs in the diff |
|---|---|
| **Logic** | pure functions, algorithms, parsers, formatters, money math, date math |
| **API** | routes, handlers, RPC, request/response types, validation schemas, status codes |
| **Data** | migrations, models/ORM, queries, seed scripts |
| **UI** | components, screens, navigation, styles with behavior — web, desktop, or mobile |
| **Auth** | authn/authz, sessions, tokens, tenant scoping, permissions |
| **Integration** | third-party API client, webhook handler, queue consumer, file I/O |
| **Infra** | config, env vars, Dockerfile, deploy scripts, workflow/automation definitions, cron jobs |
| **Money** | pricing, billing, invoices, currency, totals, tax, allocation |
| **SDK** | exported library API, CLI commands, anything consumers import |
| **AI** | LLM call, prompt template, tool schema, agent loop, retrieval, eval |

Read the stack from the manifests and CI files and use the tools the repo already has. Commands per stack: [references/stack-tooling.md](references/stack-tooling.md).

### Phase 2 — Apply the 20-type matrix

Mark each row Required, Recommended or N-A. Plan mode names the concrete test; audit mode finds the evidence. The list is fixed.

**Tier 1 — Required for every change**

| Type | The test | Covered means |
|---|---|---|
| **Static analysis** | typecheck on the changed files | a clean run quoted |
| **Lint** | linter on the diff | run quoted, and no new suppression without a stated reason |
| **Unit** | one test per behavior at the seam | test `file:line` + run |
| **Functional** | the behavior through its public interface: handler, store action, CLI command | a test that calls the interface, not internals |
| **Coverage** | a tripwire, not a percentage target: the *changed* lines no test reaches | those lines listed with a verdict per cluster: tested elsewhere / decision / gap |
| **Smoke** | the thing boots and answers its entry point | smoke script or CI job + last run quoted |
| **Acceptance** | each criterion in the ticket or brief, at the highest seam | one test per criterion, named after it |

**Tier 2 — Required when the condition holds, otherwise N-A with its probe**

| Type | Required when | The test | Covered means |
|---|---|---|---|
| **Component** | UI | accessible output and interactions | `file:line` + run |
| **UI/UX (E2E)** | a user flow changes | one E2E per critical path; unit, component and functional tests carry the rest | spec `file:line` + run + the red-capable proof quoted |
| **Usability** | new UI or changed UX | a manual pass against the design | PR note "manual: checked against <mock>" |
| **Contract** | API / Integration / SDK shape changes; AI tool schema | consumer-driven contract, or a schema snapshot both sides validate | `file:line` + the check that fails on drift, run |
| **Regression** | bug fix; prompt change (AI) | the failing test that reproduces the bug, before the fix; eval cases per prompt change | test named after the issue + its red run quoted |
| **Property-based** | Logic with invariants: parser, serializer, round-trip, Money math, allocation | generated inputs against named invariants | `file:line` + invariants + run |
| **Fuzz** | untrusted input boundary: upload, webhook, user file, tool args | a fuzz target or malformed-input suite | fuzz file or CI job + run |
| **Performance** | hot path, API latency, list rendering, a new query | a budget and a test asserting it | `file:line` + the budget + run |
| **Benchmark** | a hot path's implementation changed | before/after numbers in the PR | bench file + both numbers |
| **Penetration** | Auth, Money, new public surface | dependency audit + authz probe | scan summary quoted, otherwise `not checked` |
| **Threat model** | Auth, Money, Integration, new Data store | assets, actors, entry points, abuse cases | the PR or docs section cited |

**Tier 3 — Recommended or N-A**

| Type | Recommended when | Otherwise |
|---|---|---|
| **Mutation** | critical Logic (Money, Auth, parsing): run the tool on the changed module and review surviving mutants | N-A |
| **Formal verification** | a protocol: crypto, consensus, a serialization-format spec | N-A — "application code, no protocol to prove" |

### Phase 3 — Produce the report

```markdown
# Test Plan — <scope>            (audit mode: # Test Coverage Audit — <scope>)
Mode: plan | audit
Surfaces: <list> — <file that established each>
Stack detected: <from which file>

## Required — missing            (audit)   /   ## Write, in this order   (plan)
1. **<Type>** — <the test, one line> — <missing: no test found at <path> | found, not run>

## Required — covered            (audit only)
- **<Type>** — <test file:line> (<test name>) — <command> → "<summary line>"

## Recommended — not done
- **<Type>** — <why it's worth it>

## N-A
- **<Type>** — <reason grounded in the scope> (probe: <what established it>)

## Skills used
| Skill | Predicate | Probe | Result | Section applied |
|---|---|---|---|---|

Verdict: <n Required types missing — merge after they exist | nothing required is missing — run ship-it for the release half>
```

All 20 types appear, each in one bucket. One you couldn't assess goes under Required — missing as `not checked`.

Plan mode orders by risk: Regression (locks the bug), Contract (locks the interface), Property-based (locks the invariants), Unit and Functional, Coverage, Smoke, then the rest.

### Phase 4 — Hand off

- Plan: *"Hand this list to `write-tests` and start with the regression test?"*
- Audit with Required types missing: offer to write them, and wait for a go-ahead.
- Audit with nothing missing: *"`test-plan` is clear. Run `ship-it` for the release half."*

## Skill routing table

Probe with `ls skills/<name>/SKILL.md .claude/skills/<name>/SKILL.md ~/.claude/skills/<name>/SKILL.md 2>/dev/null`, or the Skill tool's listing. If the skill is present, open it and cite the section you applied in Skills used. If not, use the fallback and mark it `absent`.

| Phase | Skill | Use it when | If absent |
|---|---|---|---|
| 1 | [`api-contract-review`](../api-contract-review/SKILL.md) | API / Integration / SDK shape changed → the Contract row's evidence | Diff the consumer-visible surface (`git show <base>:<file>` against the working tree); cite each removed, renamed or retyped field |
| 2 | [`security-review`](../security-review/SKILL.md) | Auth, Money or new public surface → the Penetration and Threat model rows | Who can call it, what they reach, what they shouldn't; each finding with an attack path |
| 2 | [`migration-safety`](../migration-safety/SKILL.md) / [`sql-review`](../sql-review/SKILL.md) | Data surface (`migrations/`, `.sql`) | Check destructive DDL, locks, deploy order both ways, and rollback |
| 2 | [`e2e-verify`](../e2e-verify/SKILL.md) (web) / [`maestro-mobile-test`](../maestro-mobile-test/SKILL.md) (native) | A UI flow changed and a browser or device is reachable | Mark E2E `not run: <reason>` |
| 2 / 4 | [`write-tests`](../write-tests/SKILL.md) | The user says to write the tests | Write each one red-first and quote both runs |
| 4 | [`ship-it`](../ship-it/SKILL.md) | The audit is clear and the change is going to production | Check kill switch, rollback, error tracking and dashboards in a separate section |
| 4 | [`code-review`](../code-review/SKILL.md) | The user asks about diff quality | Out of scope here; say so |

The 20 types are the pre-production half of Cindy Sridharan's testing diagram. The testing-in-production half maps to `ship-it`.
