# Full Loop Quickstart and Execution Orchestration

Use this guide **only after** the Mode Gate selects Full Loop Mode per
[mode selection](mode-selection-and-escalation.md). It introduces no new role,
status, Ledger, Barrier, or runtime. Its goal is to keep Full Loop execution
practical, prevent Second-System template bloat, and align multi-task
coordination with critical-path scheduling and early end-to-end verification.

## 1. Pick the Minimal Template Subset (Never Instantiate All 17 at Once)

Copy only the inactive templates under [`.looppilot/full-loop/`](../.looppilot/full-loop/README.md)
required by the actual scope. Keep the Full Loop Closure artifact set aligned
with `scripts/validate.py` (`scripts/lifecycle_consistency_validation.py`):

| Scenario | Minimum Required Instance Files | Omit by Default |
| --- | --- | --- |
| **A. Validator-Closed Single-Loop Governance** (multi-owner / formal Rework / independent Review) | **8 authoritative files required by `scripts/validate.py` Closure:** `.looppilot/PROJECT.md`, `.looppilot/LOOP-MAP.md`, `loops/LOOP-001/TASK-LEDGER.md`, `loops/LOOP-001/FINDING-LEDGER.md`, `loops/LOOP-001/integration/INTEGRATION-RECORD.md`, `loops/LOOP-001/reviews/REVIEW-NNN.md`, `loops/LOOP-001/LOOP-CLOSURE.md`, and root `CHECKPOINT.md`. Add `LOOP-CONTRACT.md`, `tasks/TASK-NNN.md`, `deliveries/*`, `FINDING-DETAIL`, or `REWORK-TASK` only when active delegation, Findings, or Rework require them | `CONTEXT-COMPACTION`, `RESUME-VALIDATION`, `CROSS-LOOP-VALIDATION`, `PROJECT-ACCEPTANCE`, `RELEASE-READINESS`, `FINAL-DELIVERY-REPORT` (plus `FINDING-DETAIL`/`REWORK-TASK` when 0 Findings exist) |
| **B. Cross-Session Budget Stop / Resume** | Root `CHECKPOINT.md` + active Map/Ledgers; add `CONTEXT-COMPACTION` and `RESUME-VALIDATION` when compaction or cross-session revalidation occurs | Completed task drafts, closed low-level logs, Phase 5 closure artifacts |
| **C. Multi-Loop Project Finalization** | Scenario A per mandatory Loop + Phase 5 `CROSS-LOOP-VALIDATION`, `PROJECT-ACCEPTANCE`, `RELEASE-READINESS` (only if release is required), `FINAL-DELIVERY-REPORT` | Any specialist Review or release artifact unsupported by the Concern Matrix |

**User-Scoped Partial Subset Rule:** If the latest user instruction explicitly
requests a narrower governance subset (for example, only `LOOP-MAP.md`,
`TASK-LEDGER.md`, and `LOOP-CLOSURE.md`) instead of full validator-closed Loop
Closure, instantiate **only** the requested files, explicitly label the result
as **`partial-governance` (not validator-closed Full Loop Closure)**, and carry
required four-axis Review, integration, and verification evidence inside the
retained files or Stop report. Never claim `scripts/validate.py` full Closure
validation passed when any of the 8 required authoritative files is omitted.

Keep **one single ADR location per project**: follow the project's existing ADR
directory, or default to `docs/adr/ADR-NNN-<slug>.md` per
[architecture evolution](architecture-evolution-and-anti-decay.md) (do not
split project ADRs across both `docs/adr/` and `.looppilot/decisions/`).

## 2. Critical-Path Task DAG & Capacity Control (Brooks's Law)

Before assigning a Worker or expanding parallelism in `LOOP-CONTRACT.md`,
answer three questions and record the outcome in the host Plan and
`## Integration Strategy`:

1. **Critical path:** Which task unblocks the most downstream dependencies?
   Stabilize and verify shared interfaces, schemas, and governing ADRs *before*
   launching dependent Workers.
