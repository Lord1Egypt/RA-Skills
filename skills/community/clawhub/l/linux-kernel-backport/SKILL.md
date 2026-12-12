---
name: linux-kernel-backport
description: "Use when backporting Linux kernel fixes or feature series to an older tree: patch-series replay, cherry-pick/git-am conflict triage, prerequisite-chain analysis, landed-backport validation, and delivery gates. Ships local validation tools, a publication-readiness inventory for landed vendor ranges, and an optional installer. Not for forward-port work or generic Git conflicts unrelated to kernel backports."
license: MIT
metadata:
  version: 3.0.0
---

# Linux Kernel Backport

## Overview

This repository is a self-contained skill package for Linux kernel backport work. It is an execution workflow with hard gates, not a bag of optional tips. Entry is always through the orchestrator; the orchestrator runs the state machine in `../../docs/state-model.md` and routes to the stage skill that closes the current state gap.

## Design Philosophy: Audit-First, Not Enforcement-First

The harness does **not** mandate a specific execution path. Agents may use `git apply`, `git am`, `apply-runner`, or any other mechanism to apply patches — the most efficient path for each patch is the right one. What the harness **does** enforce:

- **Phase gates** at key transitions (post-apply, pre-merge, final delivery, mid-work stop)
- **Evidence completeness** at verification time (every failed apply paired with a conflict record)
- **Escalation discipline** (only the blocked layer freezes; other layers must be completed or explicitly deferred)
- **Handoff integrity** (checkpoint, validation result, and Git state must agree)

The tools (`apply-runner`, `merge-state-guard`, `handoff-state-validate`) are **audit aids**, not mandatory intermediaries. Use them when they help; skip them when they add noise. The phase gates are the hard stops.

## When To Use

Use when the task involves any of the following:

- backporting a bugfix or feature to an older kernel tree
- identifying the minimum necessary patch chain for a commit or series
- deciding whether a patch is safe to cherry-pick, adapt, or re-implement
- classifying merge conflicts by semantic meaning rather than line overlap
- validating a landed backport and defining rollback boundaries
- producing resumable handoff for interrupted backport work

## Tier 0 — Always Available (read at entry)

1. `../../docs/state-model.md` — the state machine: what state you are in, what evidence is missing, what the next action is and why.
2. `../../docs/policy/invariants.md` — the global invariants (INV-1 … INV-8). These are the only non-negotiable rules; every other file references them by ID.
3. `../../docs/policy/escalation.md` — when and how to stop and escalate.
4. `../orchestrator/SKILL.md` — routing: state detection, evidence tracking, transition control.

Do not jump directly into a stage skill unless the current state gap is already unambiguous.

## Tier 1 — Task Relevant (load what the active stage declares)

- the active stage skill, which declares its own knowledge hooks
- `../../docs/knowledge-routing-map.md` when the orchestrator needs cross-stage routing context
- matching module profile from `../../knowledge/modules/README.md` when a subsystem family is involved

## Tier 2 — Evidence / Examples (only on demand)

- `../../knowledge/playbooks/` for evidence bars on specific risk families
- `../../knowledge/templates/` for output shapes

An ordinary backport must not force-load the whole knowledge base.

## Mandatory Gates

The gate checklist in `../../docs/mandatory-gate-checklist.md` maps every gate to a state-model transition. Re-check it before leaving analysis mode, and whenever a transition is attempted.

## Discipline Tiers — the floor never disappears, the ceremony scales

Discipline requirements scale with **mechanical complexity signals** (never
with your own judgement of "simple" — that discretion is exactly what
invariants like INV-3 guard against). Read the signals off preflight /
probe output. Both tiers start with requirement clarification (the F1-F7
pre-flight checklist).

| Signal | Tier L (light) | Tier C (staged) |
|---|---|---|
| probe conflict ratio | zero conflicts | any conflict, or unknown |
| prerequisites | none needed | any carried/created prerequisite |
| subsystem spread | single subsystem | cross-subsystem |
| series shape | linear replay | reverse layering / adaptations |

**Tier L minimum floor — one command:**

    bk deliver --repo ./target --base <baseline> \
        --author "Name <email>" --handoff ../backport-handoff.md

This runs validation presets, reconstructs apply facts from history,
synthesizes the checkpoint from those facts, and executes the full final
gate (purity scans included). Write the handoff document first; the tool
prints a fill-in template if it is missing. Everything else in the staged
flow is optional here.

**Tier C**: the full staged flow below — per-phase gates, per-apply
evidence, conflict records, validation evidence. Escalate L→C the moment
any signal changes (a conflict appears mid-replay = Tier C from that point).

The floor is identical in both tiers: clean tree, sign-off coverage,
commit-count truth, purity scans, external handoff. Only the ceremony
between them differs.

## Tool Invocation: the `bk` Dispatcher

All tools are invoked through the package's self-locating dispatcher `bk` —
you never need to know where this package is installed:

