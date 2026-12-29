# Selected historical security report (MVP3, unreleased)

`vmware-harden report security` and MCP `get_security_posture_report` project
an **explicit** existing Twin snapshot, target and asset inventory. The new path
opens DuckDB read-only and performs SELECTs. It does not scan, evaluate rules,
migrate the database, load paths from report references, or run remediation.
Existing `report`, `report care` and scan behavior is retained.

```sh
vmware-harden report security --db /absolute/path/twin.duckdb \
  --snapshot '<recorded-snapshot-id>' --target '<recorded-target>' \
  --asset-id '<exact-stored-node-id>' --format json
```

Repeat `--asset-id` for every selected asset. Copy IDs from existing captured
records; do not infer them from names. This report never chooses the latest
snapshot. `--before '<earlier-snapshot-id>'` requests comparison against the same
explicit inventory. `--evaluated-at '2026-12-28T12:00:00Z'` fixes an aware report
clock; the default is now. `--max-age-hours 168` is a positive integer interval.
A failed command exits 2 with a controlled diagnostic; unknown evidence is a
successful report, not a compliance gate. JSON and `--format text` retain the
same fields (text has a heading and indented JSON).

MCP arguments are `snapshot_id`, `target`, `asset_ids`, and optional
`before_snapshot_id`, `evaluated_at`, `max_age_hours`, `source_reports`,
`context_evidence`. It reads only the server-configured Twin; there is no caller
file-path argument. Existing Policy/audit/role enforcement applies. The local
report uses Harden's existing `local` Policy environment, including when the
recorded target name refers to a production source. Only this new entry resolves
an explicit snapshot target for target-limited roles without a live AIops profile;
its internal call scope is restored on return. Scan/default-target resolution is
unchanged. The body still rejects a snapshot whose recorded target differs.
Known Policy/budget refusals use a sanitized SDK failure frame and retain the
original single denied/budget audit boundary.

## Reading the result

- `scope: historical_selected_snapshot`, `current_effective: unknown`; generated
  UTC, recorded start/end, time basis, freshness, source locators and hashed exact
  identifiers accompany the projection. Display strings are sanitized and may
  be shortened; identity hashes use full raw IDs. They identify records inside
  this selected Twin, not an authoritative vCenter/IdP identity.
- `selected_coverage` counts the explicitly requested assets. An absent asset is
  **not observed**, never deleted, fixed or not applicable. `snapshot_coverage`
  describes all recorded outcomes in that snapshot; its denominator is not the
  complete baseline rule universe. The mutable latest-node unmeasured summary is
  omitted (`null`); selected state uses captured `node_state` and its hash.
- Per-node recorded baseline pass/fail requires a completed scoped collection,
  valid captured hash, UTC provenance, a unique evaluated outcome with a rule
  fingerprint, and explicit judged-node membership. Collection denial/failure,
  data gaps, legacy/malformed evidence and missing targets yield `unknown` with
  a reason. Historical baseline version/maturity was not persisted and remains
  unknown. Current baseline definitions do not fill that gap.
- Four facts remain independent: exposure, mitigation, patch and baseline.
  Recorded baseline results cannot prove mitigation or running patched code.
  Persisted advisory findings are historical records; a current catalog is shown
  separately with its own source date/coverage. No-finding does not recover the
  unstored fixed/not-affected/not-applicable advisory subtype.
- Existing care conclusions remain under `original_care` with source labeling.
  New comparisons require compatible supplied identities, rule fingerprints and
  ordered fresh UTC windows; otherwise they stay unknown. A reused local node ID,
  missing asset, changed rule or ambiguous shortened identifier cannot establish
  remediation. Compatible claims say `resolved_in_provided_history`, `new_…` or
  `persistent_…`; current state stays unknown.

## Optional historical source claims

CLI `--sources /absolute/path/sources.json` accepts a JSON **list**, at most 1MiB;
MCP accepts that list directly as `source_reports`. Duplicate JSON keys, unknown
schema fields and unsupported types are refused/recorded unknown. This explicit
contract permits representing source applicability that old snapshots did not
persist. It does not authenticate the supplier or create live trust.

```json
[{
  "schema_version": 1,
  "kind": "security_report_evidence",
  "source_id": "synthetic.source",
  "target": "synthetic-lab",
  "snapshot_id": "synthetic-snapshot",
  "observed_at_utc": "2026-12-28T10:00:30Z",
  "assets": [{
    "asset_id": "synthetic-lab:host-42",
    "state_hash": "<exact-64-hex-captured-state-hash>",
    "identity": {
      "vcenter_instance_uuid": "11111111-1111-4111-8111-111111111111",
      "entity_type": "HostSystem",
      "entity_id": "host-42"
    },
    "not_applicable_rules": [{
      "baseline_id": "synthetic-baseline",
      "rule_id": "synthetic-rule",
      "rule_fingerprint": "<exact-64-hex-recorded-rule-fingerprint>",
      "basis": "object_kind_outside_rule_applicability",
      "evidence_ref": "synthetic:applicability-1"
    }]
  }]
}]
```

This is a **synthetic schema example**, not runnable platform evidence: replace
all placeholders with existing exact records. Bind target/snapshot/selected asset,
canonical captured hash and observation UTC within the completed snapshot window.
Provided typed identities must be compatible with the recorded collector type:
currently host→HostSystem, vm→VirtualMachine and datastore→Datastore. A mismatch
or an unassociated type remains unknown. A VM identity additionally requires `vm_instance_uuid` (BIOS UUID is insufficient).
`identity` may be null for explicitly unknown cross-run identity. The four allowed
applicability bases are `platform_outside_rule_applicability`,
`object_kind_outside_rule_applicability`, `version_outside_rule_applicability`,
`explicit_source_applicability`. A matching rule fingerprint and evidence reference
are required. Conflicting findings or duplicate source bindings stay unknown.
No target/data absence implies non-applicability.

CLI `--context /absolute/path/context.json` / MCP `context_evidence` accepts a
list of serialized MVP1 `deployment_security_report` or MVP2
`permission_exposure_report` v1 exports. Only selected typed historical fields are
projected. Current `verified`/effective flags, process identity and references do
not restore in-memory trust. Permission target mismatch is unknown; asset binding
remains unknown rather than equating a report's MoID with a legacy Twin node ID.
No referenced file is opened.

## Validation and missing sources

Local synthetic regression covers pass/fail, gaps/denial, legacy/no-target,
explicit non-applicability, reused identity/fingerprint/time, four-fact separation,
read-only file hashes, CLI/MCP and Policy refusal/audit. Engineering regression,
independent review and native Windows acceptance are reported separately.
Authoritative historical object identity, baseline version/maturity and per-node
nonaffected advisory source production are later source gaps; this report creates
no new collector or database migration. Native/real snapshots and model
interpretation need their applicable acceptance evidence before claiming them.