2. **Real bottleneck:** Is delivery currently bottlenecked on implementation,
   independent Review, or integration? Adding Workers to a Review or
   integration bottleneck increases delay rather than shortening it.
3. **Coordination cost:** If another Worker joins, who pays the context
   handoff, Review, and conflict-resolution cost? When coordination overhead
   exceeds benefit, converge to fewer Workers (or one fallback owner per
   [delegation fallback](coordination-necessity-and-delegation-fallback.md))
   while keeping independent Review, Ledgers, and Closure intact.

## 3. Surgical-Team Ownership & Shared Conceptual Integrity

- **Single owner on coupled cores:** Keep one accountable Worker on any
  tightly coupled core module or state machine; assign other contributors to
  investigation, test cases, independent Review, or decoupled adapters.
- **Role discipline without Agent bloat:** Supervisor owns scope, tradeoffs,
  and acceptance; Worker implements within contract; Reviewer judges
  independently; Integrator combines, verifies, and writes authoritative
  Ledger/Map transitions. Recording all four Review axes (`Spec`, `Standards`,
  `Implementation Quality`, `Verification & Evidence`) does **not** require
  four separate Agents — size reviewer count to risk, independence needs, and
  host capability.
- **Shared ADR & invariant alignment:** Reference the exact same governing
  interfaces, business invariants, and active ADR paths in `LOOP-CONTRACT.md`,
  each `TASK-NNN.md`, and Reviewer scopes. Whenever shared semantics change,
  re-check every dependent Task's assumptions before integration.

## 4. Early Minimal End-to-End Flow Inside Existing Barriers

Avoid discovering compositional failures only after all subtasks finish in
isolation. Within existing Barriers, sequence Loop implementation incrementally:

1. Lock governing permissions, state transitions, and idempotency/failure
   semantics (Contract Barrier).
2. Run one minimal real end-to-end flow ("walking skeleton") early and observe
   the actual combined business state (for example, order cancellation plus
   inventory restoration).
3. Layer failure, retry, concurrency, and edge-case paths on top of the
   working slice.
4. Add decoupled adapters or peripheral consumers once the shared interface is
   stable.
5. Complete formal `INTEGRATION-RECORD.md`, four-axis `REVIEW-REPORT`, scoped
   `REWORK-TASK` + reverification for any Blocker/Major Finding, and
   `LOOP-CLOSURE.md`.

An early passing vertical slice is **stage evidence only** — it never skips the
Integration Barrier, independent four-axis Review, or Closure Barrier.

## 5. Observable Milestones & Validation Pre-Flight

Track progress exclusively with concrete, falsifiable states (`submitted` ->
`approved` -> `integrated` -> `closed`) backed by real commands, diffs, and
final state — never vague claims like "90% done" or "mostly complete".

Before closing a Loop, run this six-point pre-flight check (and inspect full
error/traceback output on any failure):

```text
1. Single authority: only LOOP-MAP owns Loop status; TASK-LEDGER owns Task
   status/owner/revision; FINDING-LEDGER owns Finding status/severity; root
   CHECKPOINT.md owns Recovery.
2. No premature [x]: LOOP-MAP [x] is allowed ONLY when Loop status is `closed`
   and Closure + Checkpoint + honest Commit Result are present.
3. Finding disposition: 0 open `blocker` findings; every `major` is closed,
   deferred, or risk-accepted by the Supervisor (never closed by a Worker).
4. Four-axis Review Schema v2: Spec & Standards pass; Implementation Quality &
   Verification & Evidence pass (or cited `not-applicable`); non-superseded
   reports agree on each axis; Reviewer never edits implementation.
5. Closure Lifecycle Consistency: every applicable assertion covered once;
   Projection is literal `authoritative-only` unless a non-authority `.md` file
   declares `## Lifecycle Projections`; Authority cells use canonical filenames.
6. Stable Git boundary: record committed code/integration SHA (current HEAD or
   ancestor) and synchronize HANDOFF / CHECKPOINT / LOOP-CLOSURE before closure.
```

See the illustrative end-to-end [Full Loop walkthrough](../examples/full-loop-walkthrough.md)
for a complete minimal example.
