---
name: project-archive-cleanup
description: "Archive-clean finished, long-idle project directories — retain planning documents and result artifacts, strip execution traces (one-off scripts, import intermediates, scrape snapshots, console logs, superseded versions, byte-identical duplicates). Use when asked to clean up project leftovers, reduce process noise, or archive completed work. Always read-only scan first, then a two-phase backup-and-delete with batching for the safe-delete threshold."
description_zh: "项目归档清理：保留策划与结果，剥离执行过程痕迹"
description_en: "Project archive cleanup"
disable: false
agent_created: true
version: "1.0.7"
slug: "project-archive-cleanup"
displayName: "project-archive-cleanup"
---

# project-archive-cleanup

## When to use

- A project is described as finished or long-idle and the ask is to reduce process residue — keep the planning and result layer, drop the execution layer.
- Periodic workspace hygiene alongside a disk health check.
- After iterative work left several near-identical versions of one deliverable.

Do **not** use for: active projects (last activity < ~14 days), the runtime dir itself (`~/.workbuddy`, a disk-health job), or any unit holding private or company-restricted data without explicit sign-off.

## Steps

1. **Scope the units.** Enumerate top-level dirs plus one level under the main project root. Skip `.git`, `.venv`, `node_modules`, `__pycache__`, `site-packages`. Record size / file count / last-activity / process-file ratio per unit.
   - Reusable scanner: an `outputs/scan_projects.py`-style walk that reports `size / files / last activity / process-file count` per unit.

2. **Classify each unit** before touching anything:
   - **Active** (last activity < 14d) → out of scope.
   - **Restricted** (company or brand campaign material, anything with holdings or PII) → list as "needs sign-off", do not clean.
   - **Finished + idle + unrestricted** → in scope.

3. **Apply the keep/strip rule:**
   | | keep | strip |
   | --- | --- | --- |
   | planning | PRD, strategy, checklists, changelog, history index | — |
   | result | latest deliverable, report, source, cloud functions, config, result data | byte-identical duplicate copies |
   | process | superseded versions needed for audit, source recovery, reproducibility, or unresolved dependencies | separately approved disposable scripts, intermediates, snapshots and logs |

4. **Prove "duplicate" with sha256, never by name or size.** Size equality is not identity. Recurring shapes: two identical page snapshots from the same browser run; report copies identical to files already in the result dir; a `before-*.docx` identical to the final stage output.

5. **Check references before deleting a script.** Grep the project for the base name, then judge the *source* of the hit:
   - A hit only in a housekeeping note or changelog is not proof that a script is disposable. If no separate dependency and recovery check is available, keep it.
   - hit in a **result doc** (e.g. a test report) or it is an **operational script** → keep, otherwise the result file loses its referent.

6. **Keep skill and dependency copies unless their active installation and a recoverable replacement are proven.** Report unresolved copies as Keep. Never remove any copy without separate approval for the exact paths.

7. **Two-phase execution.** Produce a read-only report with each exact candidate path, size, hash and proposed disposition: `keep`, `archive`, or `eligible for trash`. Default superseded versions to `archive` or `keep`, not `eligible for trash`. Listing a path or approving its archival does not approve its deletion. No mutation follows without separate explicit approval of exact paths and actions. Broad personal locations, system directories, and runtime directories are out of scope.
   - Treat any limit or denial as a stop. Do not use recursion, alternate interfaces or multiple processes to bypass it. If approved file changes are supported, use the platform trash mechanism for removal; stop on the first discrepancy.
   - Do not delete directories. Process at most ten approved files per batch; verify each result before continuing. For an archive, verify the archived copy first and reconcile the approved source disposition separately. For trash, verify the original is absent and the retained copy still matches. If the current path, size or hash differs from the manifest, stop that batch.

8. **Back up before any approved move or trash action.** Use a destination outside the scanned root, then verify each approved source path against its retained copy by size and SHA-256. Verify the backup before changing any source and report its location.

9. **Report newly empty directories** without deleting them.

10. **Write the outcome** into the health/archive report: what was stripped, what was kept and why, the backup location, and a "needs your call" table for restricted or private items.

## Pitfalls

- **"Long idle" is not "dead".** Check whether a copy is the only surviving instance before judging it disposable.
- **Same size ≠ same file.** Always hash. Files that look like a pair by name can differ by tens of KB.
- **Version series are the trap.** Keep the newest + the history index; superseded chains (earlier `vN` when a later version exists elsewhere) are the noise, but recent mid-series versions (last few days) belong in "archive, don't delete".
- **Volume is a poor success metric.** A cleanup of many items may reclaim very little disk — the value is structural, say so instead of selling a number.
- **Do not blanket-delete 0-byte files.** Virtualenv trees are full of legitimate empty `__init__.py` / `py.typed`.
- **Windows reserved names** (`nul`, `con`) are not safe file candidates. List and exclude them rather than switching to a low-level deletion API.
- **Trusting a backup command's exit code** — verify every affected path, size and hash before moving any original; sampling or a partial copy is not a backup.
- **Putting the backup inside the source tree** — move the backup outside the scan root and enumerate again; a nested backup can be recursively copied and inflates both file counts and cleanup claims.
- **A source file changes after inventory:** Recheck the approved relative path, size, and SHA-256 before acting. Report changed entries separately and wait for renewed approval.
- **A manifest spans multiple roots:** Bind it to the user-approved root and resolve every entry within it. When a symlink, junction, or cloud placeholder obscures the target, report it without following or changing it.

## Verification

- Recheck only the exact approved paths after each action; reserved names stay excluded.
- Backup integrity: check every affected entry's path, size and content hash.
- Re-run the unit scanner and report before/after file counts and process-file counts per project.
- Confirm no result file lost its referent: spot-check docs that named a deleted script.
- Duplicate removals are backed by a full content hash comparison, and the report lists the hash and both paths for each removed copy; equal size alone is never used as proof of duplication.

## Reference

The verification report should record the approved scope, what was preserved, the checked backup and items held for review.
