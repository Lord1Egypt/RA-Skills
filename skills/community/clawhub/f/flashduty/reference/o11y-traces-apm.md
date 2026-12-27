# flashduty o11y (traces & APM services) — command card

Prereq: `SKILL.md` and `reference/o11y.md` read. Covers distributed tracing (spans, traces, correlated trace logs, span aggregation, trace usage) and APM service catalog, service map, RED metrics, latency breakdown, and upstream/downstream dependencies.

## Quick hints

- **Keep outputs compact**: `service-list` includes sparkline `series` arrays by default (`--series=false` returns a compact table). `service-map` returns the whole global graph by default — pass `--service-name <svc> --hops 1` when triaging one service.
- **`service-namespace` flag**: `service-info` and `service-star` require `--service-namespace ""` for services with no namespace; `trace-service-*` commands accept `--service-namespace ""` or omit it to auto-resolve.
- **Span aggregation payload**: `trace-span-aggregate` takes `queries` with `aggregate: {"fn":"count"}` and `group_by: [{"field":"service"}]`:
  ```bash
  flashduty o11y trace-span-aggregate --since 1h \
    --data '{"queries":[{"name":"a","aggregate":{"fn":"count"}}],"group_by":[{"field":"service"}]}' \
    --output-format toon
  ```
- **Trace usage window**: `trace-usage-list` requires hour-aligned UTC boundaries (`--since YYYY-MM-DDTHH:00:00Z --until YYYY-MM-DDTHH:00:00Z`).

Read verbs are free. Mutating verbs (`service-star`) change state — confirm before running.

<!-- GENERATED:o11y[trace,service] START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### service-info
Get service overview
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--env` string — Environment filter; null or omit for all, empty string for unset.
- `--mode` string — Optional mode; omit or pass overview for the service overview page. · enum: overview
- `--service-name` string (required) — Service name (service.name).
- `--service-namespace` string — Service namespace (required when mode is overview; empty string for none).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: single object (`data` unwrapped to the top level) — fields: alerts (object); async_hints (object); downstream (object); end (string); env (string); health (object); operations (object); red (object); red_previous_day (object); service_name (string); service_namespace (string); start (string); timezone (string); top_errors (object); version (object); versions (object); warnings (array<object>)

### service-list
List services
- `--cursor` string — Pagination cursor (only supported when sort_by is name).
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--env` string — Environment filter; null or omit for all, empty string for unset.
- `--limit` int64 — Maximum rows to return (1–1000, default 100).
- `--search` string — Substring filter matched against service names.
- `--series` bool — Whether to include mini trend series (default true).
- `--service-namespace` string — Namespace filter; null or omit for all, empty string for unset.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--sort-by` string — Sort field: attention (default), name, request_rate, error_rate, or p95. · enum: attention | name | request_rate | error_rate | p95
- `--sort-order` string — Sort direction: asc or desc (not applicable to attention). · enum: asc | desc
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): services (array<object>)
- response: `{items: [...], end, environments, namespaces, next_cursor, sort_by, sort_order, start, timezone, total, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: alerts (object); environments (array<string>); health (object); last_seen_at (string); red (object); series (object); service_name (string); service_namespace (string); version (object); code (string); field (string); message (string)

### service-map
Get service map
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--env` string — Environment filter; null or omit for all, empty string for unset.
- `--external-http-top-n` int64 — Keep top N external HTTP peers per caller and roll up the rest (0 disables rollup).
- `--hops` int64 — Call hops around service_name: 1 (default) or 2.
- `--node-kinds` stringSlice — Optional node kinds filter; allowed values: service, database, queue, external, ip. · enum: service | database | queue | external | ip
- `--service-name` string — Optional center service name for focused map view.
- `--service-namespace` string — Namespace filter; null or omit for all, empty string for unset.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: single object (`data` unwrapped to the top level) — fields: count_basis (string); downstream_truncated (boolean); edges (array<object>); end (string); env (string); environments (array<string>); external_http_top_n (integer); filtered_edges (integer); filtered_nodes (integer); hops (integer); namespaces (array<string>); node_kinds (array<string>); nodes (array<object>); priority_truncated (boolean); scope (string); service_name (string); service_namespace (string); start (string); timezone (string); total_nodes (integer); truncated (boolean); upstream_truncated (boolean); warnings (array<object>); weighted_coverage (number)

### service-pod-list
List service pods
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--env` string — Environment filter; null or omit for all, empty string for unset.
- `--service-name` string (required) — Service name (service.name).
- `--service-namespace` string — Service namespace (service.namespace); empty string for none.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], complete, host_metrics, hosts, hosts_truncated, node_metrics, pod_metrics, pod_series, spans_without_host, spans_without_pod, truncated, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: golden (array<object>); host_id (string); host_name (string); object (object); spans (integer); cluster (string); containers (array<string>); golden (array<object>); namespace (string); node (string); node_golden (array<object>); node_host (object); object (object); other_services (array<object>); pod (string); spans (integer); complete (boolean); metrics (array<object>); pods (integer); step (integer); warnings (array<object>); code (string); field (string); message (string)

