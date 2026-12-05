# Workspace Retention Audit

**Know what must stay before deciding what can go.**

A read-only OpenClaw skill for long-lived workspaces: inventory storage, explain retention, and prepare evidence-based cleanup or migration review plans.

Version: **1.0.0 — stable read-only interface.** This is a planning tool, not an automatic cleaner, backup system, security sandbox, or migration executor.

## Who it is for

Operators with accumulated agent artifacts, multiple agent workspaces, unclear recovery dependencies, or an upcoming machine move. It is not intended for one-command cache deletion or automatic memory rewriting.

## Deliverables

1. A bounded metadata inventory with explicit gaps.
2. Keep/review categories and reasons, including unknowns.
3. Dependency, current-use and reconstruction evidence still required before cleanup.
4. A recoverable-move and restore-verification plan, not execution.
5. A migration retention checklist when requested.

Dry-run, Trash and manifests are established patterns, not unique inventions here. The focus is retention reasoning and honest evidence boundaries across workspace artifacts and runtime recovery.

## Local preview

Prerequisite: Python 3.9+ standard library on a POSIX host with directory-descriptor/no-follow support. No pip packages, Node, paid API, cloud upload or external cleanup skill is required.

```sh
python3 -B scripts/workspace_inventory.py --root /path/to/authorized-workspace
python3 -B scripts/workspace_inventory.py --root /path/to/authorized-workspace --max-entries 2000 --max-depth 16
python3 -B -m unittest discover -s tests -v
```

The root argument is required. The helper has no exclusion flag: a containing root with excluded or unauthorized subtrees must not be scanned. Use separately authorized narrower roots, or stop with a scope blocker. Retention labels do not prevent metadata enumeration. Entry limits must be 1–10,000 and depth limits 0–32; defaults equal those implementation ceilings. Larger values are rejected, not silently accepted. These limits are not hard CPU, memory or wall-clock isolation. JSON is printed to stdout. Keep real reports private; save only to an explicitly approved destination outside the scanned root. Do not pipe output into a deletion command.

For agent use, open SKILL.md using your platform's skill mechanism and resolve supporting files relative to that file. Merely storing this source does not enable it in a running agent or replace an installed internal skill. Native skill loading and permissions remain platform-owned.

## What the bundled helper does not do

- Read file bodies, credentials, raw transcripts, or infer user consent from filenames.
- Execute target builds, package hooks or scripts; install tools; access the network.
- Move, delete, compact databases, empty Trash, restart services, change schedules or merge memory.
- Prove files unused, automatically mark anything DISPOSABLE, or guarantee a consistent snapshot of a live filesystem.
- Turn apparent duplicates or allocated blocks into an estimate of reclaimable storage.

## Evidence and platform limits

The classification helper is deliberately conservative and heuristic; it does not discover runtime consumers. Its labels are observations or review hints, not authoritative ownership decisions. Hardlinks, sparse files, APFS clones/compression/snapshots, permission gaps, live mutations and path metadata require care. Directory access may update access-time accounting.

macOS host execution is tested during release preparation. Linux Python 3.9 and 3.12 synthetic execution passed in GitHub CI. Windows is unsupported; missing traversal safety primitives should fail closed rather than silently follow paths. See references/safety.md.

Read examples/REPORT.md for a synthetic report, references/report-contract.md for required evidence, and references/migration.md for what Markdown-only migration omits.

## Release boundary

Public source contains only generic instructions, helper code and synthetic tests/examples. Real workspace inventories, private logs, absolute home paths, credentials and local incident artifacts do not belong in this package. Release readiness and test results are recorded separately; publication requires final approval of the actual files, destination and license.

License: **MIT-0 (MIT No Attribution)**, approved by the project owner for 1.0. The original copyright notice remains in LICENSE. Downstream users may redistribute without retaining attribution; that does not erase this repository's history.

Original project / publisher: [simon5530](https://github.com/simon5530). [Source history](https://github.com/simon5530/workspace-retention-audit/commits/main/) records authorship and changes; the original v0.1.0 tag and its MIT license are unchanged. Platform scanner results and publication availability are registry-owned records, not a promise of zero warnings.

## 1.x compatibility policy

The stable interface is documented in [references/api-contract.md](references/api-contract.md); the machine shape is [report-schema.json](report-schema.json). Schema version 1.0 intentionally supersedes the pre-stable 0.1 report. Existing safety boundaries remain unchanged.

- Patch: compatible bug fixes, tests and clarifications.
- Minor: compatible optional capabilities or conservative recognition rules, with documented behavior changes. Exact heuristic labels/reasons for a particular filename are not a guarantee that it is disposable or a substitute for review.
- Major: incompatible CLI, required JSON shape, exit-code, accounting or safety-contract changes. A mutation executor is outside the 1.x scope.
- Reports remain unordered, live and partial when a gap occurs; consumers must test schema_version and complete, and must not execute path metadata.

Support covers only documented, tested runtimes. The pinned CI matrix targets Python 3.9 and 3.12 on Ubuntu 24.04 and macOS 15 Intel; configuration alone is not a passing test receipt. Python 3.9 compatibility is retained but that interpreter is end-of-life; use a supported Python release in deployments. Bugs need a synthetic reproduction and runtime version, not a real private workspace inventory. No service SLA or security certification is offered.
