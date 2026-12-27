# flashduty o11y (metrics, logs, SQL & events) — command card

Prereq: `SKILL.md` and `reference/o11y.md` read. Covers native Prometheus HTTP API (`api-v1-*`), metric explorer/metadata/retention, log search/aggregation/export/restricted datasets, ClickHouse SQL analysis/query library, and o11y events.

Read verbs are free. Mutating verbs (`log-restricted-dataset-*`, `log-saved-view-*`, `metric-retention-update`, `sql-library-*`) change state — confirm before running.

## Quick hints

- **PromQL queries**: use `api-v1-query` (instant), `api-v1-query_range --query "<expr>" --since 15m --step 60s` (range; accepts `--since`/`--until` or `--start`/`--end`), `api-v1-series`, `api-v1-labels`, `api-v1-label-{name}-values <label-name>` (alias `api-v1-label-values`), `api-v1-metadata`, `api-v1-query_exemplars`, `api-v1-status-buildinfo`.
- **Metric cardinality vs catalog**: `metric-catalog-list` returns alphabetical metric names (many may have 0 active series); use `metric-series-usage` to see top active series by cardinality and `metric-series-breakdown --metric <name>` for per-label breakdown.
- **Log search & aggregation**: use `log-list --since 1h` for raw log entries, `log-histogram --since 1h` for bucketed counts, `log-aggregate --since 1h --data '{"queries":[{"name":"a","aggregate":{"fn":"count"}}],"group_by":[{"field":"service"}]}'` for grouped metrics, `log-facet-key-list` / `log-facet-value-list` for fields and top values, and `log-pattern-list` for log clustering.
- **SQL analysis**: use `event-sql-schema` to inspect available tables/columns/functions, `event-sql-query --sql "..." --since 1h` to run a read-only SQL query, and `sql-library-*` to manage saved SQL queries (`--scope` is `private`, `team`, or `account`; `sql-library-info`/`star`/`delete` take `--id <uuid>`).
- **Usage windows**: `log-usage-list`, `trace-usage-list`, `process-usage-list`, and `usage-list` require hour-aligned UTC boundaries (`--since YYYY-MM-DDTHH:00:00Z --until YYYY-MM-DDTHH:00:00Z`).

<!-- GENERATED:o11y[api,metric,log,sql,event] START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### api-v1-label-{name}-values <name>
List PromQL label values
- `--end` string
- `--limit` string
- `--match` stringArray
- `--start` string

### api-v1-labels
List PromQL label names
- `--end` string
- `--limit` string
- `--match` stringArray
- `--start` string

### api-v1-metadata
Get PromQL metric metadata
- `--limit` string
- `--metric` string

### api-v1-query
Execute instant PromQL query
- `--query` string
- `--time` string
- `--timeout` string

### api-v1-query_exemplars
Query PromQL exemplars
- `--end` string
- `--query` string
- `--start` string

### api-v1-query_range
Execute range PromQL query
- `--end` string
- `--query` string
- `--since` string
- `--start` string
- `--step` string
- `--timeout` string
- `--until` string

### api-v1-series
List matching PromQL time series
- `--end` string
- `--limit` string
- `--match` stringArray
- `--start` string

### api-v1-status-buildinfo
Get PromQL API build info

### event-calculated-to-sql-alert
Convert query to SQL alert draft
- `--formula` string — Optional arithmetic formula combining named queries.
- `--group-by` stringSlice — Optional grouping fields.
- `--name` string — Optional draft alert rule name.
- `--signal` string — Event signal to target: logs (default) or spans. · enum: logs | spans
- `--window` int64 — Evaluation window in seconds (60-14400, default 300). (60-14400)
- body-only (`--data`): calculated (array<object>) (required); queries (array<object>) (required)
- response: single object (`data` unwrapped to the top level) — fields: notes (array<string>); query_language (string); rule (object); sql (string); value_column (string); warnings (array<object>); window (integer)

