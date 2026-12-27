# flashduty o11y (alerts & SLOs) — command card

Prereq: `SKILL.md` and `reference/o11y.md` read. Covers Observability alert rules, recording rule groups, alert instances, and SLO definitions, status, and error budgets.

## Quick hints

- **SQL alert expressions need explicit `AS` aliases**: `alert-rule-sql-columns` rejects unaliased expressions like `count()` — write `SELECT service, count() AS cnt FROM logs GROUP BY service`.
- **Bound `alert-instance-list`**: default `--limit` is 100 (can exceed 80 KB); pass `--limit 10` or filter by `--status firing` first.

Read verbs are free. Mutating verbs (`*-create`, `*-update`, `*-delete`, `*-enable`, `*-disable`, `*-save`, `*-batch-*`, `*-close`) change state — confirm before running, and back up existing rule/SLO definitions before overwriting or deleting.

<!-- GENERATED:o11y[alert,slo] START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### alert-batch-delete
Batch Delete Alert Objects
- `--dry-run` bool — When true, validates without deleting.
- body-only (`--data`): documents (array<object>) (required)
- response: `{items: [...], changed, dry_run, summary}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: action (string); active_alerts (integer); candidates (array<object>); diff (array<object>); ends_active_alerts (integer); folder (string); folder_id (integer); hints (array<object>); id (string); index (integer); kind (string); matched_by (string); message (string); name (string); reason (string); status (string); version (integer); violations (array<object>); warnings (array<object>); create (integer); delete (integer); failed (integer); unchanged (integer); update (integer)

### alert-export
Export Alert Objects
- `--group-ids` stringSlice — Optional recording rule group UUIDs to export (up to 1000).
- `--kinds` stringSlice — Filter exported kinds; defaults to all. · enum: alert_rule | recording_rule_group | slo
- `--portable` bool — When true, strips IDs and delivery targets and writes folder paths for cross-account use.
- `--rule-ids` stringSlice — Optional alert rule UUIDs to export (up to 1000).
- `--slo-ids` stringSlice — Optional SLO UUIDs to export (up to 1000).
- response: single object (`data` unwrapped to the top level) — fields: documents (array<object>); missing (array<string>); warnings (array<object>)

### alert-folder-health
Get Folder Alert Health Summary
- `--view` string — Folder scope: all (default) or mine. · enum: all | mine
- response: `{items: [...], team_lookup_failed, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: failing_rules (integer); firing_rules (integer); folder_id (integer); highest_severity (string); level (string); limited_rules (integer); code (string); field (string); message (string)

### alert-instance-close
Close Alert Instance
- `--alert-key` string (required) — Alert instance identifier.
- response: single object (`data` unwrapped to the top level) — fields: alert_key (string); closed (boolean); condition_met (boolean); hint (string); lifecycle_id (string)

### alert-instance-info
Get Alert Instance Details
- `--alert-key` string (required) — Alert instance identifier.
- response: single object (`data` unwrapped to the top level) — fields: alert_key (string); annotations (object); channel_ids (array<integer>); close_reason (string); condition_met (boolean); dims (object); ended_at (string); events (array<object>); hit_count (integer); last_hit_at (string); last_seen_at (string); lifecycle_id (string); lifecycles (array<object>); links (array<object>); missing_since_rule_change (boolean); oncall_integration_id (integer); query (string); query_values (object); rule_changed_at (string); rule_id (string); sample (any); severity (string); started_at (string); status (string); threshold (number); title (string); value (string); warnings (array<object>)

### alert-instance-list
List Alert Instances
- `--cursor` string — Pagination cursor from previous 'next_cursor'.
- `--limit` int64 — Page size (1 to 1000, default 100).
- `--rule-id` string — Optional alert rule UUID filter.
- `--severity` string — Optional severity filter: Critical, Warning, or Info. · enum: Critical | Warning | Info
- `--status` string — Optional status filter: firing or ok. · enum: firing | ok
- response: `{items: [...], next_cursor, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: alert_key (string); channel_ids (array<integer>); close_reason (string); condition_met (boolean); dims (object); ended_at (string); hit_count (integer); last_hit_at (string); last_seen_at (string); lifecycle_id (string); oncall_integration_id (integer); query_values (object); rule_id (string); severity (string); started_at (string); status (string); threshold (number); title (string); value (string); code (string); field (string); message (string)

### alert-instance-series
Query Alert Instance Time Series
- `--alert-key` string (required) — Alert instance identifier.
- `--end` int64 (required) — Range end (Unix timestamp in milliseconds or RFC 3339 / relative time string).
- `--max-points` int64 — Optional maximum number of points.
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 (required) — Range start (Unix timestamp in milliseconds or RFC 3339 / relative time string).
- `--timezone` string — Optional IANA timezone.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: single object (`data` unwrapped to the top level) — fields: alert_key (string); count_basis (string); covered_from (string); data_delay_seconds (integer); end (string); eval_step (integer); partial (boolean); pushdown_reason (string); pushed_down (boolean); rule_id (string); rule_type (string); series (array<object>); start (string); step (integer); step_adjusted (boolean); step_adjusted_reason (string); timezone (string); warnings (array<object>); window (integer)

### alert-object-firing-list
List Objects with Firing Alerts
- `--object-type` string (required) — Infrastructure object type (for example host, k8s_pod, k8s_node).
- response: `{items: [...], total, truncated, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: data_source (string); firing_count (integer); highest_severity (string); identity (object); name (string); code (string); field (string); message (string)

### alert-object-instance-list
List Object Alert Instances
- `--data-source` string (required) — Object data source identifier.
- `--object-type` string (required) — Infrastructure object type.
- body-only (`--data`): identity (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: ended (object); firing (object); history_from (string); truncated (boolean); warnings (array<object>)

### alert-object-summary
Summarize Firing Alerts by Object
- `--object-type` string (required) — Infrastructure object type.
- body-only (`--data`): objects (array<object>) (required)
- response: `{items: [...], warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: data_source (string); firing_count (integer); highest_severity (string); identity (object); severity_counts (object); code (string); field (string); message (string)

### alert-recording-group-create <folder-id>
Create Recording Rule Group
- `--data-delay-seconds` int64 — Data delay in seconds (0 to 86400, default 30).
- `--enabled` bool — Whether the group is enabled on creation (default true).
- `<folder-id>` (positional, required) int64 — Target folder ID.
- `--interval-seconds` int64 — Evaluation interval in seconds (15 to 3600, default 60).
- `--limit` int64 — Per-rule series limit (0 uses default 50000, max 200000).
- `--name` string (required) — Group name (unique within folder).
- body-only (`--data`): rules (array<object>) (required)
- response: single object (`data` unwrapped to the top level) — fields: changed (boolean); created_at (string); created_by (integer); data_delay_seconds (integer); effective_limit (integer); enabled (boolean); folder_id (integer); id (string); interval_seconds (integer); kind (string); limit (integer); name (string); query_language_upgrades (array<object>); rules (array<object>); status (object); updated_at (string); updated_by (integer); version (integer); warnings (array<object>)

### alert-recording-group-delete <group-id>
Delete Recording Rule Group
- `<group-id>` (positional, required) string — Recording rule group UUID.
- `--version` int64 (required) — Current positive version for optimistic locking.
- response: single object (`data` unwrapped to the top level) — fields: id (string)

### alert-recording-group-disable <group-id>
Disable Recording Rule Group
- `<group-id>` (positional, required) string — Recording rule group UUID.
- `--version` int64 — Optional version for optimistic locking.
- response: same shape as `alert-recording-group-create <folder-id>` above

### alert-recording-group-enable <group-id>
Enable Recording Rule Group
- `<group-id>` (positional, required) string — Recording rule group UUID.
- `--version` int64 — Optional version for optimistic locking.
- response: same shape as `alert-recording-group-create <folder-id>` above

### alert-recording-group-info <group-id>
Get Recording Rule Group Details
- `<group-id>` (positional, required) string — Recording rule group UUID.
- response: same shape as `alert-recording-group-create <folder-id>` above

### alert-recording-group-list
List Recording Rule Groups
- `--cursor` string — Pagination cursor from previous 'next_cursor'.
- `--enabled` bool — Optional enabled state filter.
- `--folder-id` int64 — Optional folder ID filter.
- `--include-subfolders` bool — Include subfolders when 'folder_id' is set (default true).
- `--limit` int64 — Page size (1 to 1000, default 100).
- `--name` string — Case-insensitive substring match against group name or output metric name.
- `--view` string — View filter: all (default) or mine. · enum: all | mine
- response: `{items: [...], next_cursor, team_lookup_failed, total, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: changed (boolean); created_at (string); created_by (integer); data_delay_seconds (integer); effective_limit (integer); enabled (boolean); folder_id (integer); id (string); interval_seconds (integer); kind (string); limit (integer); name (string); query_language_upgrades (array<object>); rules (array<object>); status (object); updated_at (string); updated_by (integer); version (integer); warnings (array<object>); code (string); field (string); message (string)

### alert-recording-group-test
Test Recording Rule Group
- `--data-delay-seconds` int64 — Data delay in seconds.
- `--folder-id` int64 — Optional folder ID (not required for trial run).
- `--interval-seconds` int64 — Evaluation interval in seconds.
- `--limit` int64 — Per-rule series limit.
- `--name` string — Group name.
- body-only (`--data`): rules (array<object>) (required)
- response: single object (`data` unwrapped to the top level) — fields: evaluated_at (string); evaluations_per_month (integer); failed (integer); interval_seconds (integer); limit (integer); rules (array<object>); total_monthly_points (integer); total_series (integer); warnings (array<object>)

### alert-recording-group-update <folder-id>
Update Recording Rule Group
- `--data-delay-seconds` int64 — Data delay in seconds.
- `--enabled` bool — Optional enabled state; omitted preserves current state.
- `<folder-id>` (positional, required) int64 — Target folder ID.
- `--id` string (required) — Recording rule group UUID.
- `--interval-seconds` int64 — Evaluation interval in seconds.
- `--limit` int64 — Per-rule series limit.
- `--name` string (required) — Group name.
- `--version` int64 (required) — Current positive version for optimistic locking.
- body-only (`--data`): rules (array<object>) (required)
- response: same shape as `alert-recording-group-create <folder-id>` above

### alert-rule-create <folder-id>
Create Alert Rule
- `--channel-ids` intSlice — Delivery channel IDs.
- `--enabled` bool — Whether the rule is enabled on creation (default true).
- `<folder-id>` (positional, required) int64 — Target folder ID.
- `--name` string (required) — Alert rule name (unique within folder).
- `--type` string (required) — Rule type: metric, log, trace, service, sql, or slo. · enum: metric | log | trace | service | sql | slo
- body-only (`--data`): annotations (object); labels (object); log (object); metric (object); recovery (object); schedule (object); service (object); slo (object); sql (object); trace (object); trigger (object)
- response: single object (`data` unwrapped to the top level) — fields: annotations (object); changed (boolean); channel_ids (array<integer>); created_at (string); created_by (integer); enabled (boolean); folder_id (integer); id (string); kind (string); labels (object); log (object); managed_by_slo (string); metric (object); name (string); query_language_upgrades (array<object>); recovery (object); schedule (object); service (object); slo (object); sql (object); trace (object); trigger (object); type (string); updated_at (string); updated_by (integer); version (integer); warnings (array<object>)

### alert-rule-delete <rule-id>
Delete Alert Rule
- `<rule-id>` (positional, required) string — Alert rule UUID.
- `--version` int64 (required) — Current positive version for optimistic locking.
- response: same shape as `alert-recording-group-delete <group-id>` above

### alert-rule-disable <rule-id>
Disable Alert Rule
- `<rule-id>` (positional, required) string — Alert rule UUID.
- response: same shape as `alert-rule-create <folder-id>` above

### alert-rule-enable <rule-id>
Enable Alert Rule
- `<rule-id>` (positional, required) string — Alert rule UUID.
- response: same shape as `alert-rule-create <folder-id>` above

### alert-rule-import <folder-id>
Import Alert & Recording Rules
- `--content` string (required) — Raw YAML or JSON content (max 4 MiB).
- `--dry-run` bool — When true, runs validation and preflight without saving.
- `--enable-recording` bool — When true, newly created recording rule groups are enabled immediately (default false).
- `<folder-id>` (positional, required) int64 — Target folder ID.
- `--format` string (required) — Source format: prometheus or nightingale. · enum: prometheus | nightingale
- body-only (`--data`): targets (array<object>)
- response: `{items: [...], changed, documents, dry_run, preflight, summary}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: action (string); active_alerts (integer); candidates (array<object>); diff (array<object>); ends_active_alerts (integer); folder (string); folder_id (integer); hints (array<object>); id (string); index (integer); kind (string); matched_by (string); message (string); name (string); reason (string); status (string); version (integer); violations (array<object>); warnings (array<object>); enabled_monthly_points (integer); missing_metrics (array<object>); not_checked (array<string>); record_conflicts (array<object>); recording_groups (array<object>); total_monthly_points (integer); total_series (integer); trial_failed (integer); create (integer); delete (integer); failed (integer); unchanged (integer); update (integer)

### alert-rule-info <rule-id>
Get Alert Rule Details
- `<rule-id>` (positional, required) string — Alert rule UUID.
- response: same shape as `alert-rule-create <folder-id>` above

### alert-rule-list
List Alert Rules
- `--cursor` string — Pagination cursor from previous 'next_cursor'.
- `--enabled` bool — Optional enabled state filter.
- `--folder-id` int64 — Optional folder ID filter.
- `--has-channels` bool — When false, only returns rules without delivery channels.
- `--include-subfolders` bool — Include subfolders when 'folder_id' is set (default true).
- `--limit` int64 — Page size (1 to 1000, default 100).
- `--name` string — Case-insensitive name substring filter.
- `--query` string — Space-separated search terms matching name, rule ID, labels ('key:value'), or query text.
- `--sort-by` string — Sort field: name, type, instances, last_eval, failures, created, or fired_7d. · enum: name | type | instances | last_eval | failures | created | fired_7d
- `--sort-order` string — Sort direction: asc (default) or desc. · enum: asc | desc
- `--states` stringSlice — Filter by rule states (matches any). · enum: firing | failing | limited | long_firing | never_fired
- `--types` stringSlice — Filter by rule types. · enum: metric | log | trace | service | sql | slo
- `--view` string — View scope: all (default) or mine. · enum: all | mine
- response: `{items: [...], next_cursor, oncall_integration_id, team_lookup_failed, total, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: annotations (object); channel_ids (array<integer>); created_at (string); created_by (integer); enabled (boolean); folder_id (integer); id (string); kind (string); labels (object); log (object); managed_by_slo (string); metric (object); name (string); query_language_upgrades (array<object>); recovery (object); schedule (object); service (object); slo (object); sql (object); stats (object); status (object); trace (object); trigger (object); type (string); updated_at (string); updated_by (integer); version (integer); code (string); field (string); message (string)

### alert-rule-preview
Preview Alert Rule
- `--end` int64 — Optional range end, Unix timestamp in milliseconds (default now).
- `--limit` int64 — Maximum top groups to return (1 to 20, default 6).
- `--since` string — Window start, written to start (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start/--end also sets is an error.
- `--start` int64 — Optional range start, Unix timestamp in milliseconds (default 6h ago, max 7d).
- `--timezone` string — Optional IANA timezone.
- `--until` string — Window end, written to end (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): rule (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: count_basis (string); covered_from (string); data_delay_seconds (integer); end (string); eval_step (integer); group_count (integer); groups (array<object>); levels (array<object>); op (string); over_threshold (integer); partial (boolean); recovery_threshold (number); replay (any); rule_type (string); start (string); step (integer); timezone (string); warnings (array<object>); window (integer)

### alert-rule-revision-info <rule-id>
Get Alert Rule Revision
- `<rule-id>` (positional, required) string — Alert rule UUID.
- `--version` int64 (required) — Revision version number (positive integer).
- response: single object (`data` unwrapped to the top level) — fields: created_at (string); created_by (integer); enabled (boolean); op (string); rule_id (string); spec (object); version (integer); warnings (array<object>)

### alert-rule-revision-list <rule-id>
List Alert Rule Revisions
- `<rule-id>` (positional, required) string — Alert rule UUID.
- response: `{items: [...], warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: created_at (string); created_by (integer); enabled (boolean); op (string); version (integer); code (string); field (string); message (string)

### alert-rule-sql-columns
Discover SQL Alert Columns
- `--sql` string (required) — Read-only ClickHouse-dialect SELECT query to inspect.
- response: single object (`data` unwrapped to the top level) — fields: columns (array<object>); has_user_time_filter (boolean); rows (integer); warnings (array<object>)

### alert-rule-status <rule-id>
Get Alert Rule Status
- `<rule-id>` (positional, required) string — Alert rule UUID.
- response: single object (`data` unwrapped to the top level) — fields: consecutive_failures (integer); deferred (integer); failing_since_at (string); firing_count (integer); firing_since_at (string); highest_severity (string); last_duration_ms (integer); last_error_type (string); last_eval_at (string); last_outcome (string); last_sample_error_type (string); limited (boolean); limited_dropped (integer); limited_since_at (string); limited_untracked (integer); rule_id (string); sample_failures (integer); skipped_overlap (integer); skipped_platform_busy (integer); stats (object); warnings (array<object>)

### alert-rule-update <folder-id>
Update Alert Rule
- `--channel-ids` intSlice — Delivery channel IDs.
- `--enabled` bool — Optional enabled state; omitted preserves current state.
- `<folder-id>` (positional, required) int64 — Target folder ID.
- `--id` string (required) — Alert rule UUID.
- `--name` string (required) — Alert rule name.
- `--type` string (required) — Rule type: metric, log, trace, service, sql, or slo. · enum: metric | log | trace | service | sql | slo
- `--version` int64 (required) — Current positive version for optimistic locking.
- body-only (`--data`): annotations (object); labels (object); log (object); metric (object); recovery (object); schedule (object); service (object); slo (object); sql (object); trace (object); trigger (object)
- response: same shape as `alert-rule-create <folder-id>` above

### alert-save
Batch Save Alert Objects
- `--dry-run` bool — When true, validates and plans without writing.
- body-only (`--data`): documents (array<object>) (required)
- response: `{items: [...], changed, documents, dry_run, summary}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: action (string); active_alerts (integer); candidates (array<object>); diff (array<object>); ends_active_alerts (integer); folder (string); folder_id (integer); hints (array<object>); id (string); index (integer); kind (string); matched_by (string); message (string); name (string); reason (string); status (string); version (integer); violations (array<object>); warnings (array<object>); create (integer); delete (integer); failed (integer); unchanged (integer); update (integer)

### alert-service-instance-list
List Service Alert Instances
- `--env` string — Optional environment filter (null means all, empty string means unset).
- `--service-name` string (required) — Service name.
- `--service-namespace` string — Optional service namespace.
- response: `{items: [...], total, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: alert_key (string); rule_id (string); rule_name (string); severity (string); started_at (string); title (string); code (string); field (string); message (string)

### alert-service-summary
Summarize Firing Alerts by Service
- `--env` string — Optional environment filter (null means all, empty string means unset).
- body-only (`--data`): services (array<object>) (required)
- response: `{items: [...], warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: firing_count (integer); highest_severity (string); service_name (string); service_namespace (string); code (string); field (string); message (string)

### slo-create <folder-id>
Create an SLO
- `--description` string — Optional description (max 2000 characters).
- `<folder-id>` (positional, required) int64 — Target folder ID.
- `--group-by` stringSlice — Up to 2 label names to group SLO calculations by.
- `--name` string (required) — SLO name (unique within folder).
- `--target` float64 (required) — Target percentage (e.g. 99.9).
- body-only (`--data`): alerting (object); labels (object); sli (object) (required); window (object)
- response: single object (`data` unwrapped to the top level) — fields: alerting (object); alerting_rules (object); alerting_tiers (array<object>); changed (boolean); created_at (string); created_by (integer); definition_updated_at (string); definition_version (integer); description (string); folder_id (integer); group_by (array<string>); id (string); kind (string); labels (object); name (string); query_language_upgrades (array<object>); sli (object); target (number); updated_at (string); updated_by (integer); version (integer); warnings (array<object>); window (object)

### slo-delete <slo-id>
Delete an SLO
- `<slo-id>` (positional, required) string — SLO UUID to delete.
- `--version` int64 (required) — Current optimistic-locking version.
- response: same shape as `alert-recording-group-delete <group-id>` above

### slo-info <slo-id>
Get SLO details
- `<slo-id>` (positional, required) string — SLO UUID.
- response: same shape as `slo-create <folder-id>` above

### slo-list
List SLOs
- `--cursor` string — Pagination cursor from previous response.
- `--data-source` string — Filter by SLI data source: service or promql. · enum: service | promql
- `--firing` string — Filter by managed alert firing state: active, inactive, disabled, or unknown. · enum: active | inactive | disabled | unknown
- `--folder-id` int64 — Optional folder ID filter.
- `--include-subfolders` bool — Include descendant folders when folder_id is set (default true).
- `--limit` int64 — Page size.
- `--name` string — Case-insensitive substring filter on SLO name.
- `--service-name` string — Filter service-based SLOs by service name.
- `--service-namespace` string — Service namespace filter (effective with service_name).
- `--sort-by` string — Sort field: budget (default is name).
- `--sort-order` string — Sort order with sort_by=budget: asc or desc. · enum: asc | desc
- `--status` string — Filter by status: met, missed, computing, no_data, or error. · enum: met | missed | computing | no_data | error
- `--view` string — Folder view scope: all or mine. · enum: all | mine
- `--with-firing-count` bool — When true, include managed_firing_count per item.
- body-only (`--data`): service_summary (object)
- response: `{items: [...], next_cursor, team_lookup_failed, total, warnings}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: alerting (object); alerting_rules (object); alerting_tiers (array<object>); created_at (string); created_by (integer); definition_updated_at (string); definition_version (integer); description (string); folder_id (integer); group_by (array<string>); id (string); kind (string); labels (object); managed_firing_count (integer); name (string); sli (object); status (object); target (number); updated_at (string); updated_by (integer); version (integer); warnings (array<object>); window (object); code (string); field (string); message (string)

### slo-status <slo-id>
Get SLO runtime status
- `<slo-id>` (positional, required) string — SLO UUID.
- `--with-alerting-status` bool — When true, include evaluation status of managed burn-rate rules.
- `--with-trend` bool — When true, include bucketed trend points for the worst group.
- response: single object (`data` unwrapped to the top level) — fields: alerting_status (object); attainment (number); budget_remaining (number); burn_rates (object); definition_version (integer); good (number); groups (array<object>); message (string); progress (object); slo_id (string); state (string); total (number); trend (array<object>); warnings (array<object>); window (object); worst_group (object)

### slo-update <folder-id>
Update an SLO
- `--description` string — Optional description.
- `<folder-id>` (positional, required) int64 — Target folder ID.
- `--group-by` stringSlice — Up to 2 grouping labels.
- `--id` string (required) — SLO UUID to update.
- `--name` string (required) — SLO name.
- `--target` float64 (required) — Target percentage.
- `--version` int64 (required) — Current optimistic-locking version.
- body-only (`--data`): alerting (object); labels (object); sli (object) (required); window (object)
- response: same shape as `slo-create <folder-id>` above

<!-- GENERATED:o11y[alert,slo] END -->