- after installation, `bk` is on PATH (`~/.local/bin/bk`): just run `bk <tool> ...`
- if not on PATH, run it via this file's own directory: `<this-skill-dir>/../../bk <tool> ...`
  (`bk` resolves every tool path from its own location, through symlinks)
- `bk list` lists all tools; `bk --help` shows usage; `bk path <tool>` prints a tool's absolute script path

Examples: `bk apply-runner --repo . --method git-am --patch 0001-x.patch`,
`bk prereq-probe --repo . --patch foo.patch`,
`bk handoff-state-validate --repo . --phase post-apply ...`.

## Package Map

- `../../ENTRYPOINT.md`: entry reference page (invocation summary, Chinese output aliases)
- `../../docs/state-model.md`: state machine (authoritative)
- `../../docs/policy/invariants.md`: global invariants (authoritative)
- `../../docs/policy/escalation.md`: escalation policy (authoritative)
- `../../docs/checkpoint-format.md`: machine-readable checkpoint records
- `../../docs/install.md`: installation overview
- `../../docs/usage.md`: per-environment usage (Codex / opencode / manual / other agents)
- `../`: orchestrator and stage-specific skills
- `bk` (package root): self-locating dispatcher for every tool below — `bk <tool-name> [args...]`; resolves its own directory through symlinks, so no absolute path knowledge is ever required
- `../../tools/backport-probe.py`: aggregate conflict probe; evidence lands in `<repo>/.backport/probe-NNNN.json`
- `../../tools/commit-msg-lint.py`: commit-message attribution checker (`--allow-patch-prefix` accepts subject prefixes); R9 advisory flags `Link:` hosts outside the kernel community set (hallucinated lore URLs)
- `../../tools/backport-branch-audit.py`: resume-audit mechanical draft (landed / missing candidates)
- `../../tools/backport-absorbed.py`: absorbed-patch fast-screen; candidates only, real diff evidence still required
- `../../tools/kb-find.py`: topic lookup across rules and module profiles
- `../../tools/backport-preflight.py`: git state facts; continuation safety stays a human/stage decision
- `../../tools/checkpoint-validate.py`: checkpoint shape and state-transition validator
- `../../tools/chain-manifest-lint.py`: chain manifest structure validator
- `../../tools/gate-evaluate.py`: state-transition evidence completeness evaluator
- `../../tools/validation-runner.py`: runs validation presets or a matrix file; canonical `.backport/validation-NNNN.json`; facts only; presets cover tree-clean, commit-count, sob-coverage, and provenance (claims-only attribution honesty against a local upstream clone: claimed shas exist, verbatim replays match by stable patch-id and keep the upstream author, diverging content must disclose its adaptation, `Fixes:` tags must be real and titled correctly, units must not be squashed or double-claimed, a local-repair label on verbatim upstream content is a mislabel; `--expect-units` pins the count; markerless commits and vendor publish-intent lines such as `Mainline:` are out of scope)
- `../../tools/baseline-diff.py`: records baseline compile diagnostics and reports new errors/warnings; arm64-first default; JSON facts
- `../../tools/precommit-check.py`: checks staged or committed C/H changes for conflict markers, lock-path review, newer helper syntax, duplicate definitions, and provenance; JSON facts
- `../../tools/deliver.py`: Tier L one-command floor - validation presets + history-derived apply facts + final gate; `--upstream` turns on provenance verification; a plan-declared gate baseline pins `--base` (drift blocks delivery); a plan-declared tier C refuses the floor, tier L requires zero-conflict probe evidence
- `../../tools/ci-final-gate.py`: CI-side final gate - re-derives every machine-verifiable delivery claim (presets incl. provenance) from repository state alone, outside the agent's control; for merge-request pipelines in vendor trees
- `../../tools/publish-marks-scan.py`: facts-only inventory of vendor-convention marks (internal emails, Change-Ids, tier lines, custom patterns) in a landed commit range; the tree's own conventions are authoritative, history is inventoried not judged - the output is the scrub list for any future public exposure
- `../../tools/merge-state-guard.py`: blocks hand-editing while rejects/unmerged paths/active git ops remain; requires conflict record before adaptation
- `../../tools/apply-runner.py`: optional single-patch executor persisting `.backport/apply-NNNN.json`; `--method git-am` commits and preserves the upstream author; direct `git apply`/`git am` stays fully supported
- `../../tools/auto-apply.py`: automation participant for unit landing - run it as the mechanical *first* apply attempt per semantic unit (three-tier degradation: mechanical apply -> anchor-request prep with resolution cache -> dependency symbol search); a tier-1 clean success never enters MERGE_BLOCKED. Facts-only; requires a clean tracked tree and restores it on any non-`applied` exit; emits `resolution_request` on conflict and `found_dependencies` on build failure; `--resolve-request` applies the agent's decision atomically (anchor-pattern verified) and caches it; `--unit` labels the semantic unit. Evidence files carry `passed`/`returncode` so the phase gates pair them like apply-runner results, and self-identify (`patch`, `patch_sha256`, `processed_at`) so the ledger can correlate attempts to units; every non-`applied` evidence owes one conflict record. See `../merge-conflict-triage/SKILL.md` Automation First.
- `../../tools/state-ledger.py`: derived per-unit state ledger for resume and audit - rebuilds each attempted patch's attempts, outcomes, bound conflict records, unpaired failures, and marker-based landed status from `.backport/` evidence + git history. Facts-only and always regenerable (INV-3: derived, never a second source of truth); feed it to `resume-audit` instead of correlating evidence files by hand.
- `../../tools/handoff-state-validate.py`: phase gate - `post-apply` (pairing), `pre-merge` (pairing + per-commit `bk precommit-check` content checks with `--base`), `final` (delivery; skip decisions must cite mechanical proof files, and a handoff claiming no follow-ups must bind to a tool-written `--fixes-scan` result), `partial` (any stop); every stop passes its phase gate
- `../../tools/public-surface-diff.py`: UAPI/ABI/public-surface signal detector
- `../../tools/rule-match.py`: path/keyword matcher for knowledge rules
- `../../tools/symbol-lookup.py`: cached C-identifier lookup (`.backport/symbol-cache.json`)
- `../../tools/prereq-probe.py`: lists identifiers a patch references but the target lacks (INV-6 candidates)
- `../../tools/commit-from-patch.py`: commit-message builder from patch headers (`--style` picks the marker form; default cherry-picked); pipe into `git commit -F -`
- `../../tools/upstream-diff-hint.py`: per-file target-vs-upstream divergence summary
- `../../tools/fixes-chain.py`: deterministic candidate discovery from `Fixes:` / `Stable-dep-of:` tags - missing-fixups sweep for follow-up rounds, dependency closure for one commit; candidates are hints needing semantic review, user selects (F6)