### service-star
Star or unstar a service
- `--service-name` string (required) — Service name to star or unstar.
- `--service-namespace` string (required) — Service namespace (empty string for none).
- `--starred` bool (required) — True to star the service, false to unstar it.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: service_name (string); service_namespace (string)

### service-star-list
List starred services
- response: same shape as `service-star` above

### trace-info <trace-id>
Get trace waterfall
- `--limit` int64 — Maximum spans to return (default 10000, max 50000).
- `<trace-id>` (positional, required) string — 32-character hexadecimal trace ID.
- response: single object (`data` unwrapped to the top level) — fields: complete (boolean); end (string); error_summary_truncated (boolean); has_missing_parents (boolean); spans (array<object>); start (string); total_spans (integer); trace_id (string); truncated (boolean); warnings (array<object>)

### trace-logs <trace-id>
Get trace logs
- `--cursor` string — Pagination cursor.
- `--expand` bool — Widen the lookup window from ±5 minutes to ±1 hour around the trace.
- `--limit` int64 — Maximum log rows per page.
- `--span-time` int64 — Fallback span start time (Unix timestamp in milliseconds or RFC3339) when trace cannot be located.
- `--timezone` string — IANA timezone for parsing span_time.
- `<trace-id>` (positional, required) string — 32-character hexadecimal trace ID.
- response: `{items: [...], complete, count_basis, covered_from, end, next_cursor, slow, span_set, start, timezone, warnings, weighted_coverage, window}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: attributes (object); body (string); id (string); resource (object); service (string); service_namespace (string); service_version (string); severity_number (integer); severity_text (string); span_id (string); status (string); timestamp (string); trace_id (string); code (string); field (string); message (string)

### trace-service-breakdown
Get service latency breakdown
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--env` string — Environment filter; null or omit for all, empty string for unset.
- `--operation` string — Optional operation span name filter.
- `--service-name` string (required) — Service name (service.name).
- `--service-namespace` string — Service namespace; null to auto-resolve, empty string for none.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], algorithm, avg_ms, capped, complete, count_basis, covered_from, end, operation, requests, sampled_from, sampled_to, service_name, service_namespace, slow, span_set, start, timezone, warnings, weighted_coverage}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: calls_per_request (number); ip (boolean); kind (string); ms_per_request (number); peer (string); peer_type (string); requests (integer); service (object); share (number); code (string); field (string); message (string)