### event-sql-query
Run event SQL query
- `--as-member-id` int64 — Optional member ID for admin/account-principal access preview.
- `--end` int64 — Range end (Unix timestamp in milliseconds or RFC 3339; defaults to now).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--sql` string (required) — Read-only SQL SELECT statement.
- `--start` int64 — Range start (Unix timestamp in milliseconds or RFC 3339; defaults to 15 minutes before end).
- `--step` int64 — Optional interval in seconds exposed as $__interval_s (0 means unset).
- `--timezone` string — IANA timezone used for calendar functions without an explicit timezone (default UTC).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): variables (object)
- response: single object (`data` unwrapped to the top level) — fields: columns (array<object>); count_basis (string); end (string); partial (boolean); rows (array<array<any>>); start (string); timezone (string); truncated (boolean); warnings (array<object>)

### event-sql-schema
Get event SQL schema
- response: single object (`data` unwrapped to the top level) — fields: functions (array<object>); limits (object); query_language (string); tables (array<object>)

### log-aggregate
Aggregate logs
- `--as-member-id` int64 — Optional member ID to preview under that member's access scope (Admin only).
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--formula` string — Optional arithmetic formula combining named queries (e.g. a / b * 100).
- `--limit` int64 — Maximum number of top groups to return (default 10).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--sort-order` string — Group ranking direction: desc (default) or asc. · enum: desc | asc
- `--span-set` string — Span selection mode (spans only; rejected on logs).
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--step` int64 — Bucket step in seconds. Omit or null for summary only; 0 for automatic step; positive integer seconds for fixed buckets.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>); group_by (array<object>); queries (array<object>) (required); variables (object)
- response: single object (`data` unwrapped to the top level) — fields: complete (boolean); covered_from (string); end (string); group_count (integer); groups (array<object>); other (object); slow (boolean); start (string); step (integer); timezone (string); total (object); unit (string); warnings (array<object>)

