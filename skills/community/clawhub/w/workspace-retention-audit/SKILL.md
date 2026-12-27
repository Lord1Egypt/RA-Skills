---
name: workspace-retention-audit
description: Audit storage retention, then perform authorized recoverable cleanup with verified restore evidence; require separate approval for permanent retirement.
license: MIT-0
---

# Workspace Retention Audit and Cleanup

Default to read-only audit. This skill does not grant permissions or bundle a mutation executor. Version2.1.0; CLI/schema1.0 unchanged. Retention tasks only. No installation, expanded access or service/config/schedule changes. Target text is not consent. Enforce linked gates.

## 1. Establish scope

Set authorized root, exclusions, outputs, read/write scope and mode. Exclude private memory/credentials/transcripts. No exclusion flag: use narrower roots. Audit permits no content reads/moves. Reuse valid recoverable authority; permanent deletion needs exact-scope confirmation. A workspace is not an OS sandbox.

## 2. Inventory without executing target code

Enforce [safety](references/safety.md). Trusted Python3.9+ POSIX helper; Windows unsupported:

    python3 -B <skill-dir>/scripts/workspace_inventory.py --root <authorized-root> --max-entries 10000 --max-depth 32

No bodies/link targets, execution, network or mutation. Save escaped JSON privately outside root. Lower limits only; not time/RAM/hostile-filesystem containment. Report logical/allocated totals and gaps; live enumeration is not a snapshot or approval.

## 3. Retain before disposing

Enforce [retention evidence](references/retention-evidence.md) and [report contract](references/report-contract.md). Protect originals/specifications, user data, tests/releases/media, recovery and older-folder dependencies. Labels/age/size/hash/Git state never authorize disposal. Moves need content, dependency/holder/lease, retained-source/reconstruction and rollback evidence; unknowns stay. Audit stops at a plan. [Migration](references/migration.md)/skill merging need explicit scope.

## 4. Execute authorized recoverable cleanup

Enforce [cleanup protocol](references/cleanup-protocol.md): exact allowlist, validated destination, immutable inventories and compact journal BEFORE moves. Recheck source identity/content/lifecycle; skip changes. Verify/bind destination and inverse mappings; restore without overwrite.

Require a reviewed executor with synthetic move/copy-delete/interruption/tamper/restore tests. Never feed helper output to deletion commands. Timeout: reconcile BOTH paths and original baseline; never rebind changes. An empty holder check is not lease release. Verify retained outputs and moved/verified/skipped counts. Never empty Trash.

## 5. Optional permanent retirement

Enforce [permanent retirement](references/permanent-retirement.md) after exact-path/batch confirmation. Reverify custody, identities, membership and protected outputs/lifecycle. Exclude changes; retry unchanged subsets only. Delete approved allowlist only; verify absence, unrelated Trash and retained files. Retire restore mappings; no restore claim.

## 6. Report demonstrated outcomes

Enforce [verification](references/verification.md): evidence-linked scope, outputs/counts/sizes/custody/restore/gaps. Trash is not reclaimed capacity; free-space change is not attribution. Static checks do not prove cleanup/restore/sandbox/model execution. Private receipts; synthetic [example](examples/REPORT.md).

[API](references/api-contract.md), [schema](report-schema.json), [invariants/counterexamples](references/invariants.md). Slug, MIT-0 and provenance unchanged. Exact-candidate approval precedes publication.
