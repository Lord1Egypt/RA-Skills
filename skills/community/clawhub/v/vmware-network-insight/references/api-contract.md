# On-prem API contract and limits

Reviewed 2026-11-26. See [endpoint manifest](api-contract.json) for each official
Broadcom operation page. This is a manually reviewed subset, not a vendor OpenAPI
export or a claim of product-version compatibility. SaaS has a different API base;
no automatic variant switch is implemented.

Authentication follows [NetworkInsight token authentication](https://developer.broadcom.com/xapis/vrealize-network-insight-api/latest/api/ni/auth/token/post/):
Authorization: NetworkInsight <token>. An operator provisions tokens outside this
skill. API token exchange/creation/refresh/revocation is not implemented. The auth
document labels expiry seconds but shows a millisecond-scale example; this skill
does not guess units or create appliance sessions. A 401 stops; renew externally
and restart. Token values never enter tool inputs/audit parameters.

Lists require a results array of identified objects. Missing results is a protocol
error; a genuine empty results array is an observation of this source page only.
Opaque cursor is preserved as next_cursor; total_count is source-reported, optional
and unverified, not an independently measured inventory size. Oversized source
pages fail rather than skipping omitted rows. Search requires entity_list_response;
aggregate/group-only results are explicitly unsupported, never read as zero.

Application flow-summary has no source cursor. Its groups are locally paged with
next_offset; every page re-fetches the summary and concurrent source changes can
alter rows. Source response is capped at 2 MiB. Group measurements retain source
field names and units (bytes); missing counts are unknown. Source strings are sanitized and may be truncated to 2000 characters. All investigations use
UTC epoch-second windows, max 31 days; default is the latest hour. Source window
is separate from fetched_at. Endpoint inclusivity and collection freshness need
appliance verification. Explicit time windows must be reused during pagination.

Detail IDs must be exact source identifiers. Names and vSphere UUIDs are not
interchangeable with Network Insight IDs. A reported problem, no observed flow or
a firewall_action field does not establish a root cause or prove reachability.
Path testing, application creation, microsegmentation recommendations, NSX writes,
SaaS and AI Hub adaptation are outside this release. HTTP success plus a known
schema still does not prove complete data collection on a real deployment.
