# Protocol Constitution and Canonical Ownership Map

LoopPilot is a **host-native, runtime-free execution governance architecture** for
AI agents. It does not build an agent runtime, planner, scheduler, permission
sandbox, or database; it establishes execution discipline, evidence rules, and
authority boundaries on top of whatever capabilities the host actually exposes.

This document is the maintenance constitution and single-authority directory for
LoopPilot's core protocol concepts. When two documents appear to overlap, the
**Canonical Owner** listed below governs; supporting guides elaborate procedure
or examples without redefining the rule.

## Logical Architecture Layers

These layers describe logical responsibilities across the protocol, not separate
software services or runtime modules:

| Layer | Responsibility | Primary Surface |
| --- | --- | --- |
| **L1 · Skill Interface** | Activation, proportionality, entry rules, stop reporting, and progressive routing | [`SKILL.md`](../SKILL.md), [`shortcuts/lp/SKILL.md`](../shortcuts/lp/SKILL.md) |
| **L2 · Execution Control** | Goal -> Plan -> Action -> Verification -> Replanning -> Honest Stop loop and invariants | [`SKILL.md`](../SKILL.md), [`docs/lifecycle.md`](lifecycle.md), [`docs/diagnosis-and-verification-methods.md`](diagnosis-and-verification-methods.md) |
| **L3 · Policy & Decision** | Product Risk vs. Coordination Necessity, safety/authority boundaries, and observed host capability degradation | [`docs/mode-selection-and-escalation.md`](mode-selection-and-escalation.md), [`docs/safety-and-stopping.md`](safety-and-stopping.md), [`docs/host-capabilities.md`](host-capabilities.md) |
| **L4-A · Lightweight Mode** | Single-owner execution, inline Change Contract projection, direct verification, high-risk static review, and compact shared state | [`docs/protocol-load-profiles.md`](protocol-load-profiles.md), [`.looppilot/README.md`](../.looppilot/README.md) |
| **L4-B · Full Loop Mode** | Multi-owner / cross-Loop governance, authoritative Ledgers, Barriers, independent Review, Checkpoint recovery, and Project Closure | [`docs/full-loop-quickstart.md`](full-loop-quickstart.md), [`docs/full-loop-contracts-and-ledgers.md`](full-loop-contracts-and-ledgers.md), [`docs/full-loop-delivery-review-and-closure.md`](full-loop-delivery-review-and-closure.md), [`docs/full-loop-checkpoint-and-context-recovery.md`](full-loop-checkpoint-and-context-recovery.md), [`docs/project-closure-and-final-delivery.md`](project-closure-and-final-delivery.md) |
| **L5 · Validation & Evolution** | Static protocol validation, regression scenarios, cross-host conformance benchmarks, and evidence-gated Skill evolution | [`docs/validation.md`](validation.md), [`docs/skill-evolution.md`](skill-evolution.md) *(repo-only: `scripts/`, `tests/`, `evaluations/`)* |
| **L6 · Distribution & Host Integration** | Pure-runtime manifest, cross-platform native installers, and marketplace discovery manifests | [`docs/installation.md`](installation.md), [`distribution/managed-files.txt`](../distribution/managed-files.txt), [`agents/openai.yaml`](../agents/openai.yaml) |

## Non-Negotiable Architecture Invariants

1. **Zero Runtime:** LoopPilot adds no executable engine, background scheduler,
   hidden state database, or replacement planner.
2. **Host-Native First:** Defer to the host's Goal, Plan, Todo, Memory, and tool
   permissions; shared Markdown files are optional continuity projections, never a
   competing Planner.
3. **Two-Axis Governance Decoupling:** **Product Risk** determines review,
   validation, and evidence depth; **Coordination Necessity** determines whether
   Full Loop governance is required. Risk alone never forces Full Loop Ledgers,
   and retaining Lightweight never waives risk-required checks.
4. **Single Authority per Lifecycle Fact:** Each Project, Loop, Task, Finding, and
   Recovery status has exactly one authoritative source; every copy is a boundary-
   labelled derived projection checked against authority.
5. **Role Separation Is Not Agent Independence:** Logical role names (Supervisor,
   Worker, Reviewer, Integrator) organize responsibility, not isolation. One Agent
   switching role labels never creates independent reviewer isolation.
6. **Observed Evidence and Narrow Authority:** Never claim unobserved checks,
   invented host capabilities, or expanded commit/push/release/deploy permissions.