### trace-service-change-list
List service deploy markers
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--env` string — Environment filter; null or omit for all, empty string for unset.
- `--service-name` string (required) — Service name (service.name).
- `--service-namespace` string — Service namespace; null to auto-resolve, empty string for none.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], complete, count_basis, covered_from, end, service_name, service_namespace, slow, span_set, start, timezone, truncated, warnings, weighted_coverage}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: deploy (object); env (string); timestamp (string); type (string); code (string); field (string); message (string)

### trace-service-compare
Compare service error or slow attributes
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--env` string — Environment filter; null or omit for all, empty string for unset.
- `--focus` string (required) — Comparison focus: errors or slow. · enum: errors | slow
- `--operation` string — Optional operation span name filter.
- `--percentile` int64 — Slow-request threshold percentile when focus is slow: 90, 95 (default), or 99.
- `--service-name` string (required) — Service name (service.name).
- `--service-namespace` string — Service namespace; null to auto-resolve, empty string for none.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--threshold-ms` float64 — Explicit slow-request threshold in milliseconds (overrides percentile when >0).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], capped, complete, count_basis, covered_from, end, focus, focus_requests, operation, percentile, requests, sampled_from, sampled_to, service_name, service_namespace, slow, span_set, start, threshold_ms, timezone, warnings, weighted_coverage}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: attribute (string); focus_count (number); focus_share (number); message (string); rest_count (number); rest_share (number); same (array<string>); scope (string); value (string); code (string); field (string); message (string)

### trace-service-downstream-list
List service downstream dependencies
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--env` string — Environment filter; null or omit for all, empty string for unset.
- `--service-name` string (required) — Service name (service.name).
- `--service-namespace` string — Service namespace; null to auto-resolve, empty string for none.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], complete, count_basis, covered_from, end, service_name, service_namespace, slow, span_set, start, timezone, truncated, warnings, weighted_coverage}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: avg_ms (number); calls (number); error_rate (number); errors (number); estimated (boolean); evidence (string); ip (boolean); p50_ms (number); p90_ms (number); p95_ms (number); p99_ms (number); peer (string); peer_type (string); rate (number); resolution (string); sampled_from (string); sampled_to (string); services (array<object>); code (string); field (string); message (string)

### trace-service-red
Get service RED metrics
- `--distribution` bool — Include latency distribution histogram bins (only without split_by).
- `--distribution-only` bool — Return only latency distribution bins without time-series points.
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--env` string — Environment filter; null or omit for all, empty string for unset.
- `--operation` string — Optional span operation name filter.
- `--operation-kind` string — Optional operation kind: server or consumer. · enum: server | consumer
- `--service-name` string (required) — Service name (service.name).
- `--service-namespace` string — Service namespace; null to auto-resolve, empty string for none.
- `--service-version` string — Version filter; null for all, empty string for unset.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--skip-points` bool — Omit per-version time-series points when split_by is service_version.
- `--split-by` string — Optional grouping dimension: name or service_version. · enum: name | service_version
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--step` int64 — Bucket step in whole-minute seconds (0 for automatic, max 86400).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: single object (`data` unwrapped to the top level) — fields: complete (boolean); count_basis (string); covered_from (string); distribution (array<object>); end (string); groups (array<object>); points (array<object>); service_name (string); service_namespace (string); slow (boolean); span_set (string); start (string); step (integer); timezone (string); truncated (boolean); warnings (array<object>); weighted_coverage (number)

### trace-service-upstream-list
List service upstream callers
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--env` string — Environment filter; null or omit for all, empty string for unset.
- `--service-name` string (required) — Service name (service.name).
- `--service-namespace` string — Service namespace; null to auto-resolve, empty string for none.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], aggregated, complete, count_basis, covered_from, end, sampled_from, sampled_to, samples, service_name, service_namespace, slow, span_set, start, timezone, truncated, warnings, weighted_coverage}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: env (string); samples (integer); service_name (string); service_namespace (string); share (number); topic (string); type (string); code (string); field (string); message (string)

