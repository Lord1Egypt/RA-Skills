---
name: iteration-review
license: MIT
metadata:
  author: ichenpipi
  version: "1.0.0"
description: >-
  Feature-, iteration-, or full-repo codebase review and phased refactoring.
  Use for multi-file feature wrap-up, code decay, tech debt,
  rule/comment/doc drift, dead code, modularization or decoupling,
  需求/迭代/全项目代码 Review, 阶段代码复盘, 代码腐坏, 注释/文档过期,
  架构整理与重构. Not for single-commit or tiny-PR diff reviews.
---

# Iteration Review

Write reports, plans, and progress updates in the user's language. Repository rules and explicit user instructions take precedence over this skill.

## Phase 1: Scope & Read-Only Audit

Phase 1 is strictly read-only: never run commands that modify repository files, build outputs, or lockfiles (e.g., `--fix`/`--write`, disk-writing builds, package installs, or in-place codegen). Follow project search and tool restrictions throughout Phase 1 (including caller lookups and reference checks—if broad text scans are restricted, scan module by module or use approved query tools).

1. **Read root baselines**: Inspect root project docs, dependency manifests, and any task or decision log (e.g., `AGENTS.md`, `CLAUDE.md`, `README.md`, architecture docs). Extract structural boundaries, search/tool restrictions, VCS conventions, terminology guidelines, and verification commands.
2. **Define scope, exclusions, and local baselines**:
   - **Default (Iteration Scope)** — resolve in priority order:
     1. User-named modules, directories, files, or explicit commit/changelist range.
     2. Current iteration diff:
        - Branching VCS: the **union** of commits since merge-base with the default branch and uncommitted working-tree changes (**including untracked non-ignored files**). If on a stacked branch, detached `HEAD`, shallow clone, or if a stale base makes the diff unexpectedly large, confirm the base branch or commit before scanning.
        - Changelist-based VCS (e.g., Perforce): the sole non-empty pending changelist (including `default`).

     If no clear boundary exists (clean tree on default branch, non-VCS directory, zero or multiple non-empty pending changelists) or unrelated dirty edits are mixed in, ask the user to confirm the baseline before scanning.
   - **Explicit (Full-Project Scope)**: Expand Primary Scope to the full repository only when requested.
   - **Large-scope circuit breaker**: When any Primary Scope (full repository, user-named large directory, or oversized iteration diff) is too large to audit exhaustively in one pass (e.g., hundreds of source files or a large monorepo), run a directory and quantitative triage first, propose prioritized subsystems or a batched plan, and confirm the target subset with the user—never silently sample and report clean.
   - **Primary Scope vs. One-Hop Indirect Impact**:
     - Run all six audit lenses on modules and files in **Primary Scope**.
     - When Primary Scope is smaller than the full repository, audit **one-hop indirect impact** (direct callers, shared contracts, registries/bindings, schemas/configs, and affected docs) only for contract compatibility, boundary coupling, binding consistency, and doc/schema drift—do not surface unrelated legacy debt from untouched callers.
     - When a direct reference is only a pass-through barrel, re-export, or workspace entrypoint, follow through to the direct consuming modules (still bounded by the high fan-out circuit breaker) and include affected downstream verification commands.
   - **High fan-out circuit breaker**: When a shared symbol has too many callers to audit exhaustively (e.g., dozens), audit its public contract plus representative or high-risk call sites and record the unexpanded tail. Never flag dead code from a sample alone; for renames or signature changes without full reference verification, propose only a backward-compatible migration and note it in `Scope & Risk`.
   - **Layered exclusions**:
     - Always exclude build outputs, dependency caches, and third-party, vendored, or submodule directories.
     - Exclude generated code and generated type declarations from size, duplication, and lint scans, while allowing strictly read-only freshness checks (e.g., `--check`/dry-run mode, generating to an external temp directory for comparison, or direct inspection against source schemas, templates, or assets).
   - **Local baselines & edit-detection baseline**:
     - After scope is confirmed, read package/module-local instruction files, manifests, and verification commands for every module in Primary Scope and any audited indirect-impact module.
     - Record the initial VCS revision/state (e.g., Git `HEAD` SHA or Perforce workspace baseline), the dirty-file list, and content-level fingerprints (e.g., SHA-256 or `git hash-object`) for initial dirty, untracked, and non-VCS files in audited scope (Primary Scope and audited indirect-impact files; or all audited files when VCS cannot reliably detect offline edits) so Phase 3 can detect post-Phase-1 external edits, including same-line changes.
