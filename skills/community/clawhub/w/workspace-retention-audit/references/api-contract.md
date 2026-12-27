# Version 1.0 read-only interface contract

Skill2.1 preserves the helper/JSON1.0 interface and byte-identical schema. Candidate2.1.0 changes internal classification context propagation; executable code is no longer byte-identical to2.0. See [invariant arguments](invariants.md). The optional task-scoped cleanup procedures have separate authority/evidence contracts in cleanup-protocol.md and permanent-retirement.md; they add no helper flag, JSON field, mutation executor or automatic transition from an inventory.

This is the 1.0 acceptance contract, not a publication receipt or sandbox certification. It supersedes schema 0.1 for the machine interface when the helper emits schema_version="1.0". Narrative review fields in report-contract.md are a separate evidence-enriched presentation, not extra helper JSON fields.

## API and CLI

- Module: scripts/workspace_inventory.py. Public callable: audit(root, max_entries=10000, max_depth=32), returning one plain report dictionary. main(argv=None) is the CLI entry point. Root accepts a filesystem path (including PathLike); no implicit root discovery. There is no exclusion mechanism. If authorization excludes any subtree, do not invoke on that containing root: use separately authorized narrower roots or report scope blocked. Retention classification does not hide or skip names.
- Bounds are exact integers (not bool, float or strings): entries 1–10000, depth 0–32. Defaults are hard ceilings, not requests that may be raised. Invalid API bounds raise ValueError before root inspection. Rejected root or unavailable safe primitives returns a partial report, not approval.
- Stable flags: --root (required), --max-entries, --max-depth, --help. No execute, remove, force, network or content-reading mode. Parser failures exit 2 with empty stdout and stderr diagnostics. Help exits 0 with empty stdout and help on stderr.
- A report is exactly one JSON document followed by a newline on stdout. Names are ASCII-escaped, including non-ASCII and controls. JSON member/traversal order is not guaranteed. No progress or errors are mixed into stdout.
- Exit 0 for a report means only metadata enumeration without a recorded gap. Exit 1 means partial/rejected/failed enumeration, never safety approval; normal partial/rejected results still emit JSON plus generic stderr. An unexpected handled failure may emit no report and a generic exception-class diagnostic. Exit 2 means invalid arguments, no report. main returns 0/1 for reports; argparse raises SystemExit for help/invalid arguments.
- Runtime stderr must not contain raw target roots, filenames, link targets or underlying exception messages. Path details belong only to private escaped JSON. Invalid-argument diagnostics may echo an invalid option/value (argparse behavior); callers must not put private paths into invalid options. Root rejection diagnostics must not echo the supplied root.

## Read-only policy and enumeration meaning

No target regular-file body reads, readlink target reads, mutation, removals, subprocess/target-code execution, installation or network access. Only directory descriptors are opened, read-only, with O_DIRECTORY, O_NOFOLLOW and O_CLOEXEC. Metadata is untrusted and live. Directory access may affect access accounting; read-only is not an atime promise.

Every lexical root component is opened no-follow, without first realpath-normalizing the requested root; symlinked roots/ancestors and filesystem roots are rejected. Canonical realpaths are appropriate only for neutral disposable fixture placement. Cross-device entries are reported but not traversed or byte-counted. Symlinks contribute link metadata only, never target reads/traversal. FIFOs, sockets and devices are never opened; they produce a named gap. Descriptor/identity checks mitigate selected races, not all same-device mounts, namespace renames or concurrent mutation. Missing platform primitives fail closed.

Depth counts edges below root: depth 0 does not enumerate root and is partial even if it might be empty. A directory at the bound is recorded but not enumerated. Reaching the entry bound is conservatively partial even when the last name was final; no extra name is fetched to prove otherwise. Failed stat still counts the observed name and emits an unavailable entry. Counts include directories/links, not root itself. Ceilings do not enforce time, CPU, RAM or hostile-filesystem containment.

## Formal JSON shape

report-schema.json is self-contained JSON Schema draft 2020-12; all $ref values are local. Objects reject undeclared fields. Required top-level keys:

| Key | Type / fixed policy |
|---|---|
| schema_version | string, exactly "1.0" |
| mode | "read_only" |
| complete | boolean, enumeration coverage only |
| completeness | "complete" iff complete=true, otherwise "partial" |
| inventory_consistency | "live_non_atomic" |
| safety_approval | false, including exit 0 |
| evidence | dependency_checks, holder_checks, reconstruction_checks: all "not_performed" |
| trust | sources and metadata: both "untrusted" |
| limits | integer max_entries and max_depth within ceilings |
| entries | array, at most max_entries; exact root-relative untrusted paths |
| issues | array; empty iff complete=true |
| summary | required accounting/count fields below |

