# Scenario Flows & Hard Constraints

For `workflow-orchestrator` schema v2 light/standard, numbered lists identify relevant concerns—satisfy them concisely without fabricating unnecessary phase artifacts. Strict and legacy retain required phases and handoffs, marking inapplicable phases with factual reasons.

## Scenario 1: Greenfield

1. Requirement scoping → MVP definition (`checklists.md` Requirement)
2. Tech stack + DB design → DDL + API contract (`checklists.md` Architecture)
3. Core API implementation → invoke `/coding-tactics` (`checklists.md` Backend)
4. Page implementation → invoke `/coding-tactics` (`checklists.md` Frontend)
5. Deploy config → deploy commands + health check (`checklists.md` DevOps)

Constraints:
- Cut "might be useful later" features; MVP means minimum viable.
- Prefer boring, reliable tech the team knows.
- State understanding and proposed approach before writing code at each phase.

## Scenario 2: Feature Iteration

1. Requirement clarification → scope boundary and data source
2. Solution design → impact analysis + approach summary
3. Implementation → invoke `/coding-tactics` (surgical changes only)
4. Self-verification → verification commands; invoke `/qa-suite` for integration/E2E when applicable

Constraints:
- List affected files/modules before editing; never expand scope beyond that list.
- New DB fields require defaults and a migration plan.
- Reuse existing components and APIs; never duplicate logic.

## Scenario 3: Bug Fix

1. Classify bug type (`bug-fix-modes.md`)
2. Reproduce + collect full error/logs/stack; read code first
3. Hypothesis (specific `file:line` + evidence) before touching code
4. Surgical fix (bisect mode for regressions; pause and confirm scope if ≥5 files)
5. Blast sweep: grep pattern signature across repo (excluding generated/vendored), classify each match (`same bug` / `safe (why)` / `unsure`)
6. Verify via runtime evidence ladder (source trace → repro → logs/state → build/test → real runtime check for UI) + red-green regression guard for recurring bugs (revert fix → watch new test fail → restore → watch pass; record the red run)

Constraints:
- Read `bug-fix-gotchas.md` before forming the first hypothesis.
- Stop after **3 failed hypotheses** and hand off (symptoms, ruled-out hypotheses, evidence, unknowns, next steps).
- Same symptom after a fix = hypothesis disproven; re-read from scratch, do not stack patches.
- After ≥2 failed fixes, explicitly reconsider the overall approach.
- Disclose side effects and upstream bugs; never paper over upstream issues silently.

Output after fix:
```text
Status:            resolved / resolved with caveats: [what] / blocked on: [what]
Root cause:        [what was wrong, file:line]
Fix:               [what changed, file:line]
Sibling sweep:     [N same-shape sites checked, N fixed / none found / not applicable]
Confirmed:         [evidence that proves the fix]
Regression guard:  [test file:line] or [none, reason]
Verification:      [repro command] → [expected result]
```

## Scenario 4: Refactor / Optimization

1. Quantify current state (perf data, LOC, dependency graph)
2. Target state + step-by-step plan + rollback strategy
3. Incremental, independently committable/revertible steps
4. Regression verification proving behavior unchanged

Constraints:
- Confirm test coverage exists before refactoring; never change external behavior.
- Performance claims require before/after measurements.

## Scenario 5: Deploy

1. Environment config via env vars (isolated per env)
2. Build command + artifact confirmation
3. Deploy command + DB migration (with down-migration/rollback)
4. Health check verification + monitoring recommendations

Constraints:
- Never hardcode environment detection in code.
- DB migrations must include rollback.
- First-time deployment must include monitoring and alerting recommendations.
