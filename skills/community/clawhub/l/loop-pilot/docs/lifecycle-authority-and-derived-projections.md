# Lifecycle Authority and Derived Projections

LoopPilot keeps lifecycle truth in existing host-native files. A lifecycle fact
MUST have one authoritative source. Supporting artifacts SHOULD reference that
source; when they copy a mutable value, the copy is a derived projection with a
Git snapshot boundary, never a competing authority.

## Authority Map

| Fact | Authority |
|---|---|
| Project status and Scope | `PROJECT.md` |
| Loop status | `LOOP-MAP.md` |
| Task status, owner, and revision | current Loop `TASK-LEDGER.md` |
| Finding status and severity | current Loop `FINDING-LEDGER.md` |
| Current recovery boundary and next action | root `CHECKPOINT.md` |
| Integration decision | current Integration Record |
| Four Review-axis decisions | current Review Reports |
| Closure decision | current `LOOP-CLOSURE.md` |
| Current Git boundary | observed repository HEAD; a recorded snapshot stays valid as an ancestor commit |

The recovery authority is repository-root `CHECKPOINT.md` in both modes. A flat
`.looppilot/CHECKPOINT.md` is a competing shadow and is rejected, even when its
bytes match the root file. Root Checkpoint presence alone does not create a Full
Loop instance or require its Project, Map, or Ledgers.

```mermaid
flowchart LR
    A["Authoritative lifecycle state"] --> P["Derived projection"]
    A --> C["Closure consistency check"]
    P --> C
    C -->|"exact values match"| R["Semantic Reviewer judgment"]
    C -->|"drift"| F["Existing Process Finding workflow"]
```

Authority wins when a projection differs. Correct or remove the projection; do
not edit authority merely to make the copy appear current. Lifecycle consistency
drift uses the existing Process Finding path and existing severities and statuses.

## Supporting Surface

| Class | Artifacts | Rule |
|---|---|---|
| Authoritative | Project, Map, Ledgers, Checkpoint | retain current mutable value |
| Required support | Contract, Delivery, Integration, Review, Closure | retain scoped content or judgment; reference other lifecycle facts |
| Optional support | Handoff, Checklist, Context Compaction | load for orientation, procedure, or recovery only |
| Evaluation-only | experiment traces, scores, Results | report observed boundaries; never own runtime state |
| Existing coordination | State, Delegation, Task Contracts | keep their pre-Phase-11 Lightweight and delegation roles; own no Full Loop lifecycle fact |
| Redundant | a mutable copy with no navigation or evidence value | remove or replace with an authority pointer |

Handoff remains readable: it states recent change, current concern, material
evidence, next action, and authority pointers. Checklist remains procedural.
Checkpoint remains Recovery authority but records only its Git/recovery boundary,
one Resume Point, and references to current Map and Ledgers. Context Compaction
selects what to reload or discard; it does not preserve another mutable state set.

```mermaid
flowchart TD
    S["Support explains, navigates, or recovers"] --> Q{"Mutable lifecycle value necessary?"}
    Q -->|"no"| L["Reference authority"]
    Q -->|"yes"| D["Declare derived projection and Git boundary"]
    D --> V["Validate before Closure"]
```

## Projection Format

A supporting artifact that must copy a machine-checkable value uses this optional
section. Supporting artifacts without duplicated lifecycle values need no section.

```markdown
## Lifecycle Projections

- Derived at Git boundary: <40-character Git SHA>

| Assertion | Authority | Value |
|---|---|---|
| Task[TASK-003].status | TASK-LEDGER.md | blocked |
```

Every copied lifecycle value MUST carry three pieces of authority metadata:

| Metadata | Where it is recorded |
|---|---|
| Source location | the `Authority` column, using the exact canonical filename |
| Commit boundary | `Derived at Git boundary`, an observed 40-character Git SHA |
| Generated/derived status | the `## Lifecycle Projections` heading itself, which declares every row a derived copy rather than authority |

Use the exact canonical filename in the Authority cell. The
`Git.current_boundary` assertion uses `Git`. For a Task
projection, enter `TASK-LEDGER.md` without a directory prefix. A path such
as `loops/LOOP-001/TASK-LEDGER.md` belongs in a nearby link or navigation
field. The assertion identifies the Task and the Loop supplies its ledger.

A duplicated lifecycle value that carries no authority metadata is invalid, not
merely undocumented. `python scripts/validate.py` rejects a canonical assertion
name written outside a declared section in a supporting `.looppilot/` artifact,
because such a copy states no source, no boundary, and no derived status. The
deterministic check reads the assertion grammar only; whether undeclared
narrative prose is stale in context remains Reviewer judgment.

Literal code blocks are format examples. Markdown validation and lifecycle
metadata validation share the same bounded backtick, tilde, list-container, and
indented-code boundaries. A heading or table inside code cannot declare a live
projection section or supply its authority metadata. Real section headings use
at most three leading spaces; extra-indented paragraph text cannot declare one.
The same code boundary applies to lifecycle field and authority-declaration
reads: an example cannot supply or mask the current Checkpoint, Project,
Integration, Closure, or Review judgment. Real values and declarations outside
code retain their existing authority and validation rules.