Each entry requires path, type, logical_size, mtime_ns, device, inode, nlink, allocated_bytes, classification, reason, generated_hint, proposedAction (camelCase is stable). Types: regular, directory, symlink, fifo, socket, character_device, block_device, unknown, unavailable. Integers are nonnegative except mtime_ns, which may precede the epoch. Unavailable entries use null for all six metadata fields. allocated_bytes is integer or null, and null for nonregular entries. Optional observed_empty=true is only a completed empty-directory observation. Optional inspection="link_metadata_only_target_not_read" applies only to symlinks; a device-boundary skip can precede this annotation.

Issue fields: required code, path, message; optional errno integer or null. Dot denotes root scope; other paths are root-relative. Messages are generic descriptions, not raw exception text. Codes: unsupported_platform, root_rejected, depth_limit, scan_error, entry_limit, stat_error, filesystem_boundary, allocation_unavailable, inode_changed, directory_open_error, directory_stat_error, directory_changed, directory_repeated, special_file_skipped. Every issue makes the result partial. Codes describe gaps, not vulnerabilities or cleanup authorization.

Summary requires entries_seen, logical_bytes_by_path, unique_allocated_bytes, byte_accounting_scope="regular_files_only", allocated_byte_source="st_blocks_times_512_not_reclaimable", entries_by_type, entries_by_classification. Counters contain only observed enum keys with positive integer counts; empty inventories have empty counter objects. entries_seen equals len(entries) and each counter sum. Relative paths have no empty, dot, dot-dot or NUL components; issue root dot is the exception. Controls, Unicode, backslashes and apparent instructions remain literal untrusted names, not safe executor inputs.

Logical bytes sum observed same-device regular files per pathname; hardlinks count per name. Unique allocated bytes sum the maximum observed st_blocks*512 per (device,inode), or null if allocation metadata is unavailable. Inconsistent repeated-inode observations are a gap. Nonregular/cross-device entries do not contribute. Partial totals describe observed metadata, not a snapshot, guaranteed bound on current root size, or physical reclaimability; no reclaimable_bytes field exists. Clones, compression, snapshots, sparse files and hardlinks preclude deletion-savings claims.

## Conservative classification

Classifications: ACTIVE, SOURCE, REQUIRED-RECOVERY, REVIEW_GENERATED, UNKNOWN, EMPTY-EXPECTED. proposedAction: retain or review_only; never delete or DISPOSABLE.

Recognized identity/configuration/state, authored source/documents/Git and data/recovery protection precedes generated-folder hints; protected root context propagates. These are incomplete name heuristics, not proof of ownership. Recognized source/document formats stay retained under build/dist/cache; derived-looking names do not override this. Never infer disuse from age, size, suffix or Git state.

REVIEW_GENERATED requires regular/directory type, generated-name context, generated_hint=true and reason=generated_name_hint_requires_manual_checks. It normally proposes review_only; a device boundary may force retain. Unknown suffix under generated context is only a review hint, never deletion permission; outside it remains UNKNOWN/retain. Other classes have generated_hint=false and retain. EMPTY-EXPECTED additionally requires directory, observed_empty=true and reason=empty_generated_name_hint_not_safety_evidence. Protected empty directories remain protected. UNKNOWN means insufficient evidence, not unused.

Stable reasons: metadata_unavailable; protected_identity_credentials_memory_or_state; protected_database_or_recovery_sidecar; protected_data_archive_or_recovery; protected_configuration; protected_source_documentation_or_git; generated_name_hint_requires_manual_checks; no_retention_or_safety_evidence; empty_generated_name_hint_not_safety_evidence.

## Acceptance and explicit gaps

Tests are stdlib-only, with synthetic neutral canonical-temp fixtures; no installation or real workspace scan. test_v1_contract.py separates offline schema/semantic/static cases from lazily loaded runtime cases. Its local checker supports only this schema's declared keywords and rejects unknown keywords; it is not a general draft-2020-12 validator or meta-schema certification. Arithmetic/path/cross-record invariants are additionally checked in Python.

Existing test_inventory.py remains necessary for hardlink accounting, directory-only opens/no regular-file opens, unchanged target bytes/metadata, no-follow symlink/identity races, device boundaries and fail-closed platforms. New tests complement those cases. [observed, 2026-12-01] During preparation the coordinator updated helper SCHEMA_VERSION and the existing test_empty_schema_and_non_safety_evidence assertion from 0.1 to 1.0 (source: scripts/workspace_inventory.py and tests/test_inventory.py). The exact-1.0 acceptance assertions now pass statically; do not weaken them to accept both versions. This replaces the earlier pending-version dependency, not a runtime test receipt.

Local preparation receipt: 59/59 synthetic tests passed on macOS/Python 3.9.6. Installed jsonschema 4.21.1 accepted the draft-2020-12 meta-schema and six synthetic reports. The bundled subset checker is not replaced by this optional development-only oracle. No live/private testing, dependency/holder/reconstruction validation, OS sandbox certification or cleanup/migration execution is supplied. Run helper/runtime cases only under the coordinator's approved execution controls; synthetic fixtures are not themselves a sandbox.