### trace-span-aggregate
Aggregate spans
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--formula` string — Optional arithmetic formula combining named queries.
- `--limit` int64 — Maximum groups to return.
- `--points-only` bool — Return only time-series points when step is set and group_by is empty.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--sort-order` string — Sort direction: desc (default) or asc. · enum: desc | asc
- `--span-set` string — Span set filter: entry (default), root, or all. · enum: entry | root | all
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--step` int64 — Step in seconds (omit/null for summary only, 0 for automatic).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>); group_by (array<object>); queries (array<object>) (required)
- response: single object (`data` unwrapped to the top level) — fields: complete (boolean); count_basis (string); covered_from (string); end (string); group_count (integer); groups (array<object>); other (object); slow (boolean); span_set (string); start (string); step (integer); timezone (string); total (object); unit (string); warnings (array<object>); weighted_coverage (number)

### trace-span-facet-key-list
List span facet keys
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--limit` int64 — Maximum keys to return (default 100).
- `--query` string — Optional span search query string.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--span-set` string — Span set filter: entry (default), root, or all. · enum: entry | root | all
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], approximate, complete, count_basis, covered_from, end, sample_rows, sampled, slow, span_set, start, timezone, warnings, weighted_coverage}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: count (integer); field (string); key (string); kind (string); type (string); code (string); field (string); message (string)

### trace-span-facet-range
Get numeric span facet range
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--field` string (required) — Numeric field name (e.g. duration or @http.response.status_code).
- `--query` string — Optional span search query string.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--span-set` string — Span set filter: entry (default), root, or all. · enum: entry | root | all
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: single object (`data` unwrapped to the top level) — fields: buckets (array<object>); complete (boolean); count_basis (string); covered_from (string); end (string); field (string); max (number); min (number); quantiles (object); sample_rows (integer); sampled (boolean); scale (string); slow (boolean); span_set (string); start (string); timezone (string); unit (string); warnings (array<object>); weighted_coverage (number)

### trace-span-facet-value-list
List span facet values
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--field` string (required) — Field name whose values to count.
- `--limit` int64 — Maximum values to return (default 10).
- `--query` string — Optional span search query string.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--span-set` string — Span set filter: entry (default), root, or all. · enum: entry | root | all
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], approximate, complete, count_basis, covered_from, end, sample_rows, sampled, slow, span_set, start, timezone, warnings, weighted_coverage}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: count (integer); value (string); code (string); field (string); message (string)

### trace-span-histogram
Get span count histogram
- `--breakdown` string — Optional breakdown dimension (e.g. status).
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--query` string — Optional span search query string.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--span-set` string — Span set filter: entry (default), root, or all. · enum: entry | root | all
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--step` int64 — Bucket step in seconds (0 for automatic).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: buckets (array<object>); complete (boolean); count_basis (string); covered_from (string); end (string); slow (boolean); span_set (string); start (string); statuses (array<string>); step (integer); timezone (string); total (integer); warnings (array<object>); weighted_coverage (number)

### trace-span-info
Get span details
- `--span-id` string (required) — 16-character hexadecimal span ID.
- `--trace-id` string (required) — 32-character hexadecimal trace ID.
- response: single object (`data` unwrapped to the top level) — fields: attributes (object); complete (boolean); duration_ns (integer); events (array<object>); kind (string); links (array<object>); name (string); parent_span_id (string); resource (object); scope_name (string); scope_version (string); service (string); service_namespace (string); service_version (string); span_id (string); status (string); status_message (string); timestamp (string); trace_id (string); trace_state (string); warnings (array<object>)

### trace-span-list
List spans
- `--cursor` string — Pagination cursor from previous response.
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--limit` int64 — Maximum spans per page.
- `--query` string — Optional span search query string.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--sort-by` string — Sort field: time (default) or duration. · enum: time | duration
- `--sort-order` string — Sort direction: desc (default) or asc. · enum: desc | asc
- `--span-set` string — Span set filter: entry (default), root, or all. · enum: entry | root | all
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>)
- response: `{items: [...], complete, count_basis, covered_from, end, next_cursor, slow, span_set, start, timezone, warnings, weighted_coverage}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: attributes (object); calculated (object); duration_ns (integer); kind (string); name (string); parent_span_id (string); resource (object); service (string); service_namespace (string); service_version (string); span_id (string); status (string); timestamp (string); trace_id (string); code (string); field (string); message (string)

### trace-usage-list
List trace ingestion usage
- `--end` int64 — Range end (Unix timestamp in milliseconds or relative expression such as now).
- `--group-by` string — Optional grouping dimension: credential, protocol, or service. · enum: credential | protocol | service
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Range start (Unix timestamp in milliseconds or relative expression such as -1h).
- `--timezone` string — IANA timezone name used for calendar alignment (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], end, service_limit, start, summary, timezone}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: credential_id (string); credential_prefix (string); dropped (object); hour (string); protocol (string); received (object); rejected (object); rejected_total (object); retained (object); retained_total (object); rewrite_removed_bytes (integer); sampled (object); service_name (string); service_namespace (string); service_other (boolean); credential_id (string); credential_prefix (string); dropped (object); hour (string); protocol (string); received (object); rejected (object); rejected_total (object); retained (object); retained_total (object); rewrite_removed_bytes (integer); sampled (object); service_name (string); service_namespace (string); service_other (boolean)

<!-- GENERATED:o11y[trace,service] END -->
