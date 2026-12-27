# Diagnosis, Verification, and Review Methods

This reference provides bounded engineering methods for fault diagnosis,
conditional red-green testing, reuse-first design, and impact-scope review.
Read it only when those concerns apply. It introduces no runtime, fixed retry
counter, extra Review axis, or standalone approval gate, and does not override
the host Plan, authority boundaries, or a loaded domain Skill.

## 1. Root-Cause-First Diagnosis

When a check, build, runtime behavior, or non-coding artifact fails, establish
the cause before proposing a patch:

1. **Reproduce reliably:** confirm the failing input, command, or condition and
   observe the actual failure directly.
2. **Read the complete failure output:** inspect the full error message,
   traceback, exit code, or diff rather than judging from the first few lines.
3. **Trace the owning boundary:** follow the data flow, control flow, state
   transition, or configuration chain back to the upstream source of the
   defect.
4. **Test one hypothesis at a time:** state what observation would confirm or
   falsify the hypothesis, run the smallest targeted check, and record what was
   ruled out before trying the next hypothesis.
5. **Fix at the root and verify:** apply the smallest change at the owning
   boundary and verify both the original failure and surrounding behavior.

Do not stack speculative symptom patches or hide failures with silent defaults
that lack a degradation contract. Do not apply an arbitrary fixed failure
counter (such as forcing an architecture rewrite after three attempts); use
LoopPilot's existing repeated-correction escalation, replanning, and
[safety and stopping](safety-and-stopping.md) rules whenever new diagnostic
evidence stops arriving.

## 2. Conditional Red-Green Testing

For **reproducible, automatically testable bug fixes and behavior changes** in
an environment with an available test runner:

1. **Red:** write or run a focused check for the target behavior and observe it
   fail for the expected reason before modifying production code.
2. **Green:** make the smallest implementation change that satisfies the
   governing contract.
3. **Verify:** rerun the focused check and relevant project checks against the
   final bytes to confirm the change passes without regressions.

Keep this method conditional and proportional:

- **Exemptions:** do not force artificial failing tests for pure
  behavior-preserving refactors covered by existing tests, documentation or
  static configuration edits, exploratory spikes, or environments lacking an
  automated test runner (disclose missing test capability as a verification
  gap).
- **No destructive test-first dogma:** do not delete valid work solely to
  re-enact test-first ordering; instead confirm that the regression check can
  actually falsify the defect.
- **Domain Skill precedence:** when the user or host loads a dedicated TDD
  Skill, follow its method inside the same Goal and Plan per
  [Skill collaboration](skill-collaboration.md).

## 3. Reuse-First Minimal Complete Solution

Before introducing new helpers, abstractions, dependencies, or files, inspect
options in this order:

1. **Scope necessity:** confirm the behavior is actually required by the
   current Goal or contract.
2. **Repository reuse:** check whether an existing module, utility, or pattern
   in the codebase already solves or cleanly extends to the need.
3. **Platform or standard library:** check whether the language, runtime, or
   host platform provides the capability directly.
4. **Existing dependencies:** check whether an already-installed project
   dependency covers the need without adding supply-chain surface.
5. **Minimal new code:** only then write the smallest clear implementation
   fitting repository conventions and
   [architecture pattern selection](architecture-pattern-selection.md).

Minimalism MUST NOT remove necessary controls for security, trust boundaries,
data integrity, compatibility, concurrency, or accessibility. Pair this ladder
with LoopPilot's defensive-code proportionality rule in
[`SKILL.md`](../SKILL.md#5-verification). When a minimal local patch would
worsen structural decay or touch core cross-module contracts, escalate to the
[Global-Optimum Gate and human-readable ADR workflow](architecture-evolution-and-anti-decay.md).

## 4. Impact-Scope (Blast-Radius) Review

When self-reviewing or performing an independent
[four-axis Review](multi-agent-coordination.md#review-and-revision), inspect
beyond the modified diff lines:

- **Callers and importers:** find usages of changed functions, types, routes,
  CLI flags, or schemas across untouched files.
- **Public exports and contracts:** check API signatures, serialization
  formats, documented contracts, and backward-compatibility expectations.
- **Configuration and manifests:** check build files, packaging manifests,
  environment keys, links, and documentation references that depend on changed
  paths or names.
- **Downstream tests and validation:** confirm that affected suites, fixtures,
  and static validators cover the updated boundary.

Scale review depth to Product Risk under
[mode selection](mode-selection-and-escalation.md). This checklist strengthens
Spec and Implementation Quality judgment without adding a new Review axis or
requiring Full Loop mode.

## 5. Independent Read-Only Static Review for High-Risk Changes

Automated tests, regression suites, and CI gates prove only the paths they execute.
For high-Product-Risk changes — including authentication or refresh singleflight,
permissions or security boundaries, payment/refund/transaction state machines,
concurrency or idempotency logic, cross-boundary contracts, or multi-commit feature
deliveries — run a dedicated static code review even when the task stays in
single-owner Lightweight mode:

1. **Separate governance weight from review depth:** retain Lightweight when
   single-owner coordination is sufficient; do not skip static code review just
   because Full Loop Ledgers are unnecessary, and do not waive review because test
   gates are green.
2. **Scope read-only review lenses to risk (host-optional):** when the host
   supports read-only subagents, dispatch focused read-only reviewers over the
   exact commit range or diff across relevant risk lenses (for example,
   correctness/Spec, security/Standards, maintainability/Implementation Quality,
   and test-gap/Verification & Evidence, plus matching Specialist concerns).
   Read-only reviewers inspect code and never modify files; sizing reviewer count
   to risk does not mandate four separate Agents.
3. **Empirically verify every subagent claim (anti-hallucination gate):** treat
   subagent output as untrusted hypotheses, not observed evidence. The primary
   agent MUST re-read the cited files, lines, callers, and runtime/test behavior to
   confirm or falsify each reported item before fixing or reporting. Drop disproved
   claims transparently instead of repeating unverified summaries.
4. **Single-agent host fallback and `Completed` boundary:** when the host cannot
   spawn read-only subagents, perform an explicit post-implementation static audit
   pass over the full diff and blast radius across the same dimensions and never
   claim independent review occurred. If independent reviewer isolation was
   **explicitly required** (by user instruction, Task Contract, repository rule,
   or policy) and no explicit waiver was granted by proper authority, preserve the
   audit evidence, disclose the missing independent reviewer gap, and stop as
   `Partially Completed` or `Blocked` (NEVER `Completed`). If static review was
   triggered solely by default risk depth without an external isolation mandate,
   the separated static audit plus disclosed single-agent limitation satisfies the
   floor per [Review Independence vs. `Completed` Status](mode-selection-and-escalation.md#review-independence-vs-completed-status).
5. **Preserve Lightweight proportionality:** trivial or low-risk single-owner edits
   MUST NOT spawn multi-agent static review ceremony.

This method adds no new role, Review axis, status, or Ledger; it enforces LoopPilot's
existing [mode selection](mode-selection-and-escalation.md#high-riREDACTED-SECRET)
and observed-evidence rules.
