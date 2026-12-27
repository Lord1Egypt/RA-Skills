# Mode Selection and Escalation

## Authority and Timing

The Supervisor decides the mode. The Integrator records that decision. Mode
Selection does not own Project Status or Loop Status and does not change the
authority of PROJECT.md or LOOP-MAP.md.

Before the first implementation edit, record the selected mode and a brief
Product Risk/Coordination Necessity basis in existing native state or a public
progress message. Reading guidance or inferring a choice afterwards is insufficient.

Mode is selected before implementation and reassessed on new evidence in this order:

1. Assess Product Risk from the current problem, scope, Findings, and boundary evidence.
2. Set the minimum review, validation, and evidence depth for that risk, retaining
   all four Review axes under their applicability rules and adding risk-matched
   specialist review where required.
3. Reassess Coordination Necessity independently: can one owner plus bounded review
   safely express delivery, integration, correction, and recovery?
4. Select Full Loop only if that coordination requires it; otherwise Lightweight
   or the applicable non-Full-Loop path remains allowed. No Implementation is
   correct when no real gap remains. Risk-only changes preserve mode unless new
   coordination evidence independently requires a mode change.

This reassessment is a Supervisor decision recorded by the Integrator, not a new
runtime planner, lifecycle, or permission. A risk increase can require deeper
checks and a stop to reassess without requiring a Full Loop Contract.

```mermaid
flowchart LR
    P[Problem and Scope] --> R[Assess Product Risk]
    R --> V[Set minimum review validation and evidence depth]
    V --> G{Coordination required?}
    G -->|No| L[Lightweight or applicable non-Full-Loop path]
    G -->|Yes| F[Full Loop Contract Barrier]
    P -->|No real gap| N[No Implementation]
```

No Implementation is correct when investigation finds no real gap. An Agent must
not implement first and backfill a rationale later.

## Product Risk and Coordination Necessity

Product Risk includes security, data, transaction, idempotency, sensitive-data,
compatibility, partial-success, and production-impact concerns. It determines the
required Review Depth, Validation Depth, and Evidence Depth.

Coordination Necessity asks whether delivery needs multiple implementation owners,
independently useful Deliveries, non-trivial integration ordering, formal Rework,
or active recovery. It determines whether Full Loop is warranted. High product risk
does not by itself prove that multiple Workers are required. See
[coordination necessity](coordination-necessity-and-delegation-fallback.md).

### Product Risk Calibration (Low, Medium, High)

Calibrate Product Risk qualitatively across four observable dimensions (without
scoring formulas and without mapping risk directly to Full Loop):

| Dimension | Guiding question |
| --- | --- |
| **Impact** | What harm occurs if the change or deliverable is wrong (data loss, security breach, financial error, broken contract, wrong decision)? |
| **Exposure** | How many users, tenants, systems, datasets, or downstream consumers are affected? |
| **Reversibility** | Can a mistake be undone by ordinary code/doc reversion, or does it cause durable state mutation, external side effects, or migration risk? |
| **Observability** | Will existing automated tests, validators, or direct inspection reliably catch a defect before impact, or can silent failures escape? |

Map the combined evidence to three practical floors for both coding and non-coding work:

| Risk level | Typical signals | Minimum review, validation, and evidence floor |
| --- | --- | --- |
| **Low** | Local, easily reversible change; narrow exposure; high observability via direct checks or inspection | Standard verification (focused checks/inspection) + honest Stop report; no extra multi-agent review ceremony |
| **Medium** | Multi-file contract or non-trivial business/non-coding deliverable; moderate blast radius or partial observability | Focused regression/source checks + blast-radius review + compact inline Change Contract projection in the native Plan |
| **High** | Security, auth/refresh concurrency, permissions, funds/transactions, durable mutations, migrations, irreversible operations, or high-consequence non-coding deliverables | Enhanced validation + independent static code/artifact review (plus risk-matched Specialist lenses) + explicit evidence verification; does not by itself select Full Loop |

