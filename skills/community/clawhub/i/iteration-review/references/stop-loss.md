# Stop-Loss Rollback Protocol

Execute this protocol immediately when a Phase 3 step introduces new check failures relative to the active baseline (the pre-edit baseline, or the re-established baseline after an agreed compile-blocking P0 fix)—or when an agreed pre-Stage-1 compile-blocking P0 step fails to restore a compilable baseline—and the issue is not resolved within **1–2 targeted fixes inside approved scope**.

**Key term — `protected files`**: Files with pre-existing user changes, earlier-step edits, or no VCS tracking (including files created in earlier steps), each backed up under this step's per-step temporary directory (`<step-snapshot-dir>/<rel-path>`).

## Ordered Rollback Sequence

1. **Halt immediately**: Do not start any remaining Phase 3 steps.
2. **Undo this step's VCS operations and remove newly created paths**:
   - Execute all VCS undo and restore commands **per path** using this step's touched-file ledger; never run repo-wide, directory-wide, or wildcard rollback commands (such as hard resets, whole-tree checkouts or restores, working-tree cleans, or recursive depot reverts).
   - Undo VCS operations opened or staged by **this step only** (newly opened or staged adds, moves, deletes, and edits; when reverting a Perforce `p4 move`, always revert both paths together via `p4 revert <src> <dst>`), except **all Perforce operations on `protected files`** (defer those to Step 4 so revert and snapshot restore stay paired).
   - Delete every file newly created, moved-to, or newly generated in **this step**, then remove any newly created empty directories bottom-up (only directories created by this step)—**except** paths (and their newly created parent directories) that are the `moved-to` destination of a Perforce `protected file` move deferred to Step 4; clean up any leftover newly created empty directories for those paths after Step 4 completes.
3. **Restore clean tracked files**:
   - Restore files that were **tracked and clean before this step** from VCS (`HEAD` or depot).
4. **Restore `protected files` first, then generated outputs**:
   - **Non-Perforce `protected files`**: Copy every `protected file` modified, moved-from, overwritten by a generator, or deleted in **this step** from `<step-snapshot-dir>/<rel-path>` back to its original path.
   - **Perforce `protected files`** *(when reverting a move, pass both paths `<src> <dst>`; after any deferred move rollback, delete any leftover `<dst>` file and remove newly created empty parent directories for `<dst>` bottom-up; run whole-file VCS restore on a `protected file` only when immediately writing back its snapshot)*:
     - **Open state unchanged**: Already-open files (`edit`, `add`, `move/add`, `branch`, `integrate`) edited in place, or unopened offline/untracked files edited, moved on disk, or deleted without a `p4` command — restore the original path directly from its snapshot without running `p4 revert`.
     - **Changelist or filetype changed only**: Restore pre-step metadata via `p4 reopen -c <orig-cl> -t <orig-type> <path>` and write back its snapshot without running `p4 revert`.
     - **Open action changed in this step**:
       - `move/add`, `branch`, or `integrate` moved in Perforce: move back via `p4 move -c <orig-cl> <dst> <src>`, restore `<orig-type>` if changed, and write back its snapshot instead of reverting.
       - `move/add`, `branch`, or `integrate` deleted or reverted under accepted risk (or a move whose metadata cannot be losslessly restored): undo this step's pending delete if applicable, write back original bytes from snapshot, **keep the snapshot directory intact**, and flag the pending Perforce metadata for manual recovery in Step 7.
       - Unopened offline-modified or untracked file opened (`add`, `edit`, `move`, or `delete`): run `p4 revert`, ensure the original path is writable, and write back its snapshot without reopening.
       - Depot-backed `edit` file moved or deleted: run `p4 revert`, reopen via `p4 edit -c <orig-cl> [-t <orig-type>]`, and write back its snapshot.
       - Newly `add`ed file (pre-existing or earlier-step) moved or reverted: run `p4 revert`, restore from snapshot, and re-run `p4 add -c <orig-cl> [-t <orig-type>]` on the original path.
   - **Ignored generated directories (after all source files above are restored)**: For any snapshotted `.gitignore`d generated directory touched in **this step**, replace the directory contents from its snapshot (removing extra files generated during this step before restoring) so no newly generated residue remains; if an ignored directory only recorded a pre-step manifest, delete any files created outside that manifest and re-run the generator cleanly now that all sources are rolled back.
5. **Verify rollback integrity**:
   - Under VCS: inspect status and diff to confirm only pre-existing user changes and earlier completed steps remain, and no newly created, moved-to, or newly generated files from this step remain; if this step touched any `.gitignore`d generated directory, also verify it directly on disk against its snapshot or pre-step manifest to confirm contents match and no extra files remain.
   - Outside VCS: confirm every restored `protected file` matches its snapshot and all newly created, moved-to, or newly generated paths from this step are gone.
6. **Re-verify baseline, validate kept items, then clean up**:
   - **First (baseline re-check & fail-fast guard)**: Re-run fast checks (or the agreed substitute check) to confirm **no new failures relative to the active baseline**. If Step 5 integrity verification failed or fast checks introduce new failures relative to the active baseline, skip the full verification chain, **keep the snapshot directory intact**, update any project task or decision log with the rollback failure and snapshot path, and go straight to Step 7 to report the failure details, exact snapshot path for manual recovery, and three status lists.
   - **If at least one item was completed and kept**: Re-run targeted Phase 1 checks for every completed item and run the project's applicable verification chain (lint/type checks, automated tests, builds, and any required runtime or E2E verification); disclose any failed or unverified check and its impact in Step 7 (keeping the snapshot directory if needed for diagnosis).
   - **If zero items were completed** (Step 1 failed): Skip the full verification chain.
   - **Finally**: When Step 5 integrity verification passed, Step 6 fast checks show no new failures relative to the active baseline, and no manual Perforce metadata recovery is pending, remove all temporary scratch and snapshot directories created during Phase 3; then update any project task or decision log with the final partial progress, verification results, and block reason.
7. **Report three lists**:
   - **Completed and kept items**
   - **Reverted / blocked item** (with concrete failure evidence and root cause)
   - **Remaining unexecuted items**
