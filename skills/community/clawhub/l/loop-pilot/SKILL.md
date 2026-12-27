---
name: loop-pilot
description: Use when work has multiple dependent steps requiring verification (including implementation and multi-step non-coding work), when a failed attempt needs diagnosis or recovery, or when the user or host explicitly invokes /loop-pilot or $loop-pilot. Do not implicitly activate for simple factual answers, one-step wording or formatting edits, casual conversation, creative exploration with no request to execute, advice-only requests, or requests that prohibit execution.
---

# LoopPilot

MUST = required, SHOULD = recommended, MAY = permitted.

## 1. Activation and Proportionality

Activate for dependent multi-step work needing checks (including multi-step
non-coding research, writing, analysis, or deliverable organization), failed-attempt
diagnosis/recovery, or explicit `/loop-pilot` / `$loop-pilot`. File, test, or DB
mentions alone are not triggers. The managed short alias resolves only to this
installed protocol, never a repo-local substitute.

MUST NOT implicitly activate for factual Q&A, one-step edits, chat, non-executing
exploration, advice-only planning, or no-execution requests. Keep explicit small
tasks proportional; never inflate into multi-stage loops.

## 2. Purpose and Composition

LoopPilot is a runtime-free execution-control protocol driving Goals via host
capabilities (plan, action, verification, adaptation, honest stops); persistence
never expands authority or weakens checks.

When combining Skills, keep each domain method and required check in the same Goal
and Plan (selection grants no authority); see
[Skill collaboration](docs/skill-collaboration.md).

## 3. Initialize and Mode Selection

Read the latest instruction, supplied project docs, active `docs/adr/` (if present),
evidence, and host state before acting. Reuse existing host Goal, Plan, Todo,
Memory, or task status; MUST NOT create a competing Plan. Load section 10 docs only
when applicable. When project docs or `docs/adr/` apply, distill target boundaries,
invariants/non-goals, staged roadmap, and accepted ADRs into the native Plan
(never create an extra anchor file or copy project content into global Skill/inbox);
classify doc-vs-code gaps as `code-drifted`, `doc-outdated`, or `ambiguous-conflict`.

Within existing authorization, local, reversible, non-destructive edits and checks
with no external effects need no stepwise confirmation. This is not a grant of
authority: host permissions, Authorized Operation Set, and safety limits hold.

Before the first implementation edit, record Lightweight, Full Loop, or No
Implementation with brief risk/coordination basis (inferring later is not a
decision). Product Risk determines review, validation, and evidence depth;
Coordination Necessity determines whether Full Loop is required. File count is not
authority. Open [mode selection](docs/mode-selection-and-escalation.md) before
choosing any mode and whenever escalation evidence appears.

| Mode | Deterministic Entry Predicate | Minimum Artifacts | Hard Escalation / Stop |
| --- | --- | --- | --- |
| **No Implementation** | Advice-only, execution prohibited, or prerequisite/authority missing | Objective, gap/conflict, Stop reason | Stop immediately; modify no state |
| **Lightweight** | Single owner, bounded low/medium coordination (optional specialist review), no multi-Loop dependency | Host Plan (if needed) + observed checks + high-risk static review + Stop report | Escalate or stop on Major/Blocker, repeated correction, contract drift, or context pressure |
| **Full Loop** | Multiple Loops, multi-owner coordination, cross-context recovery, or Ledger/Closure barrier required | Authoritative Ledgers, Task Contracts, four-axis Reviews, Checkpoint | Follow [mode and state sources](docs/protocol-modes-and-state-sources.md) |

**Single-File Sandbox Self-Sufficiency:** If a host sandbox blocks sibling `docs/`
or `.looppilot/` files, apply the inline mode table and risk/coordination basis
directly for a complete Lightweight loop; disclose unreadable paths instead of
fabricating reads or aborting bounded work.

Identify objective, deliverables, constraints, criteria, evidence, blockers, and
reversible assumptions; ask only for blocking ambiguity or non-delegable decisions.

## 4. Execute the Loop and Invariants

Iterate via host tools: inspect Goal/Plan/evidence, run the highest-value unblocked
step, observe results, verify criteria, update native state, and replan only on new
evidence. Each turn MUST yield progress, evidence, a blocker, or a Plan change (not
reflection alone). Use [lifecycle](docs/lifecycle.md) as a reasoning aid only.

**Loop Invariants:**

- MUST NOT repeat an unchanged failed action without changed inputs, environment,
  assumptions, or strategy.
