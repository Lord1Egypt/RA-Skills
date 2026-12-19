# Recoverable cleanup protocol

This is an execution specification, not a bundled executor. Use only a reviewed task-scoped implementation under existing host policy. Metadata classifications are not executable inputs.

## 1. Evidence and destination before mutation

Review exact source roots/files with a reason, current consumer/holder/lease evidence, retained originals/reconstruction and applicable authorization. Inspect contents; exclude specifications, authored originals, current tests, real data and unknowns from otherwise generated-looking trees. Reject ambiguous paths, unsupported special files and unintended source symlinks/ancestors. Do not follow internal links outside scope; record link targets when permitted.

Validate an actual host-supported recoverable Trash/destination, its ownership/type, containment and collision-free batch path. A directory named Trash is not enough. Preserve the original path layout and inverse restore mapping. Restrict report access; never put credentials or raw transcripts in it.

Store immutable per-root inventories separately: relative path, type, device/inode/link count, mode, file size/mtime/hash and allowed symlink target. Store destination identity only after destination verification, in separate immutable records. The compact progress journal references inventory files and their integrity digests, source/destination mappings and statuses. Do not embed all file inventories or all destination identities in every progress update. Save evidence durably before moving anything; atomically update only small progress records afterward.

## 2. Recheck and move

Immediately before each move, recheck exact source identity/content, relevant holders/lifecycle eligibility and destination containment/nonexistence. Skip changed/uncertain items; do not refresh the original baseline to manufacture a pass. Same-volume atomic rename is preferred when supported. Copy-delete needs explicit support and tests; inode equality after a copy is not required, content verification is.

Record moving before the operation. Verify destination relative paths/types, modes, file sizes/mtimes/hashes and link targets; confirm source absence. Bind verified destination identity and mark moved_verified. Stop only the affected item on uncertainty; preserve both sides and the original baseline.

## 3. Interrupted retry

Read the journal and inspect BOTH source and destination before any retry. Pending source-only: require original identity/content then move. Destination-only: verify original content before completing the receipt; if destination identity was already recorded, require it unchanged. Both present, neither present, recreated source or changed destination: retain everything and diagnose. Do not rebind changed destination evidence or repeat an unknown operation. A timeout/accepted background command is not completion; own its terminal result through the supported continuation contract.

## 4. Restore and test

Verify current destination contents and its bound identity; require original source absent. Validate original parent containment, then restore without overwrite and verify original contents. Synthetic tests must cover same-volume move, copy-delete where supported, interrupted post-move resume, source change, destination corruption/replacement, recreated source, symlink/ancestor escape and restore refusal. Unsupported cases must fail closed.

## 5. Accept

Verify retained canonical deliverables and affected helpers with the cheapest meaningful checks. Do not rebuild large caches just to prove their cleanup or restart working services as polish. Report moved/verified/skipped separately. Directory reduction, logical bytes, allocated blocks and physical free-space changes are different measurements. Trash is not emptied by this protocol; permanent retirement is a distinct authorization and verification phase.