3. **Run scoped quantitative scans & evaluate six audit lenses** (every finding requires concrete `file:line` or measured scan evidence):

   **Reference & binding safety guard (`fail-closed`)**: Before flagging dead code or proposing splits, renames, or modularization, verify tests, runtime or reflection hooks (DI, routes, registries), config and serialization keys, UI or asset bindings, and public contracts. Apply **`fail-closed`**:

   - When binary assets, dynamic bindings, or dynamically composed asset/localization keys cannot be statically verified or updated with available tools, record them under **Manual Verification Notes** instead of flagging dead code or destructive renames/deletes—or preserve external names behind a facade or redirector.
   - For wire-protocol and persisted schema fields, tags, or enum values (e.g., Protobuf, Thrift, DB, or persisted JSON), even zero static code references do not justify physical deletion or identifier reuse; keep them or propose a compatible deprecation/reservation path.

   1. **Constraint & documentation drift**: Check live code against repo rules, deprecated APIs or base classes, conventions, terminology, docs, registries, code comments (flag stale, contradictory, misleading, or rule-violating comments—never subjective style taste), and freshness of generated schemas or declarations (flag both workarounds bypassing stale declarations and manual edits made directly to generated files so Phase 2 confirms whether regeneration may overwrite them).
   2. **Structural & boundary decay**: Rank largest source files in Primary Scope as a **triage signal only** and map cross-module or file-level imports/includes to surface multi-responsibility monoliths, circular dependencies, layer inversions, internal details leaked across public boundaries, and shared domain models trapped inside a single feature folder. Recommend a split only when a file mixes distinct responsibilities or change reasons, never for line count alone.
   3. **Duplication & modularization**: Spot repeated core logic (e.g., validation, parsing, adapters), duplicated UI layers (e.g., components, templates), re-implementations of existing repository utilities, and shallow pass-through wrappers. Converge into cohesive, small-interface modules with clear ownership.
   4. **Dead code & iteration residue**: Identify candidates in Primary Scope (unused symbols, fields, or state, stale flags, unreachable or commented-out dead code, resolved or obsolete `TODO`/`FIXME`/debug comments, zombie registrations, orphan assets or localization keys, unused dependencies) and verify unused status across repository-wide references under the high fan-out circuit breaker and `fail-closed` guard.
   5. **Data integrity, concurrency & hidden risks**: Inspect persistence atomicity, concurrency races, resource leaks, initialization or hot-reload ordering hazards, swallowed errors, and security boundaries.
   6. **Verification gaps on high-risk changes**: Check whether critical state machines, persistence, parsers, or security paths lack automated tests or required contract/runtime checks. Note recommended test scope and rationale for Phase 2 approval.

**Phase 1 exit criterion**: Scope, exclusions, edit-detection baseline, and any unexpanded fan-out, unaudited subsystems, or unverifiable areas are recorded; all six lenses have evidence-backed evaluations (concrete findings, or clean with a one-line summary of what was checked).

## Phase 2: Prioritized Report & Approval Gate

Open with one sentence stating the audited Primary Scope, indirect-impact scope, exclusions, and any unexpanded, unaudited, or unverified boundaries.

If all six lenses have zero actionable findings, present a concise check summary (including any **Manual Verification Notes**) and finish cleanly. Otherwise:

- Group actionable findings into three severity tiers with global sequential numbering so the user can approve selectively (e.g., `"fix 1–5"` or `"fix all"`); skip empty tiers:
  - **P0 — Must Fix**: Confirmed bugs, data-loss/race risks, security issues, or hard project-constraint violations.
  - **P1 — Should Fix**: Cross-module cycles, misplaced shared models, monolith splits, high-value deduplication/modularization, and high-risk verification gaps.
  - **P2 — Cleanup**: Dead state/code, commented-out or obsolete `TODO`/debug residue, orphan assets/keys, unused dependencies, stale or misleading comments, terminology alignment, and documentation sync.
- For each numbered finding, provide four concise fields:
  - **Location & Evidence**: Exact paths, line ranges, or measured counts.
  - **Problem**: Concrete failure mode, drift, or maintenance cost.
  - **Proposed Fix**: Clear target structure or remediation; when multiple viable architectural directions carry meaningful trade-offs, state the recommended option and briefly note the alternative.
  - **Scope & Risk**: Affected callers/modules and any prerequisite dependency on another numbered item; explicitly call out breaking changes to public interfaces or persisted schemas, `fail-closed` facades or unverifiable bindings, manual edits in generated files that regeneration would overwrite, new long-term tests, or dependency changes.
- List any **Manual Verification Notes** (items requiring editor/human inspection or unconfirmed runtime checks that cannot be safely auto-edited) in a separate unnumbered section so `"fix all"` never triggers unsafe edits.
- Include a one-line summary of any clean lenses so the user sees what was verified with zero issues.

**Approval gate**:

- Stop after presenting the report and wait for explicit user approval before modifying files. Generic `"review and fix"` prompts request the full three-phase workflow and still pause here.
- Pause may be waived only when the user explicitly requests direct editing in one pass (e.g., `"edit directly without pausing"`) or a repo automation rule exempts it.
- Even under a waiver, still generate the Phase 2 numbered findings first, auto-authorize only non-breaking, single-direction items, and defer and list any items involving breaking public/schema changes, multi-option architectural trade-offs, overwriting manual edits in generated files, new long-term tests, dependency changes, or any item depending on a deferred prerequisite for explicit approval (if zero auto-authorized items remain, stop here without entering Phase 3).

## Phase 3: Phased Refactoring & Invariant Verification

Enter Phase 3 only after Phase 2 approval (or under a waiver or exemption above) and when at least one numbered item is authorized. Before editing any file, read [`references/phase3-refactoring.md`](references/phase3-refactoring.md) and follow it end to end.