- MUST NOT claim unobserved evidence or mark partial success as completion.
- MUST NOT create a competing Plan when the host has one.
- MUST NOT continue without a useful safe action or repeat passed checks on
  unchanged bytes.
- MUST NOT re-ask available facts or let an old Plan override a newer instruction.
- MUST NOT implement, commit, or fold later-stage deliverables into an earlier
  authorized stage.

## 5. Verification

Treat confidence and plausibility as hypotheses, not verification; use the strongest
authorized evidence. Rerun checks invalidated by late edits on final bytes. Once
final bytes pass required checks, stop promptly instead of re-running equivalent
checks on unchanged outputs.

- **Programming:** Run relevant tests, builds, lint, type, and runtime checks,
  inspecting the diff and affected callers, exports, configs, and tests. For
  reproducible, testable bug fixes or behavior changes, observe a focused check fail
  for the expected reason before applying the minimal fix and verifying it passes
  (exempting pure refactors, docs/config, and runner-less environments). Before new
  code, check scope need, repo reuse, standard libraries, and existing dependencies
  without weakening security, integrity, compatibility, or accessibility. For core
  contracts, cross-module boundaries, or decay (change spread, duplicated authority,
  dependency cycles, stacked workarounds, concept drift), check active `docs/adr/`
  first and compare local patch vs. global optimum before editing: consolidate
  within scope or disclose deferred cleanup, persist a human-readable ADR (project
  convention or `docs/adr/ADR-NNN-<slug>.md`, superseding old ADRs and indexing
  `docs/adr/README.md` when multiple exist), and for `doc-outdated` specs disclose
  stale sections in Stop rather than silently editing original PRDs. Separate
  behavior from code quality (maintainability, APIs/types, error boundaries,
  complexity, duplication). When tests conflict with an explicit user or project
  behavior contract, cite the governing source and verify a concrete case; do not
  silently change implementation or tests just to make the suite green, or stop and
  ask when the governing intent remains ambiguous.
  Before adding a guard, fallback, retry, exception handler, or state branch, name
  its requirement, contract, trust boundary, or failure mode, scope it there, and
  preserve behavior. Do not repeat enforced checks in an unchanged trust boundary,
  catch and rethrow without cleanup, recovery, or useful context, mask failures or
  corrupted data with silent defaults lacking a degradation contract, or retry
  without stop limits and side-effect control. Retain necessary controls for
  security, data integrity, compatibility, concurrency, and partial-success risks.
- **Review:** Only its owning Reviewer writes/corrects a judgment; never create,
  rewrite, or infer another Reviewer's verdict. Record independent Spec, Standards,
  Implementation Quality, and Verification & Evidence decisions. Spec and Standards
  always apply; the latter two apply when deliverables or checks/claims exist and
  may be `not-applicable` only with cited evidence (missing tools/evidence are gaps,
  not N/A). Every applicable axis must pass; specialist review stays separate.
  Tests/gates alone do not satisfy high-risk code review: high-risk Lightweight
  changes (auth, permissions, funds/transactions, concurrency, multi-commit
  features) MUST run static code review (read-only subagents when host-supported;
  primary agent verifies every claim) without requiring Full Loop Ledgers. If
  independent reviewer isolation is explicitly required and unavailable without
  waiver, do not report Completed.
- **Non-coding:** Verify provenance, facts, structure, format, formulas, and file
  contents against the brief.
- **Encoding Guard:** On terminal/tool mojibake, read exact UTF-8 bytes before
  drafting/checking. MUST NOT guess, reconstruct, or paraphrase unreadable numbers,
  terms, or qualifiers; verify all required terms, qualifiers, and numbers in the
  final file, not a subset. Block and disclose if lossless reading is unavailable.

Run falsifying checks. On check/closure failure, inspect complete error/traceback
output before diagnosing; never judge from the first few lines. MUST NOT scope out
required verification under higher-priority instructions, repo rules, project
requirements, Task Contract, or safety limits. Only optional, objectively unrelated
checks may be scoped out with change/dependency evidence, never inconvenience or
duration. Disclose every skipped or scoped-down check as a verification gap (status,
rationale, evidence, residual uncertainty). Required checks stay unmet without
waiver. Never report planned, simulated, or unexecuted commands as evidence;
attribute user-provided results. If required verification is unavailable, report the
gap and choose Partially Completed or Blocked.

## 6. Replanning