- `../../knowledge/rules/`: trigger logic and escalation conditions
- `../../knowledge/playbooks/`: evidence bars, misreads, and escalation wording, including `PB-BACKPORT-COMPILE-BASELINE.md`, `PB-BACKPORT-SEMANTIC-REVIEW.md`, `PB-BACKPORT-CONFLICT-PATTERNS.md`, `PB-HELPER-EPOCH-TABLE.md` (helper/API epoch lookup with introduction-commit evidence), `PB-CONFLICT-RESOLUTION-TAXONOMY.md` (symptom/justification/resolution), and `PB-VALIDATION-COMMIT-COVERAGE.md` (commit-scoped coverage validation)
- `../../knowledge/templates/`: output structure
- `../../knowledge/modules/`: subsystem-specific invariants and API-epoch guidance
- `../../docs/`: package architecture and knowledge routing

## Core Rule

Backport is not "move the patch text." Backport is "prove the fix still holds under the target tree's semantics, APIs, configs, and platform constraints." The invariants in `../../docs/policy/invariants.md` make this concrete: mechanical facts are not semantic proof (INV-1), apply failure is not skippable (INV-2), and repository state beats narrative (INV-3).

## Immediate Red Flags

If the current reasoning sounds like any phrase in the anti-recklessness list in `../../docs/policy/escalation.md`, slow down and re-check the mapped invariant.

## Quick Start

1. Read `../../docs/install.md`.
2. Read the usage guide for your environment.
3. Read `../../docs/state-model.md` and `../../docs/policy/invariants.md`.
4. Invoke `../orchestrator/SKILL.md`.
5. Let the orchestrator detect state, report missing evidence, and route.
6. Clarify requirements before touching the tree (`../requirement-clarification/SKILL.md`): read-only recon, then resolve the pre-flight checklist - source, target & baseline, scope, adaptation latitude, acceptance, candidates, constraints. Everything resolves → present the Execution Plan (fill `../../knowledge/templates/execution_plan_template.md` into `.backport/plan.md`: source list & layers, target baseline, marker style & authorship, adaptation latitude, acceptance level, tier) and ask the user to approve or name field changes - no tree work before approval. Write `<repo>/.backport/task-brief.md` either way.
7. Load the knowledge assets the active stage declares (Tier 1).
8. Write a checkpoint after every state change, and a handoff at escalation or stage completion.
9. Apply each unit by the most efficient path, mechanical first: `bk auto-apply` per unit (see `../merge-conflict-triage/SKILL.md` Automation First); plain `git am`, `git apply`, and `bk apply-runner` remain valid alternatives.
10. Gate each boundary with `bk handoff-state-validate --phase <phase>`: after applying (`post-apply`), before committing adapted work (`pre-merge`), at delivery (`final`, with `--handoff` outside the repo), and at any other stop (`partial`). Blocking conditions, pairing rules, purity scans, and examples live in `../../docs/mandatory-gate-checklist.md`.
11. Produce validation facts with `bk validation-runner` (presets cover the common checks; matrix files for custom ones) - claims bind to its `.backport/validation-NNNN.json`, never to a pipeline tail.
12. Tier L linear tasks may collapse steps 10-11 into one command: `bk deliver` (see Discipline Tiers above).