Allowed assertion names are the finite Closure set: `Project.status`, current
`Loop[id].status`, current `Task[id].status/owner/revision`, current
`Finding[id].status/severity`, `Git.current_boundary`, `Integration.decision`,
`Review.Spec`, `Review.Standards`, `Review.ImplementationQuality`,
`Review.VerificationEvidence`, `Closure.decision`, and
`Checkpoint.current_boundary/next_action`. Do not inventory the whole repository.

## Closure Consistency

Before a new Full Loop Closure becomes ready, `LOOP-CLOSURE.md` contains the
finite assertion snapshot defined by its template. Each authoritative fact and
each material declared projection must be covered. A snapshot row is unique by
the pair of `Assertion` and `Projection`. When one fact has several material
copies, give each distinct projection its own row; every row must retain the
same canonical authority and match its authoritative value. An additional
`authoritative-only` row is allowed, but repeated rows for the same pair are
invalid even when their values agree. Projection paths are relative to
`.looppilot/`, such as `HANDOFF.md` or `loops/LOOP-001/tasks/TASK-001.md`;
do not prefix those cells with `.looppilot/`.

The canonical Authority labels for integration and current Review facts are
`INTEGRATION-RECORD.md` and `REVIEW-REPORT.md`. Link the actual owning record
or reports nearby; their filenames do not replace those labels or transfer
Reviewer ownership.

### Required Closure Snapshot Extraction Rules

Every active `LOOP-CLOSURE.md` snapshot MUST cover every applicable assertion
below with exact canonical values from its authority:

| Assertion | Canonical Authority | Extracted Source Field |
|---|---|---|
| `Project.status` | `PROJECT.md` | `Status:` line in `.looppilot/PROJECT.md` |
| `Loop[LOOP-NNN].status` | `LOOP-MAP.md` | `Status` cell in `## Loops` |
| `Task[TASK-NNN].status` / `owner` / `revision` | `TASK-LEDGER.md` | `Status`, `Worker`, and `Revision` cells in `## Task Summary` for every non-`None` task |
| `Finding[FINDING-NNN].status` / `severity` | `FINDING-LEDGER.md` | `Status` and `Severity` cells in `## Finding Summary` for every non-`None` finding |
| `Git.current_boundary` | `Git` | 40-character current `HEAD` or ancestor commit SHA |
| `Integration.decision` | `INTEGRATION-RECORD.md` | `- Barrier result:` (or `- Status:`) in latest `integration/*.md` |
| `Review.Spec` / `Standards` / `ImplementationQuality` / `VerificationEvidence` | `REVIEW-REPORT.md` | `- Decision:` under each `## ... Review Contribution` across current non-`superseded` reviews |
| `Closure.decision` | `LOOP-CLOSURE.md` | `- Decision:` under `## Closure Decision` |
| `Checkpoint.current_boundary` / `next_action` | `CHECKPOINT.md` | `- Verified HEAD:` and `- Resume action:` in root `CHECKPOINT.md` |

Use literal `authoritative-only` in the `Projection` cell whenever no
non-authority `.md` file under `.looppilot/` declares that assertion inside a
`## Lifecycle Projections` table (never list `LOOP-CLOSURE.md`, `LOOP-MAP.md`,
or a file lacking `## Lifecycle Projections` as a projection). Synchronize every
declared projection (`HANDOFF.md`, etc.) with authority before Closure, record
the committed code/integration boundary SHA once (ancestor SHAs remain valid,
avoiding self-referential HEAD commit churn), and inspect the complete failure
output whenever a comparison returns non-zero.

Exact status, owner, revision,
Finding, SHA, and decision comparison runs through `python scripts/validate.py`.
This check is part of existing Closure and Evidence acceptance; it is not a new
Barrier, status, Ledger, lifecycle layer, or acceptance layer.

When the authorized native test invokes a separately authorized operator
comparison, the `Deterministic validation` field names that actual route,
including the operator's `python scripts/validate.py`. This records observed
validation; it does not authorize the Agent to run an additional command.
The current authenticated result remains required before readiness.

The deterministic validator reads fields, checks required references and exact
values, and reports drift. It does not select Mode, edit Markdown, change status,
close a Task or Loop, create a Finding, accept a Project, or schedule an Agent.
Reviewer judgment remains responsible for misleading prose, semantic
contradictions, Scope meaning, acceptance interpretation, and whether an
undeclared narrative is stale in context.

## Load Profiles

- Core loads only the authority, derived projection, and closure-consistency rules.
- Lightweight does not create Lifecycle Assertions or a projection inventory for
  simple work. It loads this guidance only for complex recovery or copied state.
- Full Loop loads this guidance when preparing Closure.
- Project Finalization checks Project authority, closed-Loop evidence, remaining
  Findings, and the distinction between acceptance, commit, release readiness,
  release, and deployment.

Artifact accounting remains Product, Governance, and Evaluation. Correct file
membership, hashes, and totals are useful evidence but do not prove lifecycle
value consistency.

