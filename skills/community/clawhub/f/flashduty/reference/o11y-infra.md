# flashduty o11y (infrastructure & objects) — command card

Prereq: `SKILL.md` and `reference/o11y.md` read. Covers infrastructure object discovery (hosts, containers, K8s clusters/nodes/workloads/pods, databases, queues), host golden metrics, processes, hosted services, and metric semantics packs.

## Quick hints

- **Discover objects first**: run `object-list --object-type host --since 1h --output-format toon` to get each object's `data_source` (e.g. `o11y_collector`) and `identity` map (e.g. `{"host.id":"i-..."}`).
- **Pass `identity` via `--data`**: `object-overview`, `object-info`, `object-concept-query`, `object-metrics`, `object-process-list`, and `object-service-list` all take `--object-type <type> --data-source <ds> --data '{"identity":{"host.id":"..."}}'`.
- **Avoid multi-MB dumps on `object-metrics`**: default `--mode stats` returns label cardinality for every metric on the host (can exceed 2 MB). Use `--mode names` first, or filter with `--metric <name>`.

Read verbs are free.

<!-- GENERATED:o11y[object,infra,semantics] START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### infra-type-list
List infrastructure object types
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--include-summary` bool — When true, include account-wide abnormal summary per object type.
- `--object-types` stringSlice — Optional subset of object types to summarize (up to 32).
- `--sample-limit` int64 — Maximum abnormal samples per type (1 to 20, default 5).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name (e.g. Asia/Shanghai).
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], complete, end, start, summary, timezone, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: id (string); integrations (array<object>); name (object); complete (boolean); items (array<object>); truncated (boolean); warnings (array<object>); code (string); field (string); message (string)

### object-concept-query
Query object golden concept
- `--concept` string (required) — Golden metric concept name to render and evaluate.
- `--data-source` string — Data source name (required for non-service objects).
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--object-type` string (required) — Object type identifier (e.g. host, k8s_pod, service).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): identity (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: complete (boolean); concept (string); display_name (object); end (string); format (string); metric (string); query (string); start (string); timezone (string); unit (string); value (number); warnings (array<object>)

### object-filter-value-list
List object filter candidate values
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--field` string (required) — Filter field to enumerate: cluster, namespace, node, kind, or workload. · enum: cluster | namespace | node | kind | workload
- `--limit` int64 — Maximum candidate values (1 to 1000, default 100).
- `--object-type` string (required) — K8s object type: k8s_cluster, k8s_node, k8s_workload, or k8s_pod. · enum: k8s_cluster | k8s_node | k8s_workload | k8s_pod
- `--search` string — Optional case-insensitive substring filter.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): filter (object)
- response: `{items: [...], complete, end, start, timezone, truncated, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: count (integer); kind (string); namespace (string); value (string); code (string); field (string); message (string)

### object-info
Get object details
- `--data-source` string — Data source name (required for non-service objects).
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--object-type` string (required) — Object type identifier.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--skip-golden` bool — When true for service objects, skip RED golden queries.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): identity (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: attribute_defs (array<object>); callers_db_system (string); clusters (array<object>); complete (boolean); dashboard (object); end (string); golden (array<object>); has_members (boolean); metric_sources (array<object>); metrics (array<string>); no_dashboard_reason (string); object (object); object_type_name (object); overview_charts (array<object>); replication (array<object>); selector (string); signals (array<string>); start (string); timezone (string); warnings (array<object>)

### object-k8s-container-list
List Kubernetes containers
- `--data-source` string (required) — Data source name.
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--object-type` string (required) — Kubernetes object type (e.g. k8s_pod, k8s_workload).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): identity (object) (required)
- response: `{items: [...], complete, end, start, timezone, truncated, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: container (string); image (string); last_exit_code (integer); last_seen_at (string); last_terminated_reason (string); node (string); pod (string); ready (boolean); restarts (integer); state_reason (string); code (string); field (string); message (string)

### object-k8s-event-list
List Kubernetes events
- `--data-source` string (required) — Data source name.
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--limit` int64 — Maximum events to return (1 to 500, default 100).
- `--object-type` string (required) — Kubernetes object type (k8s_cluster, k8s_node, k8s_workload, k8s_pod).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- `--warning-only` bool — When true, return only Warning events.
- body-only (`--data`): identity (object) (required)
- response: `{items: [...], complete, end, start, timezone, truncated, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: count (integer); first_seen_at (string); message (string); object_kind (string); object_name (string); reason (string); source (string); timestamp (string); type (string); code (string); field (string); message (string)

### object-k8s-rollout-list
List Kubernetes rollouts
- `--data-source` string (required) — Data source name.
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--object-type` string (required) — Kubernetes object type (e.g. k8s_pod, k8s_workload).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): identity (object) (required)
- response: `{items: [...], complete, end, start, timezone, truncated, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: rollout (object); timestamp (string); type (string); code (string); field (string); message (string)

### object-list
List objects
- `--attention` bool — When true on the first page, compute attention summary.
- `--cursor` string — Pagination cursor from previous response (name sort only).
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--limit` int64 — Page size (1 to 1000, default 100).
- `--object-type` string (required) — Object type identifier (e.g. host, k8s_pod, service).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--sort-by` string — Sort key (name, or a sortable golden metric / RED metric name).
- `--sort-order` string — Sort direction: asc or desc. · enum: asc | desc
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): filter (object)
- response: `{items: [...], attention, attribute_columns, complete, end, environments, golden_columns, namespaces, next_cursor, sort_excluded, sort_fields, start, supports_host, supports_online_status, timezone, total, truncated, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: errors (array<object>); items (array<object>); all (boolean); display_name (object); format (string); name (string); summary (boolean); value_labels (object); display_name (object); format (string); name (string); unit (string); attributes (object); console_path (string); data_source (string); environments (array<string>); golden (array<object>); health (object); host (object); identity (object); identity_kind (string); kind (string); last_seen_at (string); last_seen_precision (string); name (string); object_type (string); red (object); status (string); version (object); code (string); field (string); message (string)

### object-member-list
List cluster members
- `--data-source` string (required) — Data source name.
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--object-type` string (required) — Kubernetes object type (e.g. k8s_pod, k8s_workload).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): identity (object) (required)
- response: `{items: [...], collected, complete, end, listed, start, timezone, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: collected (boolean); id (string); labels (object); object (object); code (string); field (string); message (string)

### object-metrics
Inspect object metric series stats
- `--data-source` string — Data source name (for non-service objects).
- `--env` string — Environment filter (supported for service objects only).
- `--metric` string — Optional single metric name to inspect in detail.
- `--mode` string — Inspection mode: stats (default) or names. · enum: stats | names
- `--object-type` string (required) — Object type identifier.
- body-only (`--data`): identity (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: complete (boolean); date (string); metric_sources (array<object>); metrics (array<object>); too_many (boolean); total_series (integer); truncated (boolean); warnings (array<object>)

### object-overview
Get object troubleshooting overview
- `--data-source` string (required) — Data source name.
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--object-type` string (required) — Non-service object type (e.g. host, k8s_workload, mysql_instance).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): identity (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: alerts (object); callers (object); data_source (string); end (string); events (object); identity (object); object (object); object_type (string); rollouts (object); services (object); start (string); timezone (string); warnings (array<object>)

### object-process-list
List host processes
- `--data-source` string (required) — Data source name.
- `--direction` string — Snapshot paging direction relative to time: prev or next. · enum: prev | next
- `--limit` int64 — Maximum processes returned.
- `--object-type` string (required) — Object type (must be host).
- `--search` string — Case-insensitive substring match on process name or command line.
- `--sort-by` string — Sort column: cpu (default) or memory. · enum: cpu | memory
- `--timezone` string — IANA timezone name for parsing time.
- body-only (`--data`): identity (object) (required); time (any)
- response: `{items: [...], complete, exited, matchable, retention_hours, snapshot_at, top_n, total, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: cmdline (string); cpu (number); exited_at (string); name (string); pid (integer); ppid (integer); rss (integer); service (object); started_at (string); user (string); cmdline (string); cpu (number); exited_at (string); name (string); pid (integer); ppid (integer); rss (integer); service (object); started_at (string); user (string); code (string); field (string); message (string)

### object-process-series
Get process CPU and memory series
- `--data-source` string (required) — Data source name.
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--object-type` string (required) — Object type (must be host).
- `--pid` int64 (required) — Process ID from /o11y/object/process/list.
- `--process-started-at` int64 (required) — Process start Unix timestamp in milliseconds from started_at in /o11y/object/process/list.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): identity (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: complete (boolean); end (string); points (array<object>); start (string); timezone (string); warnings (array<object>)

### object-service-list
List services on an object
- `--data-source` string (required) — Data source name.
- `--end` int64 — End time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--env` string — Optional environment filter (empty string matches unset).
- `--object-type` string (required) — Object type: host or k8s_workload. · enum: host | k8s_workload
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Start time: Unix timestamp in milliseconds, RFC 3339 string, or relative duration (e.g. "1h", "now").
- `--timezone` string — IANA timezone name.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): identity (object) (required)
- response: `{items: [...], complete, end, matchable, start, timezone, total, truncated, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: environments (array<string>); identity_kind (string); red (object); service_name (string); service_namespace (string); spans (integer); version (object); code (string); field (string); message (string)

### semantics-equivalence-list
List semantic equivalence mappings
- `--concept` string — Optional filter by canonical concept name.
- `--data-source` string — Optional filter by data source name.
- response: `{items: [...], build_version, complete, data_sources, version, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: description (string); name (string); aggregation (string); aliases (array<object>); concept (string); data_source (string); filter (string); kind (string); name (string); type (string); unit (string); code (string); field (string); message (string)

### semantics-pack-list
List semantic content packs
- response: `{items: [...], build_version, complete, version, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: components (array<string>); data_source (string); expected_metrics (array<object>); golden (array<object>); identity (object); object_type (string); public (boolean); version (string); code (string); field (string); message (string)

<!-- GENERATED:o11y[object,infra,semantics] END -->