Deterministic maintenance cases `M1`–`M7` in
[coordination necessity](coordination-necessity-and-delegation-fallback.md#deterministic-mode-cases)
retain binary `low`/`high` floor validation; `Medium` sits between them as practical
execution calibration without creating a new mode.

## Coding and Non-Coding Cases

The four axes remain separate for every kind of work:

| Scenario | Review depth | Mode decision |
| --- | --- | --- |
| High product risk / low coordination | Deep risk-matched review, validation, and evidence | Supervisor may justify one-owner Lightweight after evaluating hard triggers; high risk alone does not require multiple Workers |
| Low product risk / high coordination | Four-axis review with applicable checks and evidence | Full Loop when coordination cannot be safely expressed by one owner and bounded review |
| Multi-step non-coding / low coordination | Verify sources, facts, structure, or analysis as relevant | Lightweight by default for bounded documents, research, analysis, planning deliverables, or information organization |
| Multi-step non-coding / real coordination | Risk-matched review plus integration evidence | Evaluate Full Loop; non-coding is not an exemption from coordination requirements |

Real coordination evidence includes shared factual state with concurrent ownership,
multi-role dependency, parallel Workers, Integrator coordination, a dependency chain
across deliveries, or an explicit coordination requirement. Shared notes or several
sequential steps alone do not prove that Full Loop is necessary. The Supervisor must
decide from the actual boundary evidence, and re-evaluate on escalation evidence.
Advice-only planning still does not implicitly activate execution.

### High-Risk Lightweight Static Code Review

Governance weight and review depth are separate axes. Staying in single-owner
Lightweight omits Full Loop Ledgers and Closure ceremony when multi-owner
coordination is unnecessary; it MUST NOT lower review depth for high Product Risk.

Automated test suites, regression scripts, probes, and CI gates verify executed
paths, not unexecuted edge cases, trust-boundary leaks, concurrency or idempotency
races, or newly introduced maintainability regressions. When a Lightweight change
carries high Product Risk — such as authentication or token-refresh concurrency,
permissions or security boundaries, funds/refund/transaction state transitions,
durable mutations, or a multi-commit feature batch — green tests and gates alone do
not satisfy review:

- Run an independent static code review covering the applicable four Review axes
  (Spec, Standards, Implementation Quality, Verification & Evidence) plus any
  risk-matched Specialist Reviewer perspective without requiring Full Loop Ledgers.
- On hosts that support read-only subagents, dispatch bounded read-only review
  lenses sized to risk (never requiring four fixed Agents) and verify every
  reported finding directly in the primary agent against actual files, callers, and
  tests before acting or reporting — never copy unverified subagent summaries.
- On single-agent hosts without subagents, run a separate post-implementation
  static audit over the complete diff and blast radius, and follow the review
  independence completion rules below.
- Keep low-risk bounded Lightweight edits lean; do not add read-only subagent
  review ceremony to routine low-risk changes.

#### Review Independence vs. `Completed` Status

Do not blur best-effort subagent isolation with an explicit acceptance requirement
for independent review:

| Condition | Required handling | Eligible for `Completed`? |
| --- | --- | --- |
| **Independent reviewer isolation not explicitly required** (for example, static review triggered solely by default risk depth) | Use read-only subagents when host-supported; on a single-agent host, run a separated post-implementation diff and blast-radius audit, never claim independent review occurred, and disclose the single-agent isolation limitation in Remaining Gaps | Yes, if all other criteria and checks pass on final bytes |
| **Independent reviewer isolation explicitly required** (by user instruction, Task Contract, repo rule, or policy) **and host supports read-only subagents** | Dispatch bounded read-only reviewer(s); primary agent empirically verifies every claim before fixing or reporting | Yes, once applicable axes pass with observed evidence |
| **Independent reviewer isolation explicitly required, host lacks subagent isolation, and no waiver exists** | Run and preserve the separated static audit, disclose the missing independent reviewer as an unmet required verification gap | **No** — MUST stop as `Partially Completed` or `Blocked` |
| **Independent reviewer isolation explicitly required, and explicitly waived by proper authority** | Record the waiver, approving authority, scope, and residual risk alongside the separated static audit | Yes, if remaining required criteria pass |

See [independent read-only static review](diagnosis-and-verification-methods.md#5-independent-read-only-static-review-for-high-risk-changes).

## Lightweight Tendency

Prefer Lightweight when most of these conditions hold:

- one verifiable change and one responsible owner;
- one language or a local module, with no cross-runtime contract;
- no SQLite, transaction, migration, data-consistency, sensitive-data, API-key,
  permission, security-boundary, or network-trust change;
- no partial-success, duplicate-mutation, corruption, or unrecoverable-state
  risk;
- no useful need for multiple Workers or independent integration proof;
- completion is realistic in one session with direct characterization tests;
- the change affects a small cohesive product surface;
- rollback is ordinary code reversion; and
- a short Change Contract can honestly express the scope.

One to four main product files is common supporting evidence, but file count is
supporting evidence, not the decision authority. A large file alone does not
justify Full Loop.

## Full Loop Hard Triggers

The following are hard reassessment triggers, not direct Full Loop selectors.
Stop affected Lightweight implementation and run the ordered reassessment above.
Risk or scope evidence sets the required checks first; coordination evidence then
determines whether a Full Loop Contract is necessary:

- a cross-language or cross-runtime contract;
- sensitive data, API keys, permissions, network trust, or another security
  boundary;
- SQLite transaction behavior, migration, partial success, corruption,
  duplicate writes, or unrecoverable state;
- multiple Workers with real parallel value, high-conflict files, or correctness
  demonstrable only after integration;
- coordination that cannot be safely expressed through a single owner plus bounded
  specialist review;
- active Checkpoint recovery or formal Finding, Rework, and reverification;
- scope too large for a stable short Change Contract;
- failure impact spanning domains or Loops; or
- a release-required or production-delivery obligation.

A hard trigger requires reassessment, not an automatic runtime decision.
Newly discovered high risk or a specialist Reviewer is not a hidden direct trigger
for Full Loop. Lifecycle consistency does not create another mode: Product Risk
still determines review and evidence depth, while Coordination Necessity determines
Full Loop. Before a Full Loop Contract Barrier, the Supervisor records actual
coordination evidence, grouping rationale, why Lightweight is insufficient, and
expected protocol cost. Without that coordination need, record the bounded path
and its risk-required minimum checks; do not waive checks to retain Lightweight.

## Lightweight Escalation

Stop affected implementation and escalate for mode reassessment when any of these occurs:

- a Major or Blocker Finding;
- scope expands into another language or runtime;
- SQLite, transaction, migration, sensitive-data, security, permission,
  partial-success, or duplicate-mutation impact appears;
- multiple implementation owners or an independent Integration Record becomes
  necessary;
- the same problem needs more than one correction;
- context cannot safely complete in the current session;
- the artifact budget expands materially; or
- the original Change Contract no longer describes the work honestly.

```mermaid
flowchart TD
    W[Lightweight Work] --> D{New Evidence}
    D -->|Bounded Minor| C[Document Limited Correction]
    D -->|Major or Blocker| S[Stop Lightweight Work]
    D -->|Hard Trigger or Contract Drift| S
    S --> E[Preserve Lightweight Evidence]
    E --> R[Assess Product Risk]
    R --> V[Set minimum review validation and evidence depth]
    V --> Q{Coordination required?}
    Q -->|Yes| F[Create Full Loop Contract]
    F --> B[Repass Contract Barrier]
    Q -->|No| L[Revalidate bounded Lightweight or applicable non-Full-Loop path]
    L --> H[Resume only after required checks and stop conditions are satisfied]
```

Escalation records the reason, preserves existing evidence, and repeats the ordered
risk, minimum-review-depth, and coordination assessment. If coordination requires
Full Loop, create the formal Contract and repass Contract Barrier before further
implementation. Otherwise the Supervisor may retain Lightweight or the applicable
non-Full-Loop path after revalidating scope, review and verification obligations,
correction limits, and recovery feasibility. A material scope change can keep work
stopped even without a mode change. Major or Blocker Findings, repeated corrections,
contract drift, and budget-stop controls cannot be bypassed by retaining a mode.
If required checks, review, safe recovery, or authority are unavailable, remain
stopped and disclose the gap. Lightweight self-review does not become Full Loop
Review, and an earlier correction is not automatically relabeled as Rework.

### Shared Finding Severity and Lightweight Disposition Rubric

Both Lightweight and Full Loop share one severity vocabulary so Lightweight stop
and escalation decisions are unambiguous without introducing a Lightweight Finding
Ledger:

| Severity | Criteria | Lightweight action | Disposition & clearing evidence |
| --- | --- | --- | --- |
| **Blocker** | Violates safety, security/authorization boundary, data integrity, or a mandatory acceptance/contract invariant; prevents honest completion | Stop affected Lightweight work immediately; preserve evidence and reassess mode (create a Full Loop Contract only if coordination requires it) | Fix and verify with a falsifying check on final bytes, or obtain explicit authorized waiver/risk-acceptance; cannot be silently ignored or self-waived |
| **Major** | Significant functional defect, broken contract edge case, unverified required check, or material protocol violation with non-trivial impact | Stop affected work and reassess risk, review depth, and coordination before resuming | Fix + observed verification on final bytes, or traceable authorized deferral/risk-acceptance by the Supervisor/user |
| **Minor** | Bounded local defect or maintainability issue that does not breach safety, security, or core contract invariants | Document a limited in-scope correction without forcing mode escalation | Fix and verify, or disclose explicitly if deferred within authority |
| **Suggestion** | Optional improvement, cleanup, or future enhancement outside current defect criteria | Advisory only; never blocks completion | Apply only if trivial and in scope, or omit/note as optional |

In Lightweight Mode, record substantive Findings inline inside the Review summary,
Results, or Stop report (never creating a separate `FINDING-LEDGER.md` unless
coordination requires Full Loop):

- **Finding ID** *(optional short label)*, **Severity** (`Blocker` / `Major` / `Minor` / `Suggestion`), **Evidence** (directly observed file/line/command), **Impact**, **Disposition** (fixed / rejected with falsification evidence / deferred / explicitly risk-accepted by authorized owner), and **Verification** (observed post-fix check on final bytes).

Full Loop reuses the same severity definitions inside authoritative
[`FINDING-LEDGER.md`](full-loop-contracts-and-ledgers.md#finding-ledger).

### Lightweight Change Contract Minimum

For non-trivial or Medium/High-risk Lightweight tasks, project a concise Change
Contract directly inside the existing host-native Plan (or initial progress entry)
rather than creating a competing Plan file or mandatory boilerplate for trivial
one-step edits. Include only the applicable minimums:

1. **Objective and non-goals:** what must be delivered and what stays untouched.
2. **Scope and invariants:** allowed/forbidden paths or boundaries and key contracts.
3. **Mode basis:** Product Risk level, Coordination Necessity basis, and whether independent reviewer isolation is explicitly required.
4. **Success criteria and required checks:** falsifying tests, static review, or inspections needed for `Completed`.
5. **Authorization boundary:** explicitly allowed vs. prohibited external/irreversible actions.
6. **Stop and escalation triggers:** conditions that halt execution for reassessment (Blocker/Major Finding, repeated same-root-cause correction, contract drift, or context pressure).

### Correction Attempts vs. Verification Retries

Keep Lightweight repeated-correction escalation crisp without imposing an arbitrary
fixed numeric retry cap:

- **Verification Re-run** *(does NOT count as a correction)*: running a baseline test, running a focused Red test before fixing, re-running checks after an expected edit, or retrying a command after fixing an external environment/infrastructure issue.
- **Same-Root-Cause Correction Attempt** *(counts toward escalation)*: modifying implementation to fix a defect, observing that the defect still reproduces, and patching the same defect again. When the same problem needs **more than one correction** (two unsuccessful fix attempts against the same root cause), stop patching, reassess root cause and mode/strategy, and do not stack speculative fixes.
- **Strategy or Diagnosis Change**: replacing a disproved root-cause hypothesis with new observed evidence before editing again; record what was ruled out so the loop makes real diagnostic progress rather than repeating unchanged failures.

## Lightweight Artifact Budget and Accounting

The default target is four to seven Governance Artifacts. This is a Provisional
Heuristic for cost control, not a hard limit, lifecycle state, severity, Ledger,
or acceptance rule. A Supervisor may retain Lightweight above seven with a recorded
explanation and mode reassessment; continued growth or contract drift requires
escalation.

Product Artifacts (source, tests, allowed schema, and product configuration) and
Evaluation / Research Artifacts (plans, scorecards, baselines, manifests, and
comparative reports) do not consume this governance target. Report the artifact and
line counts for all three categories; do not hide experimental cost by calling it
governance.

A typical set contains State or Change Contract, Checklist, Review, Results or
Handoff, and only necessary recovery or test evidence. Lightweight does not
default to a Loop Map entry, full Loop Contract, Task Ledger, Finding Ledger,
multiple Worker Deliveries, Integration Record, Loop Closure, Project Closure,
Cross-Loop Validation, Project Acceptance, Release Readiness, or Final Delivery
Report.

## Product, Protocol, and Infrastructure Boundary

An Execution Infrastructure Incident is a recording classification for an Agent,
tool, host, dependency service, CI system, or packaging facility that did not
operate as expected without evidence of a product implementation defect. It is
not a new role, Finding status, severity, Ledger, or authority.

Examples include a Worker rate limit or 429, timeout, no output, host compaction,
dependency download outage, CI infrastructure failure, and local packaging-tool
failure. Record incidents in a Worker Delivery, Integration Record, Review
Report, Handoff, Results, or Checkpoint when they affect that artifact. Put an
incident in Checkpoint Must Load only when it affects recovery.

```mermaid
flowchart TD
    E[Observed Failure Evidence] --> Q{What Does Evidence Prove}
    Q -->|Product behavior defect| P[Product Finding]
    Q -->|Protocol or process defect| G[Protocol or Process Finding]
    Q -->|Agent tool host or service failure only| I[Execution Infrastructure Incident]
    I --> M{Verification Missing}
    M -->|Yes| B[Disclose Gap and Block When Required]
    M -->|No| C[Continue With Recorded Limitation]
```

A Product Finding concerns implemented product behavior, such as incorrect data
semantics. A Protocol or Process Finding concerns violated governance, such as
an illegal Task status. Both may enter the existing Finding Ledger through the
existing authority. A 429 or timeout does not automatically become a Product
Finding, but a tool failure can reveal evidence that separately proves one.

No output must not be converted into a fabricated Worker Delivery. Missing
verification can block Review or Closure without proving product failure.

## Specialist Reviewers

Spec and Standards are permanent independent axes. Implementation Quality and
Verification & Evidence are also recorded and may be N/A only with scope evidence.
Specialist Reviewers are risk-loaded and do not replace any axis or create a new authority:

| Reviewer | Load when evidence includes |
| --- | --- |
| Security | API keys, SSRF, credentials, permissions, authentication, network trust, redirects, sensitive logs or data, import/export, hostile input, or Tauri capabilities |
| Data | SQLite, transactions, migrations, partial success, data preservation, rollback, foreign keys, concurrency, consistency, corruption, or durable mutations |
| Compatibility | Language or runtime boundary, DTOs, serialization, API/schema/version evolution, host boundaries, or backward compatibility. Examples: TypeScript/Rust or Web/Tauri. |
| Operations | deployment, rollback, observability, runbooks, alerting, production delivery, or operational recovery |
| Accessibility | UI focus, keyboard use, screen readers, or mobile accessibility |

Full Loop does not automatically load every specialist. A Reviewer may cite an
Execution Infrastructure Incident as evidence, but must not turn it into a
Finding without product or protocol proof. Reviewers do not modify the
implementation under review.

## Baseline and Verification Surface

Record Repository, Environment-Corrected, and Scope-Focused Baselines before
claiming a regression. A passing command proves only the tests it actually selected;
record its includes, excludes, unreached tests, prerequisites, and focused versus
full validation. See [validation](validation.md).

## Architecture Selection

OOP, DDD, DI, MVVM, and zero-copy are evidence-selected options. Choose them
only when domain invariants, ownership, test seams, view/application coupling,
allocation measurements, or benchmarks justify the added structure. Do not
force DDD into every Full Loop, add a large DI framework by default, forward
state through MVVM without a real view boundary, make a class for a pure helper,
or claim zero-copy value without measurement.

## Decision Record

The Project Template and Loop Contract record candidate mode, observed evidence,
hard triggers, expected artifact budget, escalation conditions, Supervisor
decision, Integrator record, active specialist Reviewers, rejected Lightweight
rationale when Full Loop is selected, and recovery implications. These fields
describe a decision; they do not add a status or Ledger.
