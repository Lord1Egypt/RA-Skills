# Illustrative Full Loop Walkthrough (Order Cancellation & Inventory Restoration)

> **Illustrative example only — not active state.** No repository was modified,
> no commands were executed, and all IDs, hashes, and outputs below are
> fictional illustrations showing the minimal valid shape of a Single-Loop Full
> Loop run with critical-path scheduling, early vertical-slice integration,
> scoped Rework, Closure, and cross-session Checkpoint recovery.

## 1. Mode Selection & Minimal Artifact Subset

- **Problem:** Add idempotent order cancellation that transitions an order from
  `paid` to `cancelled` and restores reserved inventory atomically without
  double-restocking on repeated requests.
- **Mode Gate:** High Product Risk (inventory integrity + idempotency) AND real
  Coordination Necessity (shared contract across `orders` and `inventory`,
  independent Review, and staged cross-session handoff) -> **Full Loop Mode**
  (Single-Loop subset: omit Phase 5 Project Finalization templates).
- **Governing ADR:** `docs/adr/ADR-002-idempotent-order-cancellation.md`
  (referenced identically in `LOOP-CONTRACT.md`, Task Contracts, and Review).

## 2. Critical-Path Task DAG & Surgical Ownership (`LOOP-CONTRACT.md`)

Pre-delegation Brooks's Law check:
- **Critical-path unblocker:** `TASK-001` (shared cancellation event/idempotency
  contract + core state transition) unblocks both inventory restoration and
  end-to-end integration.
- **Ownership:** Single Worker owns the tightly coupled `orders` + `inventory`
  core transaction (`TASK-001` -> `TASK-002`); independent Reviewer judges the
  integrated result (one Reviewer covering all four axes + Data/Concurrency
  depth — four axes do NOT require four separate Agents).

```text
TASK-001 (contract + core state transition, status=integrated)
   -> TASK-002 (inventory restoration + early vertical slice, status=integrated)
      -> Integration Barrier + Four-Axis Review
         -> FINDING-001 (major: duplicate cancel request double-restocked SKU)
            -> TASK-002-R1 (scoped rework + regression test) -> Reverification
               -> LOOP-CLOSURE + root CHECKPOINT.md
```

## 3. Minimal Authoritative Ledger Excerpts

### `.looppilot/LOOP-MAP.md` (owns Loop status)

```markdown
| Complete | Loop ID | Title | Status | Depends On | Contract | Closure | Commit Required | Commit Authorized | Commit Result | Checkpoint |
|---|---|---|---|---|---|---|---|---|---|---|
| [x] | LOOP-001 | Idempotent Order Cancellation | closed | none | approved | accepted | no | no | not-created-not-required | ready |
```

### `.looppilot/loops/LOOP-001/TASK-LEDGER.md` (owns Task status/owner/revision)

```markdown
| Task ID | Title | Type | Mandatory | Status | Worker | Revision | Dependencies | Delivery | Review Readiness | Rework Of |
|---|---|---|---|---|---|---|---|---|---|---|
| TASK-001 | Lock cancellation contract & ADR-002 | contract | yes | integrated | worker-a | 1 | none | DEL-001 | passed | none |
| TASK-002 | Core cancel + inventory vertical slice | implementation | yes | integrated | worker-a | 1 | TASK-001 | DEL-002 | passed | none |
| TASK-002-R1 | Enforce idempotency guard on repeat cancel | rework | yes | integrated | worker-a | 2 | TASK-002 | DEL-003 | passed | TASK-002 |
```

### `.looppilot/loops/LOOP-001/FINDING-LEDGER.md` (owns Finding status/severity)

```markdown
| Finding ID | Category | Severity | Status | Reviewer | Affected Task | Rework Task | Decision | Verification | Duplicate Of |
|---|---|---|---|---|---|---|---|---|---|
| FINDING-001 | concurrency | major | closed | reviewer-1 | TASK-002 | TASK-002-R1 | fixed | verified in REVIEW-002 | none |
```

## 4. Early Vertical Slice Catching a Compositional Defect

- Isolated unit tests passed for `orders.cancel()` and `inventory.restock()`.
- Running the early end-to-end flow (`cancel_order(order_id)` twice in sequence)
  caught `FINDING-001` (`major`): the second call saw `status == cancelled` in
  `orders` but still emitted a restock call to `inventory`, doubling stock.
- Supervisor triaged `FINDING-001` and opened scoped Rework `TASK-002-R1`;
  Worker added a failing red-green regression test for repeated cancellation,
  guarded restock strictly on the `paid -> cancelled` transition, and observed
  all tests pass.
- Reviewer independently verified `TASK-002-R1` in `REVIEW-002` (all four axes
  `pass`), allowing the Integrator to mark `FINDING-001` `closed` and proceed
  to `LOOP-CLOSURE.md`.

## 5. Minimal `LOOP-CLOSURE.md` Lifecycle Consistency Snapshot

```markdown
| Assertion | Authority | Projection | Expected | Observed | Consistent |
|---|---|---|---|---|---|
| Project.status | PROJECT.md | authoritative-only | active | active | yes |
| Loop[LOOP-001].status | LOOP-MAP.md | authoritative-only | closed | closed | yes |
| Task[TASK-001].status | TASK-LEDGER.md | authoritative-only | integrated | integrated | yes |
| Task[TASK-002-R1].status | TASK-LEDGER.md | authoritative-only | integrated | integrated | yes |
| Finding[FINDING-001].status | FINDING-LEDGER.md | authoritative-only | closed | closed | yes |
| Integration.decision | INTEGRATION-RECORD.md | authoritative-only | pass | pass | yes |
| Review.Spec | REVIEW-REPORT.md | authoritative-only | pass | pass | yes |
| Review.Standards | REVIEW-REPORT.md | authoritative-only | pass | pass | yes |
| Review.ImplementationQuality | REVIEW-REPORT.md | authoritative-only | pass | pass | yes |
| Review.VerificationEvidence | REVIEW-REPORT.md | authoritative-only | pass | pass | yes |
| Closure.decision | LOOP-CLOSURE.md | authoritative-only | accept | accept | yes |
```

*(In a real active Loop, include all required assertions from
`.looppilot/full-loop/LOOP-CLOSURE-TEMPLATE.md`, including every non-None
Task's `owner`/`revision`, Finding's `severity`, `Git.current_boundary`, and
`Checkpoint.*` rows.)*

## 6. Cross-Session Resume From Root `CHECKPOINT.md`

When a later session opens to start `LOOP-002` (deferred webhook adapter):

1. Read root `CHECKPOINT.md` first — note `Loop ID: LOOP-002` and `- Resume item: TASK-003`.
2. Revalidate current `git status`, `git rev-parse HEAD`, current user
   authorization (never inherit prior commit/push authority), and `LOOP-MAP.md`.
3. Confirm `LOOP-001` files and tests remain green without re-executing
   `TASK-001`–`TASK-002-R1`.
4. Proceed directly into `LOOP-002` under current authorization.