## Canonical Ownership Map

| Concept | Canonical Definition | Supporting Guidance & Examples | Maintenance Validation |
| --- | --- | --- | --- |
| **Activation, Proportionality & Core Loop** | [`SKILL.md`](../SKILL.md#1-activation-and-proportionality) | [`docs/lifecycle.md`](lifecycle.md), [`docs/skill-collaboration.md`](skill-collaboration.md) | `scripts/validate.py`, `tests/test_rc11_a2_evolution.py`, `tests/test_architecture_repair.py` |
| **Mode Selection & Ordered Reassessment** | [`docs/mode-selection-and-escalation.md`](mode-selection-and-escalation.md#authority-and-timing) | [`docs/protocol-modes-and-state-sources.md`](protocol-modes-and-state-sources.md), [`docs/protocol-load-profiles.md`](protocol-load-profiles.md) | `scripts/instruction_consistency_validation.py`, `tests/test_mode_reassessment.py`, `tests/test_instruction_consistency.py` |
| **Product Risk Calibration & Specialist Lenses** | [`docs/mode-selection-and-escalation.md`](mode-selection-and-escalation.md#product-riREDACTED-SECRET) | [`docs/mode-selection-and-escalation.md`](mode-selection-and-escalation.md#specialist-reviewers), [`docs/coordination-necessity-and-delegation-fallback.md`](coordination-necessity-and-delegation-fallback.md#deterministic-mode-cases) | `tests/test_v1_3_4_lightweight_semantics.py`, `tests/test_instruction_consistency.py` |
| **Coordination Necessity & Delegation Fallback** | [`docs/coordination-necessity-and-delegation-fallback.md`](coordination-necessity-and-delegation-fallback.md#coordination-necessity) | [`docs/multi-agent-coordination.md`](multi-agent-coordination.md#delegation-decision), [`docs/full-loop-quickstart.md`](full-loop-quickstart.md#2-critical-path-taREDACTED-SECRET) | `tests/test_mode_reassessment.py`, `tests/test_v1_3_full_loop_ergonomics.py` |
| **Lightweight Change Contract & Correction Semantics** | [`docs/mode-selection-and-escalation.md`](mode-selection-and-escalation.md#lightweight-change-contract-minimum) | [`docs/mode-selection-and-escalation.md`](mode-selection-and-escalation.md#correction-attempts-vs-verification-retries), [`docs/diagnosis-and-verification-methods.md`](diagnosis-and-verification-methods.md#1-root-cause-first-diagnosis) | `tests/test_v1_3_4_lightweight_semantics.py`, `tests/test_v1_1_methods.py` |
| **Shared Finding Severity & Lightweight Disposition** | [`docs/mode-selection-and-escalation.md`](mode-selection-and-escalation.md#shared-finding-severity-and-lightweight-disposition-rubric) | [`docs/full-loop-contracts-and-ledgers.md`](full-loop-contracts-and-ledgers.md#finding-ledger) | `tests/test_v1_3_4_lightweight_semantics.py`, `scripts/full_loop_validation.py` |
| **Four-Axis Review, Roles & Agent Independence** | [`docs/multi-agent-coordination.md`](multi-agent-coordination.md#reviewer) | [`docs/mode-selection-and-escalation.md`](mode-selection-and-escalation.md#review-independence-vs-completed-status), [`docs/diagnosis-and-verification-methods.md`](diagnosis-and-verification-methods.md#5-independent-read-only-static-review-for-high-risk-changes) | `scripts/protocol_validation.py`, `tests/test_high_risk_lightweight_review.py`, `tests/test_v1_3_4_lightweight_semantics.py`, `tests/test_v1_4_architecture_consolidation.py` |
| **Stop Outcomes, Verification Gaps & Authority** | [`docs/safety-and-stopping.md`](safety-and-stopping.md) | [`SKILL.md`](../SKILL.md#7-stop), [`SKILL.md`](../SKILL.md#8-safety-authority-and-interruption) | `tests/test_architecture_repair.py`, `tests/test_v1_3_4_lightweight_semantics.py` |
| **Observed Host Capability Contract & Degradation** | [`docs/host-capabilities.md`](host-capabilities.md#observed-host-capability-contract-and-degradation-matrix) | [`SKILL.md`](../SKILL.md#3-initialize-and-mode-selection), [`SKILL.md`](../SKILL.md#10-load-only-the-concern-you-are-in), [`docs/host-capabilities.md`](host-capabilities.md#capability-discovery) | `tests/test_v1_4_architecture_consolidation.py` |
| **Diagnosis, Red-Green, Reuse & Static/Impact Review** | [`docs/diagnosis-and-verification-methods.md`](diagnosis-and-verification-methods.md) | [`docs/architecture-pattern-selection.md`](architecture-pattern-selection.md) | `tests/test_v1_1_methods.py`, `tests/test_high_risk_lightweight_review.py` |
| **Project Doc Ingestion, Anti-Decay & Project ADRs** | [`docs/architecture-evolution-and-anti-decay.md`](architecture-evolution-and-anti-decay.md) | [`.looppilot/ADR-TEMPLATE.md`](../.looppilot/ADR-TEMPLATE.md), [`docs/protocol-modes-and-state-sources.md`](protocol-modes-and-state-sources.md) | `tests/test_v1_1_methods.py`, `tests/test_v1_2_living_arch.py` |
| **Lifecycle Authority & Derived Projections** | [`docs/lifecycle-authority-and-derived-projections.md`](lifecycle-authority-and-derived-projections.md) | [`docs/full-loop-contracts-and-ledgers.md`](full-loop-contracts-and-ledgers.md#state-source-invariants), [`docs/full-loop-quickstart.md`](full-loop-quickstart.md) | `scripts/lifecycle_consistency_validation.py`, `tests/test_lifecycle_consistency.py` |
| **Full Loop Execution, Delivery Review & Loop Closure** | [`docs/full-loop-delivery-review-and-closure.md`](full-loop-delivery-review-and-closure.md) | [`docs/full-loop-quickstart.md`](full-loop-quickstart.md), [`examples/full-loop-walkthrough.md`](../examples/full-loop-walkthrough.md), [`.looppilot/full-loop/README.md`](../.looppilot/full-loop/README.md) | `scripts/full_loop_execution_validation.py`, `tests/test_full_loop_delivery_review_closure.py` |
| **Full Loop Checkpoint & Context Recovery** | [`docs/full-loop-checkpoint-and-context-recovery.md`](full-loop-checkpoint-and-context-recovery.md) | [`docs/full-loop-quickstart.md`](full-loop-quickstart.md), [`.looppilot/full-loop/CHECKPOINT-TEMPLATE.md`](../.looppilot/full-loop/CHECKPOINT-TEMPLATE.md) | `scripts/full_loop_recovery_validation.py`, `tests/test_full_loop_checkpoint_recovery.py` |
| **Project Closure & Final Delivery** | [`docs/project-closure-and-final-delivery.md`](project-closure-and-final-delivery.md) | [`.looppilot/full-loop/PROJECT-ACCEPTANCE-TEMPLATE.md`](../.looppilot/full-loop/PROJECT-ACCEPTANCE-TEMPLATE.md), [`.looppilot/full-loop/RELEASE-READINESS-TEMPLATE.md`](../.looppilot/full-loop/RELEASE-READINESS-TEMPLATE.md), [`.looppilot/full-loop/FINAL-DELIVERY-REPORT-TEMPLATE.md`](../.looppilot/full-loop/FINAL-DELIVERY-REPORT-TEMPLATE.md) | `scripts/project_closure_validation.py`, `tests/test_project_closure_final_delivery.py` |
| **Cross-Task Skill Evolution** | [`docs/skill-evolution.md`](skill-evolution.md) | [`SKILL.md`](../SKILL.md#10-load-only-the-concern-you-are-in) | `tests/test_architecture_repair.py`, `tests/test_v1_2_living_arch.py` |
| **Pure-Runtime Packaging & Distribution** | [`docs/installation.md`](installation.md) | [`distribution/managed-files.txt`](../distribution/managed-files.txt), [`docs/validation.md`](validation.md) | `scripts/installation_doc_validation.py`, `scripts/c2_isolation_validation.py`, `tests/test_distribution.py`, `tests/test_v1_3_2_platform_manifests.py` |

## Change Discipline for Protocol Maintainers

When modifying any rule listed in the Canonical Ownership Map:

1. Edit the **Canonical Definition** first; keep supporting guides concise by
   linking to the canonical anchor rather than duplicating normative paragraphs.
2. Check every listed **Supporting Guidance** and **Maintenance Validation**
   entry for drift before finishing.
3. Do not introduce a new role, status enum, Ledger, Barrier, or runtime
   dependency unless justified by an explicit ADR and updated validators.
