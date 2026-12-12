# Phase 3: Phased Refactoring & Invariant Verification

Execute only approved numbered items from Phase 2.

**Key term — `protected files`**: Files with pre-existing user changes, earlier-step edits, or no VCS tracking (including files newly created in an earlier step).

## 1. Pre-Edit Checks

Complete all four checks before modifying any file:

1. **Fast-check baseline & edit-detection check**: Run and record the active pre-edit fast-check baseline (lint/type/test status). Compare current VCS revision/dirty-file status (including offline edits where applicable) and recorded content-level fingerprints (e.g., SHA-256 or `git hash-object`) against the Phase 1 baseline; pause and confirm if the base revision moved or any approved target has dirty edits outside audited scope or was modified after Phase 1. If the baseline is compile-blocked or no automated fast checks exist, disclose the verification blind spot and confirm the strategy first (e.g., fix the blocking P0 first and re-baseline, or agree on a substitute check).
2. **Git index (staged) overlap**: Under Git, check whether any approved target has pre-existing staged (`index`) changes. Working-tree snapshots preserve file bytes, not index staging state; prefer plain working-tree file operations during Phase 3 (leaving staging to the user), and never run index-mutating commands (`git mv`, `git add`, `git rm`) on any file with staged changes (whether pre-existing or staged by an earlier Phase 3 step)—otherwise warn that stop-loss cannot restore prior index staging state and recommend committing or unstaging first unless the user explicitly accepts that risk.
3. **Prerequisite check**: Verify no approved item depends on an unapproved prerequisite; if one does, pause and clarify with the user before editing.
4. **VCS & task-log setup**: Follow project VCS conventions for checkout, add, move, and delete before modifying controlled files. Under Perforce, record the target pending changelist (`-c <cl>`) and bind Phase 3 opens to it; if an approved item would move, delete, or revert a file already open for `branch` or `integrate`, or delete or revert a file open for `move/add`, warn that stop-loss cannot losslessly restore that pending integration or move metadata and recommend submitting or shelving first unless the user explicitly accepts that risk. If the workspace uses a project task or decision log, record milestones there.

## 2. Per-Step Execution & Snapshot Protocol

Apply approved items in the stage order below, one independent item or tightly coupled group per step:

- **Per-step touched-file ledger & snapshot**: Maintain a per-step touched-file ledger throughout the step (including any 1–2 targeted fixes after a failure), recording modified, moved, or deleted clean tracked files, touched `protected files`, newly created, moved-to, or generated paths, newly created directories, and VCS open or stage operations executed by this step. Before this step modifies, moves, deletes, or runs a code generator over any `protected file`, copy each such file to a **per-step temporary directory outside the repository preserving its repo-relative path** (e.g., `<os-temp>/iteration-review-<run-id>/step-<N>/<rel-path>`), never overwriting an existing snapshot already captured for this step; under Perforce, also record each touched `protected file`'s pre-step open state, path, original changelist (`<orig-cl>`), and filetype (`<orig-type>`).
- **Derived schemas & declarations**: When fast checks depend on derived schemas or declarations, regenerate them in the same step:
  - Pause and confirm first if target generated files contain unapproved manual edits.
  - Prefer scoped generation commands. Whenever a scoped or full-output generator writes to a `.gitignore`d generated directory that fast checks depend on (or when only full-output generation exists), snapshot that output directory first (fall back to recording its pre-step file manifest only if snapshotting the directory is impractical, while still snapshotting any affected `protected files`).
  - Inspect actual changed paths after generation; on unrelated out-of-scope generated changes, restore affected clean tracked files from VCS and snapshotted `protected`/ignored files from their snapshots—or pause and confirm (always pause if an ignored directory only recorded a manifest). Treat a mid-run generator failure as a step failure triggering stop-loss (replacing snapshotted ignored directories from snapshot, or deleting newly generated files outside the manifest and regenerating cleanly after source rollback).
- **Same-step residue cleanup**: Remove imports, variables, or local helpers newly orphaned by the current step within the same step so strict lint and compile checks stay green.
- **Per-step fast check & stop-loss trigger**: Run fast checks after each step. If the step introduces new failures relative to the active baseline (the pre-edit baseline, or the re-established baseline after an agreed compile-blocking P0 fix)—or if an agreed pre-Stage-1 compile-blocking P0 step still fails to restore a compilable baseline—allow at most **1–2 targeted fixes within approved scope**. If failures remain unresolved, stop immediately, read [`stop-loss.md`](stop-loss.md), and execute its rollback sequence.

## 3. Stage Order

*(If the pre-edit baseline is compile-blocked and the user agreed to unblock first, execute the approved compile-blocking P0 fix before Stage 1 and record the re-established active baseline; if it fails to unblock after 1–2 targeted fixes, trigger [`stop-loss.md`](stop-loss.md) and do not enter Stage 1.)*

1. **Safety net (when tests are approved)**: Add approved characterization or verification-gap tests that pass on current behavior (prioritizing paths scheduled for structural splits). Pair bug-reproduction regression tests with their fix step in Stage 2.
2. **P0 fixes & constraints**: Resolve confirmed bugs (together with their approved regression tests in the same step), persistence or concurrency hazards, and hard rule violations.
3. **Modularization, decoupling & splits**: Extract shared modules or components, relocate misplaced shared models, break circular imports (prefer one-way listeners, events, or shared abstractions), and split multi-responsibility files. Update registries, exports, and verifiable external bindings in the same step, preserving `fail-closed` facades or redirectors where external bindings cannot be updated. *(If an approved dead-code item sits inside a file scheduled for splitting, remove that dead code before or during the split rather than migrating dead code into new files.)*
4. **Cleanup, declarations & docs**: Remove pre-existing dead code, residual assets or localization keys, and unused dependencies. Regenerate any remaining affected schemas or declarations, align comments and terminology, and sync project documentation.

## 4. Final Exit Criterion

Verify all items before reporting normal completion (if a step triggered stop-loss, use [`stop-loss.md`](stop-loss.md) Steps 6–7 as the single exit path instead):

- For every completed item, re-run its corresponding Phase 1 check to confirm the targeted issue is resolved and touched files introduced no new instances of the same class.
- Run the project's applicable verification chain (lint/type checks, automated tests, builds, and any required runtime or E2E verification); clearly disclose anything that could not be verified and why.
- Remove all temporary scratch and snapshot directories created during Phase 3, and finalize or update any project task or decision log.