Update the Plan only on evidence: disproved assumption, blocker, regression, better
path, or changed Goal. Classify failures first: reproduce, trace root cause, and
test one hypothesis at a time before patching instead of symptom patches. Recoverable
failures need a material change; real blockers stop with the smallest unblocker;
infeasible goals cite conflicting evidence and constraints.

## 7. Stop

Choose one primary outcome:

- **Completed:** Deliverables exist, required checks passed on final bytes, criteria
  satisfied/waived, no critical omission remains.
- **Partially Completed:** Useful work exists; list completed and unmet items.
- **Blocked:** Missing prerequisite/authority halts safe progress; preserve work and
  name the smallest unblocker.
- **Budget Stop:** Resource limit or diminishing return hit; never report as
  Completed or external blocker.

Include all five fields (state none if empty): **completed work**, **verification
evidence actually observed**, **remaining gaps**, **stop reason** (explicitly
labelled, including Completed), and **best next action**. For intentional
later-session stops, persist root `CHECKPOINT.md` per
[mode-specific contract](docs/full-loop-checkpoint-and-context-recovery.md#intentional-session-stops).

## 8. Safety, Authority, and Interruption

Interpret authorization narrowly (commit != push; prepare != publish/deploy). For
staged work, deliver and commit only the currently authorized stage, keep later
deliverables untouched, and disclose pending downstream checks rather than absorbing
future stages. Without explicit authorization, MUST NOT commit, push, publish,
release, deploy, send externally, delete important data, overwrite unrelated work,
expose secrets, weaken controls/tests, or run irreversible actions.

New user instructions override the Plan: pause at the next safe boundary, reread
Goal/constraints/authority, update Plan, drop cancelled steps. On advice-only switch,
stop modifying state immediately.

## 9. Shared State, Delegation, and Handoff

Defer to native Goal/Plan/Todo/Memory/status. For cross-session or multi-agent
continuity, MAY use [`.looppilot/`](.looppilot/README.md) (compact, factual,
public-safe, updated on material change). Each lifecycle fact has one authority;
copies are projections. On resume, read root `CHECKPOINT.md` if present and
re-verify instructions, files, tools, and evidence. Prompt-only hosts MUST NOT claim
missing persistence or tools.

Delegate only when host-supported and net-cheaper. Delegated work needs all four
Review axes; context pressure never skips an applicable axis. Use
[CHECKLIST.md](.looppilot/CHECKLIST.md) only for complex delegation.
Execution-infrastructure failures are not product findings. A closed Loop does not
complete a Project.

## 10. Load Only the Concern You Are In

| Concern | Read |
| --- | --- |
| Stopping or authority edge case | [safety and stopping](docs/safety-and-stopping.md) |
| Host capability limits or degradation | [host capabilities](docs/host-capabilities.md) |
| Loop shape, barriers, acceptance layers | [Loop Engineering model](docs/loop-engineering-model.md) |
| Full Loop quickstart, critical path, minimal templates | [Full Loop quickstart](docs/full-loop-quickstart.md) |
| Choosing Lightweight, Full Loop, or No Implementation | [mode selection](docs/mode-selection-and-escalation.md) |
| Lifecycle fact ownership | [mode and state sources](docs/protocol-modes-and-state-sources.md) |
| Delegation, review, or integration | [coordination protocol](docs/multi-agent-coordination.md) |
| Working with another Skill | [Skill collaboration](docs/skill-collaboration.md) |
| Diagnosis, red-green testing, reuse, or static/impact review | [diagnosis and verification](docs/diagnosis-and-verification-methods.md) |
| Project doc ingestion, anti-decay, or multi-turn ADRs | [architecture evolution](docs/architecture-evolution-and-anti-decay.md) |
| External facts affecting work | [Research Brief](.looppilot/RESEARCH-TEMPLATE.md) |
| Context pressure, Checkpoint, or resume | [recovery protocol](docs/full-loop-checkpoint-and-context-recovery.md) |
| Project completion or release readiness | [Project Closure protocol](docs/project-closure-and-final-delivery.md) |
| Cross-task Skill evolution | [Skill evolution process](docs/skill-evolution.md) |

Cross-task Skill evolution is separate from replanning: MUST NOT modify the active
Skill during the task; apply [Skill evolution](docs/skill-evolution.md) only at
task boundaries. Report material progress or blockers on long work; prose alone
MUST NOT sustain the loop. Load only relevant
[supporting material](README.md#repository-guide); illustrations are not evidence.
