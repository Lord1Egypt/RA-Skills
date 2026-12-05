# Synthetic workspace retention report

This is a fabricated example, not a scan receipt, measured disk usage, cleanup result, or evidence from any private machine.

## Scope

Authorized root: a disposable example workspace. File bodies and real credentials were not inspected. Inventory is read-only. Dependency and holder checks: not_run. Runtime/health/backup checks: not_run.

## Example review

| Relative path | Label | Action | Reason / blocker |
|---|---|---|---|
| AGENTS.md | ACTIVE | retain | Operating instructions, not removable because large |
| memory/notes.md | ACTIVE | retain | Original memory; no automatic rewriting |
| project/source.py | SOURCE | retain | Authored code |
| project/results.xlsx | SOURCE | retain | Unique editable result, even though not Markdown |
| .pytest_cache/blob | REVIEW_GENERATED | review_only | Name resembles generated output; consumers/leases and reconstruction not checked |
| build/custom_rule.py | SOURCE | retain | Source precedence over generated-folder hint |
| cache/runtime.sqlite-wal | REQUIRED-RECOVERY | retain | Database sidecar remains protected under a cache path |
| rollback/source.tar.gz | REQUIRED-RECOVERY | retain | Archive may be the only recovery source |
| old-unknown.opaque | UNKNOWN | retain | Age/name/size do not establish disuse |
| __pycache__/ | EMPTY-EXPECTED | retain | Observed empty generated-name directory; emptiness does not imply unwanted |
| linked-project | UNKNOWN | retain | Symlink skipped; target not scanned |

## Proposed next action

Review .pytest_cache/blob only if cleanup remains requested. Required evidence: producer/consumer references, current task/lease ownership, retained recreation source and exact authorization. Missing evidence blocks cleanup.

No move is authorized or performed. A later independent executor must recheck exact paths, produce a private restore manifest, verify contents at the destination and exercise interruption/tamper/restore tests. These tests are not implemented by this inventory release.

## Outcome

- Files moved/deleted: 0.
- Disk capacity freed: not measured; none claimed.
- Migration/backup/restore: not_run.
- Live filesystem completeness: not guaranteed.
- Unknown and protected material: retained.
