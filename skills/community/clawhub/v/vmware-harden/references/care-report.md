# Snapshot care report

Compare two explicit snapshots in a local Twin database over one stable asset list:

```sh
vmware-harden report care --db /path/twin.duckdb \
  --target lab --before SNAPSHOT_A --after SNAPSHOT_B \
  --asset-id STABLE_NODE_ID --max-age-hours 168
```

Repeat `--asset-id` for each member of the shared inventory. Names are display labels;
use the stored node IDs. `--evaluated-at 2026-12-08T00:02:00Z` fixes the report clock.
Snapshot finish timestamps are scan-completion times, not individual API fetch times.

When adding timing differences, pair the snapshot ID/target with its own runner
record on a proven common UTC basis. Compute each row separately: command exit
minus that snapshot's finish is the post-completion runner gap; snapshot finish
minus start is scan duration; after start minus before start is the scan-start
interval. Keep the row identities and operands with any reported difference. Do
not substitute one interval for another or summarize unequal gaps with an inferred
range. If the runner/snapshot pairing or clock basis cannot be established, omit
that supplementary difference and state the missing pairing. API fetch time stays
unknown without its own source timestamps.

Both snapshots must belong to the explicit target. Proven UTC observation intervals
must be complete and nonoverlapping. Report reads open the database read-only.

The same asset denominator is used for both sides. Each asset falls into exactly one
bucket: time_unknown (unproven timestamp basis), collection_failed (snapshot failure or failed collector), unscanned (no node
or no recorded judged rule), expired (older than the configured threshold), or fresh.
An asset can have fresh evidence and still have individual unknown rules; freshness
counts assets with at least one recorded judgment, not complete rule coverage.

Changes are new, persistent, resolved or undetermined baseline findings. A resolved
finding requires the same recorded rule fingerprint, an actual per-node judgment on
both sides and fresh current evidence. Missing assets, changed rules, lost evidence,
old snapshots lacking comparison metadata and partial collection stay undetermined.
Observed additions and assets not observed now are listed separately. Absence never
establishes that an asset was removed or a vulnerability was fixed.

Exposure, mitigation, patch and baseline facts remain separate. Current baseline
facts are projected only from comparable baseline rules. Other facts stay unknown;
persisted advisory findings are available separately as historical evidence. No patch
or effective-mitigation conclusion is derived from a disappearing baseline finding.

New scans record rule fingerprints and judged node IDs alongside existing outcomes.
Old rows remain unknown. This command does not collect, remediate or schedule scans.
For real acceptance, use authorized read-only scans of the same target, retain the
actual observation interval and report inventory, and check unexpected omissions.

Snapshot writes use explicit naive UTC and record a time-basis marker only when both
start and finish used this contract. Old databases missing the column and mixed old
starts/new finishes retain original stored timestamps and unknown time reasons. Their
coverage uses the separate time_unknown bucket; freshness and risk comparisons remain
undetermined. No historical timestamp conversion is performed.
