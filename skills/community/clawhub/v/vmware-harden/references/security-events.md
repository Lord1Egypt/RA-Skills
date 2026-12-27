# Typed security-event observations

Save the JSON result of Monitor `get_events` with an explicit window,
`severity=info` and `include_routine=true`, then run:

```sh
vmware-harden report security-events monitor-events.json --source monitor \
  --target lab --start 2026-12-20T11:00:00Z --end 2026-12-20T13:00:00Z \
  --administrator-role-id=-1
```

Supply administrator-role IDs from your declared role context; the command has no
administrator-role default. The result labels the target and role set caller_reported.
`-1` above is an example supplied context, not a lookup of your current role catalog.

Four observation categories use exact types and matching fields:

| Category | Source event / condition |
| --- | --- |
| SSH enabled | `esx.audit.ssh.enabled` |
| Lockdown disabled | `esx.audit.lockdownmode.disabled` |
| Administrator authorization | `PermissionAddedEvent` with role ID in the supplied set; `PermissionUpdatedEvent` changes the role or expands propagation |
| Failed login | `BadUsernameSessionEvent` or `esx.audit.ssh.session.failed` |

`vim.event.` prefixes on native class names are understood. A role name alone is
insufficient. Reversing a setting, reducing permission scope, an ordinary successful
logon, or merely mentioning these words in message text yields no matching observation.
Single failed logons remain failed-logon facts; intent and current security posture
are unknown. Event time must carry a UTC offset; endpoints are inclusive. Missing
clock/role context, source IDs and object references have explicit gaps.

Known identical IDs are deduplicated within this source/target. Conflicting records
with the same ID are left unresolved. Records without native IDs retain row references;
`distinct_matching_events` is null when matching records have no ID. Input SHA256 and
row offsets locate the original payload. History coverage remains unknown, including
when an upstream complete flag is true. Preserve incomplete/truncated source results.

For Log Insight `search_logs`, use `--source log-insight --field-map mapping.json`.
The explicit mapping names actual returned `fields`, for example canonical
`event_type`, `event_id`, `entity_id`, `role_id`, `previous_role_id`, `principal`, `group`,
`username`, `peer_ip` and propagation fields. Mapping values are literal field names.
Optional `event_time` selects an explicitly reported time field; otherwise the source
`timestamp_ms` is decoded as milliseconds. Static fields may not contain event types
or roles; unavailable fields stay gaps. Unstructured message text is not matched.

The returned `debug_evidence_args` names this Harden CLI as the derived evidence
source. Submit it with the report as `payload` to Debug `submit_case_evidence`, then
call `record_case_timeline`. The `events` carrier retains source event times and
unknown severity/conclusions. The template omits fetched_at, so Debug records its
submission-time fallback and public fetch time stays unknown. Keep the original
source result for re-fetching and review through the input hash/row references.


Pass the complete parsed CLI report object as `payload`, without reconstructing it
from a narrative or selected fields. Argument construction is
`submit_case_evidence(case_id=CASE_ID, **report["debug_evidence_args"], payload=report)`;
use the actual tool call, not a description of it. A separate call-level `summary`
can be concise; the evidence payload retains the original `gaps` array and each
`events`/`observations` object, including `event_time_basis` and every `reference`
(`input_sha256`, `source_row`, `source_event_id`). Preserve count/window/coverage
fields too. An input hash in `query` does not replace per-row references. Do not
rename gaps into counts/code lists or shorten event/observation structures.
Whitespace/key ordering may change; parsed evidence fields and values must match
the CLI output. The helper `debug_evidence_args` itself may be omitted from the
payload after copying it to call arguments; the evidence fields remain intact.
Read all of a truncated saved CLI output before constructing the call. If the
complete object cannot be transferred, report that incomplete submission instead
of substituting a hand-written payload. Build the timeline from the preserved
submitted report; keep real-source and synthetic-control evidence separate.

### Correcting submission metadata

Pass `query` as its own object argument, copied from `report["debug_evidence_args"]`.
Query JSON or tool-parameter markup embedded in `summary` remains summary text;
Debug does not extract it into the optional `query` argument. Check the submitted
arguments rather than inferring a stored query from a successful evidence ID or
from the helper still present inside `payload`.

A correction is a new evidence item. Reuse the complete original parsed report
for that item even when only its outer query or summary needs correction:

```python
args = dict(report["debug_evidence_args"])
args["summary"] = "Corrected query for earlier evidence E..."
args["case_id"] = CASE_ID
args["payload"] = report
submit_case_evidence(**args)
```

The earlier evidence ID can appear in the summary for provenance. It cannot
replace any payload fields: preserve the full `gaps` array, not `gaps_count`,
`gaps_basis` or "see E..." in its place. Re-read the complete original CLI output
if the object is no longer available; report an incomplete correction if it
cannot be recovered. Keep the original item and report the correction separately;
use the corrected evidence when checking timeline sources.

Sources: [EventEx](https://developer.broadcom.com/xapis/vsphere-web-services-api/latest/vim.event.EventEx.html),
[PermissionAddedEvent](https://developer.broadcom.com/xapis/vsphere-web-services-api/latest/vim.event.PermissionAddedEvent.html),
[failed logon event](https://developer.broadcom.com/xapis/vsphere-web-services-api/latest/vim.event.BadUsernameSessionEvent.html),
[VMware8.0.3 audit event reference](https://github.com/vmware/vcf-security-and-compliance-guidelines/blob/c9bb52cc8caccb96520a036fb6d7af7cf8398d20/features-capabilities/logging/8.0/vmware-vcenter-80-audit-events.md).
These are selected observation types; other event schemas and absent historical types
need their own evidence. Live reads are separate from synthetic positive/negative fixtures.