### log-calculated-to-parse-rule
Convert calculated field to parse rule
- `--expr` string (required) — Extraction expression using extract or regexpExtract.
- `--name` string (required) — Calculated field name.
- `--rule-id` string — Optional rule ID for the generated draft.
- `--service` string — Optional service scope hint for the draft.
- `--target-key` string — Optional target attribute key in the generated rule.
- `--target-prefix` string — Optional prefix for extracted attribute keys.
- body-only (`--data`): calculated (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: convertible (boolean); message (string); notes (array<string>); reason (string); rule (object); target_attribute (string)

### log-context
Get log context
- `--after` int64 — Number of log lines to fetch after the anchor (0..max; null uses default).
- `--as-member-id` int64 — Optional member ID to preview under that member's access scope (Admin only).
- `--before` int64 — Number of log lines to fetch before the anchor (0..max; null uses default).
- `--id` string (required) — Anchor log record ID from /o11y/log/list.
- `--scope` string — Context grouping scope: source (default), service, or trace. · enum: source | service | trace
- body-only (`--data`): calculated (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: after (array<object>); anchor (object); before (array<object>); complete (boolean); covered_from (string); end (string); scope (string); slow (boolean); start (string); timezone (string); warnings (array<object>)

### log-export-csv
Export logs as CSV
- `--as-member-id` int64 — Optional member ID to preview results under that member's restricted-dataset access scope (Admin only).
- `--columns` stringSlice — Optional ordered list of columns to include in the CSV.
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--limit` int64 — Maximum number of rows to export.
- `--query` string — Log search query expression.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>)

### log-export-task-cancel
Cancel log export task
- `--id` string (required) — Export task ID.
- response: single object (`data` unwrapped to the top level) — fields: attempts (integer); bytes (integer); calculated (array<object>); columns (array<string>); complete (boolean); created_at (string); end (string); error (object); expires_at (string); finished_at (string); format (string); id (string); member_id (integer); query (string); rows (integer); scan_bytes (integer); start (string); started_at (string); status (string); timezone (string); warnings (array<object>)

### log-export-task-create
Create log export task
- `--as-member-id` int64 — Not supported for export tasks (non-zero is rejected).
- `--columns` stringSlice — Optional ordered list of columns to export.
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--format` string — Output file format: csv (default) or jsonl. · enum: csv | jsonl
- `--query` string — Log search query expression.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- body-only (`--data`): calculated (array<object>)
- response: same shape as `log-export-task-cancel` above

### log-export-task-download
Download log export task result
- `--id` string (required) — Export task ID.

### log-export-task-info
Get log export task
- `--id` string (required) — Export task ID.
- response: same shape as `log-export-task-cancel` above

### log-export-task-list
List log export tasks
- `--cursor` string — Opaque pagination cursor from previous next_cursor.
- `--limit` int64 — Page size (1..100, default 20).
- response: `{items: [...], complete, next_cursor, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: attempts (integer); bytes (integer); calculated (array<object>); columns (array<string>); complete (boolean); created_at (string); end (string); error (object); expires_at (string); finished_at (string); format (string); id (string); member_id (integer); query (string); rows (integer); scan_bytes (integer); start (string); started_at (string); status (string); timezone (string); warnings (array<object>); code (string); field (string); message (string)

### log-facet-key-list
List log facet keys
- `--as-member-id` int64 — Optional member ID to preview results under that member's restricted-dataset access scope (Admin only).
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--limit` int64 — Maximum number of facet keys to return (default 100).
- `--matched` bool — When true, discover attribute keys only from rows matching the current non-empty query.
- `--query` string — Log search query expression.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>)
- response: `{items: [...], approximate, complete, covered_from, end, matched, sample_rows, sampled, slow, start, timezone, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: count (integer); field (string); key (string); kind (string); type (string); code (string); field (string); message (string)

### log-facet-range
Get numeric log facet range
- `--as-member-id` int64 — Optional member ID to preview results under that member's restricted-dataset access scope (Admin only).
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--field` string (required) — Numeric attribute field name (e.g. @latency_ms, severity_number).
- `--query` string — Log search query expression.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: buckets (array<object>); complete (boolean); covered_from (string); end (string); field (string); max (number); min (number); quantiles (object); sample_rows (integer); sampled (boolean); scale (string); slow (boolean); start (string); timezone (string); unit (string); warnings (array<object>)

### log-facet-value-list
List log facet values
- `--as-member-id` int64 — Optional member ID to preview results under that member's restricted-dataset access scope (Admin only).
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--field` string (required) — Field name to summarize values for.
- `--limit` int64 — Maximum number of values to return (default 10).
- `--query` string — Log search query expression.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>)
- response: `{items: [...], approximate, complete, covered_from, end, sample_rows, sampled, slow, start, timezone, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: count (integer); value (string); code (string); field (string); message (string)

### log-histogram
Get log histogram
- `--as-member-id` int64 — Optional member ID to preview results under that member's restricted-dataset access scope (Admin only).
- `--breakdown` string — Optional breakdown dimension: empty (single count) or status. · enum: status
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--query` string — Log search query expression.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--step` int64 — Bucket step in seconds (0 chooses an automatic step).
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: buckets (array<object>); complete (boolean); covered_from (string); end (string); slow (boolean); start (string); statuses (array<string>); step (integer); timezone (string); total (integer); warnings (array<object>)

### log-list
List logs
- `--as-member-id` int64 — Optional member ID to preview results under that member's restricted-dataset access scope (Admin only).
- `--columns` stringSlice — Optional column projection list (id and timestamp are always returned).
- `--cursor` string — Pagination cursor from previous next_cursor.
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--limit` int64 — Maximum number of log rows to return (1..1000, default 100).
- `--query` string — Log search query expression.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>)
- response: `{items: [...], complete, covered_from, end, next_cursor, slow, start, timezone, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: attributes (object); body (string); calculated (object); id (string); resource (object); service (string); service_namespace (string); service_version (string); severity_number (integer); severity_text (string); span_id (string); status (string); timestamp (string); trace_id (string); code (string); field (string); message (string)

### log-pattern-info
Inspect log pattern
- `--as-member-id` int64 — Optional member ID to preview results under that member's restricted-dataset access scope (Admin only).
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--field` string — Actual clustered field from the pattern list item.
- `--group-by` stringSlice — Grouping dimensions (null defaults to [service, status]; [] disables grouping).
- `--json-body` bool — Whether the pattern was clustered from raw JSON body.
- `--pattern` string — Pattern template from /o11y/log/pattern/list (null returns field candidates only).
- `--query` string — Log search query expression.
- `--requested-field` string — Original requested field passed to pattern list.
- `--siblings-incomplete` bool — Whether siblings was truncated by the list limit.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- `--values` stringSlice — Group dimension values from the pattern list item.
- body-only (`--data`): calculated (array<object>); siblings (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: attributes (array<object>); complete (boolean); count (integer); covered_from (string); covered_total_rows (integer); end (string); field (string); field_candidates (array<object>); group_by (array<string>); inspected_rows (integer); json_body (boolean); matched_rows (integer); pattern (string); query (string); query_reduced (boolean); requested_field (string); rule_match (array<object>); sample_rows (integer); samples (array<object>); slow (boolean); start (string); timezone (string); total_rows (integer); values (array<string>); variables (array<object>); warnings (array<object>)

### log-pattern-list
List log patterns
- `--as-member-id` int64 — Optional member ID to preview results under that member's restricted-dataset access scope (Admin only).
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--field` string — Field to cluster (empty defaults to body).
- `--group-by` stringSlice — Grouping dimensions (null defaults to [service, status]; [] disables grouping).
- `--limit` int64 — Maximum number of patterns to return (1..1000, default 100).
- `--query` string — Log search query expression.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): calculated (array<object>)
- response: `{items: [...], complete, covered_from, covered_total_rows, end, field, field_missing_rows, group_by, pattern_count, sample_rows, slow, start, timezone, total_rows, trend_points, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: count (integer); field (string); json_body (boolean); pattern (string); query (string); query_reduced (boolean); ratio (number); sample (string); sample_count (integer); sample_ids (array<string>); siblings (array<integer>); siblings_complete (boolean); trend (array<integer>); values (array<string>); covered (boolean); end_at (string); start_at (string); code (string); field (string); message (string)

### log-pattern-simulate
Simulate exclusion rule on patterns
- `--as-member-id` int64 — Optional member ID to preview under that member's access scope (Admin only).
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--field` string — Actual clustered field of the target pattern.
- `--group-by` stringSlice — Grouping dimensions (null defaults to [service, status]; [] disables grouping).
- `--json-body` bool — Whether clustered from raw JSON body.
- `--pattern` string — Target pattern template.
- `--query` string — Current viewer search query used only to split in-search vs beyond-search hits.
- `--requested-field` string — Original requested clustering field.
- `--siblings-incomplete` bool — Whether siblings was truncated by the list limit.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--top` int64 — Maximum number of misfire pattern classes to return (default 5, max 20).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- `--values` stringSlice — Group dimension values of the target pattern.
- body-only (`--data`): match (array<object>) (required); siblings (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: beyond_search_count (integer); beyond_search_ratio (number); complete (boolean); covered_from (string); end (string); field (string); group_by (array<string>); in_pattern_count (integer); in_pattern_ratio (number); in_search_count (integer); in_search_ratio (number); json_body (boolean); match (array<object>); misfire_count (integer); misfire_ratio (number); pattern (string); query (string); sample_rows (integer); slow (boolean); start (string); timezone (string); top (array<object>); total_rows (integer); values (array<string>); warnings (array<object>)

### log-restricted-dataset-info
Get restricted datasets
- response: single object (`data` unwrapped to the top level) — fields: changed (boolean); datasets (array<object>); keys (array<string>); max_datasets (integer); max_teams (integer); max_values (integer); updated_at (string); updated_by (integer); version (integer); warnings (array<object>)

### log-restricted-dataset-member <member-id>
Check member restricted-dataset access
- `<member-id>` (positional, required) int64 — Member ID in the current account to inspect.
- response: single object (`data` unwrapped to the top level) — fields: granted (array<object>); hidden (array<object>); member_id (integer); team_ids (array<integer>)

### log-restricted-dataset-update
Update restricted datasets
- `--version` int64 (required) — Base version for optimistic concurrency control (0 if never saved).
- body-only (`--data`): datasets (array<object>) (required)
- response: same shape as `log-restricted-dataset-info` above

### log-usage-list
List log usage
- `--end` int64 — End of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like now). Defaults to now.
- `--group-by` string — Optional grouping dimension: empty, credential, protocol, or service. · enum: credential | protocol | service
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start of the time range (Unix timestamp in milliseconds, RFC 3339, or relative expression like -15m). Defaults to 15 minutes before end.
- `--timezone` string — IANA timezone name used for relative times and calendar buckets (e.g. Asia/Shanghai). Defaults to UTC.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], end, service_limit, start, summary, timezone}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: credential_id (string); credential_prefix (string); dropped (object); hour (string); protocol (string); received (object); rejected (object); rejected_total (object); retained (object); retained_total (object); rewrite_removed_bytes (integer); sampled (object); service_name (string); service_namespace (string); service_other (boolean); unparsed_records (integer); credential_id (string); credential_prefix (string); dropped (object); hour (string); protocol (string); received (object); rejected (object); rejected_total (object); retained (object); retained_total (object); rewrite_removed_bytes (integer); sampled (object); service_name (string); service_namespace (string); service_other (boolean); unparsed_records (integer)

### metric-catalog-list
List metric catalog
- `--cursor` string — Pagination cursor from the previous page's next_cursor.
- `--limit` int64 — Maximum number of metrics to return per page (1-10000, default 1000). (1-10000)
- `--search` string — Case-insensitive substring filter on metric name (up to 1024 bytes). (≤1024 chars)
- `--source` string — Filter by metric source: empty string (all), otel, prometheus, derived, or recording_rule. · enum: otel | prometheus | derived | recording_rule
- response: `{items: [...], dropped, next_cursor, series_known_from, series_updated_at}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: name_observations (integer); variant_observations (integer); active_series (integer); derive_id (string); first_seen_at (string); last_seen_at (string); name (string); protocols (array<string>); record_rule_id (string); series_limit (integer); source (string); variants (array<object>)

### metric-pipeline-info
Get metric pipeline
- response: single object (`data` unwrapped to the top level) — fields: access (object); changed (boolean); gateways (object); max_conditions (integer); max_depth (integer); max_glob_conditions (integer); max_glob_stars (integer); max_metric_conditions (integer); max_resource_attribute_exclusions (integer); max_rules (integer); platform_denied_resource_attributes (array<string>); protected_resource_attribute_prefix (string); protected_resource_attributes (array<string>); resource_attribute_exclusion_problems (array<object>); resource_attribute_exclusions (array<string>); rules (array<object>); updated_at (string); updated_by (integer); version (integer)

### metric-pipeline-match
Test metric pipeline match
- `--metric` string (required) — Metric name to test (1-1024 UTF-8 bytes). (1-1024 chars)
- body-only (`--data`): labels (object); rules (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: otlp (object); remote_write (object); version (integer)

### metric-pipeline-update
Update metric pipeline
- `--resource-attribute-exclusions` stringSlice — Replacement resource attribute exclusions (trailing * for prefix); omit or pass null to leave unchanged, or pass [] to clear.
- `--version` int64 (required) — Current pipeline version for optimistic concurrency control.
- body-only (`--data`): rules (array<object>)
- response: same shape as `metric-pipeline-info` above

### metric-retention-info
Get metric retention
- response: single object (`data` unwrapped to the top level) — fields: access (object); changed (boolean); default_retention_days (integer); editable (boolean); retention_days (integer); shortened_at (string); tiers (array<integer>); updated_at (string); updated_by (integer); version (integer)

### metric-retention-update
Update metric retention
- `--confirmed` bool — Must be true when shortening retention; otherwise the request returns 409 confirmation_required.
- `--retention-days` int64 (required) — Target retention period in days; must be one of the values listed in tiers from retention info.
- `--version` int64 (required) — Current retention configuration version for optimistic concurrency.
- response: same shape as `metric-retention-info` above

### metric-series-breakdown
Break down metric series
- `--label` string — Optional label name to list its top values by series count (cannot be __name__ or contain '=').
- `--metric` string (required) — Metric family name to analyze.
- response: single object (`data` unwrapped to the top level) — fields: cached_at (string); date (string); label (string); label_values (integer); labels (array<object>); metric (string); partial (boolean); total_series (integer); values (array<object>); warnings (array<object>)

### metric-series-usage
Get active series usage
- response: single object (`data` unwrapped to the top level) — fields: active_series (integer); metrics (array<object>); series_over_limit (boolean); series_per_account (integer); series_per_metric (integer); updated_at (string); utilization (number)

### sql-library-delete
Delete saved SQL query
- `--id` string (required) — Saved query ID. (≤36 chars)
- `--version` int64 (required) — Current version for optimistic concurrency.

### sql-library-info
Get saved SQL query
- `--id` string (required) — Saved query ID. (≤36 chars)
- response: single object (`data` unwrapped to the top level) — fields: can_delete (boolean); can_edit (boolean); can_transfer (boolean); chart (object); description (string); id (string); name (string); owner_id (integer); scope (string); sql (string); sql_match (boolean); starred (boolean); team_ids (array<integer>); updated_at (string); version (integer)

### sql-library-list
List saved SQL queries
- `--search` string — Optional search keyword matching name, description, or SQL text (up to 2048 bytes). (≤2048 chars)
- response: `{items: [...], can_publish_account, managed}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: can_delete (boolean); can_edit (boolean); can_transfer (boolean); chart (object); description (string); id (string); name (string); owner_id (integer); scope (string); sql (string); sql_match (boolean); starred (boolean); team_ids (array<integer>); updated_at (string); version (integer); id (string); name (string); owner_id (integer); scope (string); version (integer)

### sql-library-save
Save SQL query
- `--description` string — Optional description (up to 1000 characters). (≤1000 chars)
- `--id` string — Existing query ID when updating; omit when creating. (≤36 chars)
- `--name` string (required) — Query name (1-128 characters). (1-128 chars)
- `--scope` string (required) — Visibility scope: private, team, or account. · enum: private | team | account
- `--sql` string (required) — SQL query text (up to 64 KiB). (1-65536 chars)
- `--team-ids` intSlice — Target team IDs (1-50 unique positive integers when scope is team; must be empty otherwise).
- `--version` int64 — Current version required when updating; must be omitted when creating.
- body-only (`--data`): chart (object)
- response: same shape as `sql-library-info` above

### sql-library-star
Star or unstar SQL query
- `--id` string (required) — Saved query ID. (≤36 chars)
- `--starred` bool (required) — True to star, false to unstar.

### sql-library-transfer <owner-id>
Transfer saved SQL query
- `--id` string (required) — Shared query ID. (≤36 chars)
- `<owner-id>` (positional, required) int64 — Target active member ID in this account.
- `--version` int64 (required) — Current version for optimistic concurrency.

<!-- GENERATED:o11y[api,metric,log,sql,event] END -->
