# Protocol Modes and State Sources

Process depth MUST be proportional to task complexity, risk, and recovery needs.
LoopPilot preserves compact shared-state execution as Lightweight Mode alongside
the formal Full Loop Mode templates (kept inactive until coordination requires
them, without migrating active state, creating a fictional Loop, or implementing
a workflow runtime).

Mode selection follows [Mode Selection and Escalation](mode-selection-and-escalation.md)
and [Protocol Load Profiles](protocol-load-profiles.md) (see
[Protocol Constitution](protocol-constitution.md) for canonical ownership). The
Supervisor decides before implementation; the Integrator records. Mode Selection
owns neither Project Status nor Loop Status.

## Lightweight Mode

Lightweight Mode is appropriate for bounded work safely expressed by one owner
plus bounded review, with no coordination need requiring Full Loop. High Product
Risk or specialist review alone does not disqualify it: risk determines the minimum
review, validation, and evidence depth. It continues to use:

- .looppilot/STATE.md for a compact parent summary;
- .looppilot/HANDOFF.md for unfinished recovery facts;
- .looppilot/DECISIONS.md for durable decisions;
- .looppilot/DELEGATION.md for active assignment coordination;
- .looppilot/CHECKLIST.md when a complex parent goal needs a stable index; and
- .looppilot/tasks/ for Task Contracts and review results.

For an intentional intermediate stop that leaves work for a later session, the
existing owner acting as Supervisor/Integrator MUST persist root `CHECKPOINT.md`
using the [Lightweight minimum](full-loop-checkpoint-and-context-recovery.md#lightweight-minimum).
It references the accessible native Plan and actual scoped files. It does not add
Full Loop entities or change mode, status ownership, review, or future authority.

A simple task MUST NOT be escalated merely because Full Loop artifacts exist in the
specification. Protocol overhead MUST remain lower than its engineering value.
The provisional Lightweight target is four to seven artifacts. File count is
supporting evidence only. A Major or Blocker, hard risk trigger, contract drift,
or material budget growth requires a stop and ordered mode reassessment, not a
direct mode switch. Required reviews, checks, and budget-stop controls remain.

## Full Loop Mode

Full Loop Mode is appropriate when coordination requires multiple independently
accepted Loops or implementation owners, non-trivial integration ordering, formal
Rework, or active recovery that one owner plus bounded review cannot safely express.
Specialist Reviewers and high security, data, or operational risk set review depth;
they do not independently select Full Loop.

Its target structure is:

```text
CHECKPOINT.md
docs/adr/
`-- ADR-001-<slug>.md          (project ADR default; reuse existing project ADR dir first)
.looppilot/
|-- PROJECT.md
|-- LOOP-MAP.md
`-- loops/
    `-- LOOP-001/
        |-- LOOP-CONTRACT.md
        |-- TASK-LEDGER.md
        |-- FINDING-LEDGER.md
        |-- tasks/
        |-- deliveries/
        |-- reviews/
        |-- integration/
        `-- LOOP-CLOSURE.md
```

These are target artifact types, not current active instances. The
[Full Loop migration plan](full-loop-migration-plan.md) stages their introduction.

Phase 2 templates live under
[`.looppilot/full-loop/`](../.looppilot/full-loop/README.md). Their status enums,
transition semantics, completion projection, and role boundaries are defined in
[Full Loop contracts and authoritative Ledgers](full-loop-contracts-and-ledgers.md).

## Mode Selection

```mermaid
flowchart TD
    S["Assess Product Risk from outcome and boundaries"] --> R["Set minimum review validation and evidence depth"]
    R --> Q{"Coordination required?"}
    Q -->|No| L["Use Lightweight or applicable non-Full-Loop path"]
    Q -->|Yes| F["Use Full Loop Mode target protocol"]
    L --> P["Keep ceremony proportional"]
    F --> C["Define authoritative contracts, Ledgers, Closure, and Checkpoint"]
```

The Supervisor selects the mode after understanding the user problem and relevant
engineering concerns. A mode change is a scope and recovery decision, not an
automatic response to file count, risk alone, or specialist presence. Follow the
[ordered reassessment](mode-selection-and-escalation.md#authority-and-timing) on
new evidence; risk-only changes preserve mode unless coordination independently
requires a change.

## Full Loop Sources of Truth

| State or fact | Single source of truth |
|---|---|
| Project Scope | PROJECT.md |
| Loop list and Loop status | LOOP-MAP.md |
| Task status, owner, and revision | Current Loop TASK-LEDGER.md |
| Finding status and severity | Current Loop FINDING-LEDGER.md |
| Current recovery entry | Root CHECKPOINT.md |
| Detailed Task content | tasks/TASK-XXX.md |
| Worker Delivery content | deliveries/* |
| Reviewer judgment | reviews/* |
| Integration facts | integration/INTEGRATION-RECORD.md |
| Final Loop result | LOOP-CLOSURE.md |
| Architecture decisions | Project ADR dir (default `docs/adr/ADR-NNN-<slug>.md`; legacy `.looppilot/decisions/` only if already adopted) |

Detailed artifacts MUST NOT independently maintain authoritative state owned by a
Ledger or map. A Checklist is a procedure projection, not a second Task or Finding
state source. A necessary copied value is a derived projection that records its
authority and Git boundary; otherwise supporting artifacts reference authority.
The [projection format](lifecycle-authority-and-derived-projections.md#projection-format)
defines the exact Authority cell to use.

## Native Plan and Persisted State

The host-native Plan owns detailed execution order for the current context.
Markdown artifacts carry the minimum durable state needed across context changes.
They do not copy the whole Plan or conversation.

Observed Git, test, build, and tool facts override stale Markdown claims. The
Supervisor owns the business decision behind a state change. The Integrator writes
the authorized transition to the single source of truth and updates projections.

Full Loop Mode MUST have one authoritative source each for Task, Finding, and
Checkpoint state. Context recovery reads current instructions, repository facts,
Closure and Checkpoint artifacts, and then the relevant contracts; it MUST NOT
depend on replaying a complete conversation.

Execution Infrastructure Incidents such as 429, timeout, no-output Worker,
dependency outage, host compaction, or packaging failure are recorded separately
from Product or Protocol Findings unless defect evidence proves otherwise.

The Context Compaction Manifest selects Must Load, Load On Demand, and Must Not Load
by Default material but owns no status. The Resume Validation Report records current
reality checks and corrections but owns no Recovery state. Handoff and Checklist
remain projections. The [Phase 4 protocol](full-loop-checkpoint-and-context-recovery.md)
defines how these artifacts defer to the single root `CHECKPOINT.md`.

## Project Closure Evidence Sources

Phase 5 keeps Project Scope and Project status in `PROJECT.md`. Cross-Loop
Validation stores integrated evidence, Project Acceptance stores the Supervisor's
decision, Release Readiness stores preparation evidence, and the Final Delivery
Report summarizes the result for recipients. Project Findings route to a target
Loop `FINDING-LEDGER.md`; `CHECKPOINT.md` remains the Recovery authority. These
artifacts are inactive templates and projections, not status owners or runtime
operations. Lightweight work does not incur them. See the
[Phase 5 protocol](project-closure-and-final-delivery.md).
