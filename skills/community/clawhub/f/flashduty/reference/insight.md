# flashduty insight — command card

Prereq: `SKILL.md` read. All `insight` verbs are **read-only** — no mutations, no confirmations needed.

## Route here when

"噪声治理 / 高频告警 / MTTA / MTTR / 绩效复盘 / 月报 / SRE review / noise reduction / alert fatigue / who responds fastest / channel performance / team metrics / incident export / CSV export" → **insight**.

"per-person notification counts / 通知次数 / 通知量 (how many notifications did a person receive)" → **insight responder** (`total_notifications`); per-person delivery outcome detail lives in `incident timeline` `i_notify` entries (`person_id` + `failed_reason` only — no answer/接通 field), not here.

Do **not** hand-aggregate from `alert list` / `incident list` — `insight` does server-side aggregation and gives authoritative numbers. Key IDs you may need: `--team-ids` and `--channel-ids` from `flashduty channel list` or `flashduty team list`; `--responder-ids` from `flashduty member list`.

## Intent → verb

| want | verb |
|---|---|
| top noisy alert sources by check/resource | `top-alerts` |
| finer noise drill-down (sort, severity, team/channel filter, time buckets) | `alert-topk-by-label` |
| account-wide MTTA/MTTR/ack-rate roll-up | `account` |
| per-channel breakdown | `channel` |
| per-team breakdown | `team` |
| per-responder MTTA/workload breakdown | `responder` |
| per-incident list with response time columns | `incidents` |
| per-incident list with rich filters (severity, responder, cursor) | `incident-list` |
| CSV export of incidents | `incident-export` |
| CSV export of responder metrics | `responder-export` |
| CSV export of channel metrics | `channel-export` |
| CSV export of team metrics | `team-export` |

## Hot flow — weekly SRE review

```bash
# account-level roll-up for past 30 days (--until defaults to now)
flashduty insight account --since 30d --output-format toon

# per-team and per-channel breakdowns (same flags)
flashduty insight team    --since 30d --output-format toon
flashduty insight channel --since 30d --output-format toon

# who responded slowest (per-responder MTTA)
flashduty insight responder --since 30d --output-format toon

# top-10 noisiest check sources this week
flashduty insight top-alerts --label check --since 7d --output-format toon

# per-incident list with MTTA/MTTR
flashduty insight incidents --since 30d --limit 50 --output-format toon
```

## Hot flow — 月报 CSV export

```bash
flashduty insight incident-export  --since 30d > incidents.csv
flashduty insight responder-export --since 30d > responders.csv
flashduty insight channel-export   --since 30d > channels.csv
flashduty insight team-export      --since 30d > teams.csv
```

<!-- GENERATED:insight START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### account
Get account-level insight
- `--aggregate-unit` string — Split the range into time buckets; omit for a single bucket covering the whole range. Requires a range of at least 24 hours, and 'day' allows at most 31 days. - 'day': calendar days in 'time_zone' (the first bucket runs from 'start_time' to the next midnight). - 'week': consecutive 7-day buckets starting at 'start_time' (not aligned to Monday). - 'month': calendar months in 'time_zone' (the first bucket runs from 'start_time' to the 1st of the next month). · enum: day | week | month
- `--asc` bool — Sort ascending when 'true', descending (default) otherwise. Used by the incident list and export; '/insight/alert/topk-by-label' has its own 'asc'.
- `--channel-ids` intSlice — Filter by channel IDs. At most 100 entries.
- `--description-html-to-text` bool — Strip HTML markup from the description column when exporting.
- `--end-time` string (required) — End time, Unix seconds. Must be greater than 'start_time'. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice — CSV column keys to include in the export, in the given order; unknown or duplicate keys are rejected. The valid key set differs per export endpoint — see each export operation's description. Only used by the export endpoints; at most 50 entries.
- `--incident-ids` stringSlice — Filter by incident IDs (24-character hex). Used only by the incident list and export. At most 100 entries.
- `--include-ever-muted` bool — Include incidents that have ever been muted. By default, they are excluded.
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool — Restrict results to the caller's teams (intersected with 'team_ids' when both are set). When that intersection is empty, or the caller belongs to no team, the result is empty.
- `--orderby` string — Sort field of the incident list; only 'created_at' (incident creation time, the default). Used by '/insight/incident/list' and '/insight/incident/export'. · enum: created_at
- `--query` string — Substring match on the incident title (SQL 'LIKE %query%').
- `--responder-ids` intSlice — Filter by responder member IDs. Used by '/insight/responder' (which responders to return) and the incident list/export (incidents any of them responded to); ignored by the account/team/channel and top-K endpoints. At most 100 entries.
- `--seconds-to-ack-from` int64 — Lower bound (inclusive) on time-to-acknowledge, in seconds. (min 0)
- `--seconds-to-ack-to` int64 — Upper bound (exclusive) on time-to-acknowledge, in seconds. Must be greater than 'seconds_to_ack_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--seconds-to-close-from` int64 — Lower bound (inclusive) on time-to-close, in seconds. (min 0)
- `--seconds-to-close-to` int64 — Upper bound (exclusive) on time-to-close, in seconds. Must be greater than 'seconds_to_close_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--severities` stringSlice — Filter by severity: 'Critical', 'Warning', 'Info', or 'Ok'. At most 3 entries. · enum: Critical | Warning | Info | Ok
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--split-hours` bool — When 'true', each bucket is further split into 'work', 'sleep' and 'off' hours, returned as separate rows with 'hours' set.
- `--start-time` string (required) — Start time, Unix seconds. Must be greater than 0. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice — Filter by team IDs. At most 100 entries.
- `--time-zone` string — IANA time zone (for example 'Asia/Shanghai' or 'UTC') used to cut 'aggregate_unit' buckets; abbreviations such as 'EST' and 'Etc/GMT±N' are rejected. Defaults to UTC. '/insight/incident/export' uses it to render times, falling back to the account time zone and then 'Asia/Shanghai'.
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (object); labels (object)
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: acknowledgement_pct (number); channel_id (integer); channel_name (string); hours (string); mean_seconds_to_ack (number); mean_seconds_to_close (number); noise_reduction_pct (number); responder_id (integer); responder_name (string); team_id (integer); team_name (string); total_alert_cnt (integer); total_alert_event_cnt (integer); total_engaged_seconds (integer); total_incident_cnt (integer); total_incidents_acknowledged (integer); total_incidents_auto_closed (integer); total_incidents_closed (integer); total_incidents_escalated (integer); total_incidents_manually_closed (integer); total_incidents_manually_escalated (integer); total_incidents_reassigned (integer); total_incidents_timeout_closed (integer); total_incidents_timeout_escalated (integer); total_interruptions (integer); total_notifications (integer); total_seconds_to_ack (integer); total_seconds_to_close (integer); ts (string)

### alert-topk-by-label
Get top-K alerts grouped by check or resource
- `--aggregate-unit` string — Split the range into time buckets; omit for a single bucket covering the whole range. Requires a range of at least 24 hours, and 'day' allows at most 31 days. - 'day': calendar days in 'time_zone' (the first bucket runs from 'start_time' to the next midnight). - 'week': consecutive 7-day buckets starting at 'start_time' (not aligned to Monday). - 'month': calendar months in 'time_zone' (the first bucket runs from 'start_time' to the 1st of the next month). · enum: day | week | month
- `--asc` bool — Sort ascending when 'true', descending otherwise.
- `--channel-ids` intSlice — Filter by channel IDs. At most 100 entries.
- `--description-html-to-text` bool — Strip HTML markup from the description column when exporting.
- `--end-time` string (required) — End time, Unix seconds. Must be greater than 'start_time'. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice — CSV column keys to include in the export, in the given order; unknown or duplicate keys are rejected. The valid key set differs per export endpoint — see each export operation's description. Only used by the export endpoints; at most 50 entries.
- `--incident-ids` stringSlice — Filter by incident IDs (24-character hex). Used only by the incident list and export. At most 100 entries.
- `--include-ever-muted` bool — Include incidents that have ever been muted. By default, they are excluded.
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool — Restrict results to the caller's teams (intersected with 'team_ids' when both are set). When that intersection is empty, or the caller belongs to no team, the result is empty.
- `--k` int64 — Number of label values to return, between 1 and 100 (default 20). With 'split_hours', applied per hour bucket. (1-100)
- `--label` string (required) — Aggregation dimension. 'check' aggregates by the event's 'labels.check' label (monitoring check); 'resource' aggregates by the 'labels.resource' label (monitored resource identifier). · enum: check | resource
- `--orderby` string — Sort field. 'total_alert_cnt' sorts by alert count; 'total_alert_event_cnt' sorts by raw alert event count (default). · enum: total_alert_cnt | total_alert_event_cnt
- `--query` string — Substring match on the incident title (SQL 'LIKE %query%').
- `--responder-ids` intSlice — Filter by responder member IDs. Used by '/insight/responder' (which responders to return) and the incident list/export (incidents any of them responded to); ignored by the account/team/channel and top-K endpoints. At most 100 entries.
- `--seconds-to-ack-from` int64 — Lower bound (inclusive) on time-to-acknowledge, in seconds. (min 0)
- `--seconds-to-ack-to` int64 — Upper bound (exclusive) on time-to-acknowledge, in seconds. Must be greater than 'seconds_to_ack_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--seconds-to-close-from` int64 — Lower bound (inclusive) on time-to-close, in seconds. (min 0)
- `--seconds-to-close-to` int64 — Upper bound (exclusive) on time-to-close, in seconds. Must be greater than 'seconds_to_close_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--severities` stringSlice — Filter by severity: 'Critical', 'Warning', 'Info', or 'Ok'. At most 3 entries. · enum: Critical | Warning | Info | Ok
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--split-hours` bool — When 'true', each bucket is further split into 'work', 'sleep' and 'off' hours, returned as separate rows with 'hours' set.
- `--start-time` string (required) — Start time, Unix seconds. Must be greater than 0. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice — Filter by team IDs. At most 100 entries.
- `--time-zone` string — IANA time zone (for example 'Asia/Shanghai' or 'UTC') used to cut 'aggregate_unit' buckets; abbreviations such as 'EST' and 'Etc/GMT±N' are rejected. Defaults to UTC. '/insight/incident/export' uses it to render times, falling back to the account time zone and then 'Asia/Shanghai'.
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (object); labels (object)
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: hours (string); label (string); total_alert_cnt (integer); total_alert_event_cnt (integer)

### breakdown
Get incident breakdown
- `--ack-sla-seconds` int64 — Acknowledgement SLA in seconds, used by 'ack_bucket'; 0 or omitted means 300 (5 minutes). (min 0)
- `--asc` bool — Sort ascending when 'true', descending (default) otherwise. Used by the incident list and export; '/insight/alert/topk-by-label' has its own 'asc'.
- `--channel-ids` intSlice — Filter by channel IDs. At most 100 entries.
- `--close-sla-seconds` int64 — Close SLA in seconds, used by 'close_bucket'; 0 or omitted means 3600 (1 hour). (min 0)
- `--compare-mode` string — Comparison window; the default 'none' returns only the requested range. - 'none': no comparison. - 'prev_period': the equally long window immediately before 'start_time'. - 'prev_week': the same range shifted back 7 days. - 'prev_month': the same range shifted back one calendar month. - 'prev_year': the same range shifted back one calendar year. · enum: none | prev_period | prev_week | prev_month | prev_year
- `--description-html-to-text` bool — Strip HTML markup from the description column when exporting.
- `--end-time` string (required) — End time, Unix seconds. Must be greater than 'start_time'. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice — CSV column keys to include in the export, in the given order; unknown or duplicate keys are rejected. The valid key set differs per export endpoint — see each export operation's description. Only used by the export endpoints; at most 50 entries.
- `--group-bys` stringSlice — Buckets to return, at most 10; an empty or omitted list returns every bucket except 'dow_hour'. - 'progress': triggered / processing / closed. - 'severity': critical / warning / info, with 'Other' for the rest. - 'closed_by': auto / manually / timeout / unclosed. - 'hours': work / off / sleep, with 'Other' for the rest. - 'ack_bucket': acknowledgement-SLA duration buckets. - 'close_bucket': close-SLA duration buckets. - 'dow_hour': incident counts per day of week and hour. · enum: progress | severity | closed_by | hours | ack_bucket | close_bucket | dow_hour
- `--incident-ids` stringSlice — Filter by incident IDs (24-character hex). Used only by the incident list and export. At most 100 entries.
- `--include-ever-muted` bool — Include incidents that have ever been muted. By default, they are excluded.
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool — Restrict results to the caller's teams (intersected with 'team_ids' when both are set). When that intersection is empty, or the caller belongs to no team, the result is empty.
- `--orderby` string — Sort field of the incident list; only 'created_at' (incident creation time, the default). Used by '/insight/incident/list' and '/insight/incident/export'. · enum: created_at
- `--query` string — Substring match on the incident title (SQL 'LIKE %query%').
- `--responder-ids` intSlice — Filter by responder member IDs. Used by '/insight/responder' (which responders to return) and the incident list/export (incidents any of them responded to); ignored by the account/team/channel and top-K endpoints. At most 100 entries.
- `--seconds-to-ack-from` int64 — Lower bound (inclusive) on time-to-acknowledge, in seconds. (min 0)
- `--seconds-to-ack-to` int64 — Upper bound (exclusive) on time-to-acknowledge, in seconds. Must be greater than 'seconds_to_ack_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--seconds-to-close-from` int64 — Lower bound (inclusive) on time-to-close, in seconds. (min 0)
- `--seconds-to-close-to` int64 — Upper bound (exclusive) on time-to-close, in seconds. Must be greater than 'seconds_to_close_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--severities` stringSlice — Filter by severity: 'Critical', 'Warning', 'Info', or 'Ok'. At most 3 entries. · enum: Critical | Warning | Info | Ok
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` string (required) — Start time, Unix seconds. Must be greater than 0. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice — Filter by team IDs. At most 100 entries.
- `--time-zone` string — IANA time zone (for example 'Asia/Shanghai' or 'UTC') used to cut 'aggregate_unit' buckets; abbreviations such as 'EST' and 'Etc/GMT±N' are rejected. Defaults to UTC. '/insight/incident/export' uses it to render times, falling back to the account time zone and then 'Asia/Shanghai'.
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (object); labels (object)
- response: single object (`data` unwrapped to the top level) — fields: ack_stats (object); close_stats (object); closed_by (array<object>); compare_mode (string); compare_range (object); heatmap (array<object>); hours (array<object>); progress (array<object>); severity (array<object>); summary (object)

### channel
Get channel insight
- `--aggregate-unit` string — Split the range into time buckets; omit for a single bucket covering the whole range. Requires a range of at least 24 hours, and 'day' allows at most 31 days. - 'day': calendar days in 'time_zone' (the first bucket runs from 'start_time' to the next midnight). - 'week': consecutive 7-day buckets starting at 'start_time' (not aligned to Monday). - 'month': calendar months in 'time_zone' (the first bucket runs from 'start_time' to the 1st of the next month). · enum: day | week | month
- `--asc` bool — Sort ascending when 'true', descending (default) otherwise. Used by the incident list and export; '/insight/alert/topk-by-label' has its own 'asc'.
- `--channel-ids` intSlice — Filter by channel IDs. At most 100 entries.
- `--description-html-to-text` bool — Strip HTML markup from the description column when exporting.
- `--end-time` string (required) — End time, Unix seconds. Must be greater than 'start_time'. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice — CSV column keys to include in the export, in the given order; unknown or duplicate keys are rejected. The valid key set differs per export endpoint — see each export operation's description. Only used by the export endpoints; at most 50 entries.
- `--incident-ids` stringSlice — Filter by incident IDs (24-character hex). Used only by the incident list and export. At most 100 entries.
- `--include-ever-muted` bool — Include incidents that have ever been muted. By default, they are excluded.
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool — Restrict results to the caller's teams (intersected with 'team_ids' when both are set). When that intersection is empty, or the caller belongs to no team, the result is empty.
- `--orderby` string — Sort field of the incident list; only 'created_at' (incident creation time, the default). Used by '/insight/incident/list' and '/insight/incident/export'. · enum: created_at
- `--query` string — Substring match on the incident title (SQL 'LIKE %query%').
- `--responder-ids` intSlice — Filter by responder member IDs. Used by '/insight/responder' (which responders to return) and the incident list/export (incidents any of them responded to); ignored by the account/team/channel and top-K endpoints. At most 100 entries.
- `--seconds-to-ack-from` int64 — Lower bound (inclusive) on time-to-acknowledge, in seconds. (min 0)
- `--seconds-to-ack-to` int64 — Upper bound (exclusive) on time-to-acknowledge, in seconds. Must be greater than 'seconds_to_ack_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--seconds-to-close-from` int64 — Lower bound (inclusive) on time-to-close, in seconds. (min 0)
- `--seconds-to-close-to` int64 — Upper bound (exclusive) on time-to-close, in seconds. Must be greater than 'seconds_to_close_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--severities` stringSlice — Filter by severity: 'Critical', 'Warning', 'Info', or 'Ok'. At most 3 entries. · enum: Critical | Warning | Info | Ok
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--split-hours` bool — When 'true', each bucket is further split into 'work', 'sleep' and 'off' hours, returned as separate rows with 'hours' set.
- `--start-time` string (required) — Start time, Unix seconds. Must be greater than 0. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice — Filter by team IDs. At most 100 entries.
- `--time-zone` string — IANA time zone (for example 'Asia/Shanghai' or 'UTC') used to cut 'aggregate_unit' buckets; abbreviations such as 'EST' and 'Etc/GMT±N' are rejected. Defaults to UTC. '/insight/incident/export' uses it to render times, falling back to the account time zone and then 'Asia/Shanghai'.
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (object); labels (object)
- response: same shape as `account` above

### channel-export
Export channel insight
- `--aggregate-unit` string — Split the range into time buckets; omit for a single bucket covering the whole range. Requires a range of at least 24 hours, and 'day' allows at most 31 days. - 'day': calendar days in 'time_zone' (the first bucket runs from 'start_time' to the next midnight). - 'week': consecutive 7-day buckets starting at 'start_time' (not aligned to Monday). - 'month': calendar months in 'time_zone' (the first bucket runs from 'start_time' to the 1st of the next month). · enum: day | week | month
- `--asc` bool — Sort ascending when 'true', descending (default) otherwise. Used by the incident list and export; '/insight/alert/topk-by-label' has its own 'asc'.
- `--channel-ids` intSlice — Filter by channel IDs. At most 100 entries.
- `--description-html-to-text` bool — Strip HTML markup from the description column when exporting.
- `--end-time` string (required) — End time, Unix seconds. Must be greater than 'start_time'. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice — CSV column keys to include in the export, in the given order; unknown or duplicate keys are rejected. The valid key set differs per export endpoint — see each export operation's description. Only used by the export endpoints; at most 50 entries.
- `--incident-ids` stringSlice — Filter by incident IDs (24-character hex). Used only by the incident list and export. At most 100 entries.
- `--include-ever-muted` bool — Include incidents that have ever been muted. By default, they are excluded.
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool — Restrict results to the caller's teams (intersected with 'team_ids' when both are set). When that intersection is empty, or the caller belongs to no team, the result is empty.
- `--orderby` string — Sort field of the incident list; only 'created_at' (incident creation time, the default). Used by '/insight/incident/list' and '/insight/incident/export'. · enum: created_at
- `--query` string — Substring match on the incident title (SQL 'LIKE %query%').
- `--responder-ids` intSlice — Filter by responder member IDs. Used by '/insight/responder' (which responders to return) and the incident list/export (incidents any of them responded to); ignored by the account/team/channel and top-K endpoints. At most 100 entries.
- `--seconds-to-ack-from` int64 — Lower bound (inclusive) on time-to-acknowledge, in seconds. (min 0)
- `--seconds-to-ack-to` int64 — Upper bound (exclusive) on time-to-acknowledge, in seconds. Must be greater than 'seconds_to_ack_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--seconds-to-close-from` int64 — Lower bound (inclusive) on time-to-close, in seconds. (min 0)
- `--seconds-to-close-to` int64 — Upper bound (exclusive) on time-to-close, in seconds. Must be greater than 'seconds_to_close_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--severities` stringSlice — Filter by severity: 'Critical', 'Warning', 'Info', or 'Ok'. At most 3 entries. · enum: Critical | Warning | Info | Ok
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--split-hours` bool — When 'true', each bucket is further split into 'work', 'sleep' and 'off' hours, returned as separate rows with 'hours' set.
- `--start-time` string (required) — Start time, Unix seconds. Must be greater than 0. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice — Filter by team IDs. At most 100 entries.
- `--time-zone` string — IANA time zone (for example 'Asia/Shanghai' or 'UTC') used to cut 'aggregate_unit' buckets; abbreviations such as 'EST' and 'Etc/GMT±N' are rejected. Defaults to UTC. '/insight/incident/export' uses it to render times, falling back to the account time zone and then 'Asia/Shanghai'.
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (object); labels (object)

### incident-export
Export insight incidents
- `--asc` bool
- `--channel-ids` intSlice
- `--description-html-to-text` bool
- `--end-time` string — Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice
- `--incident-ids` stringSlice
- `--include-ever-muted` bool
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool
- `--orderby` string
- `--query` string
- `--responder-ids` intSlice
- `--seconds-to-ack-from` int64
- `--seconds-to-ack-to` int64
- `--seconds-to-close-from` int64
- `--seconds-to-close-to` int64
- `--severities` stringSlice
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` string — Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice
- `--time-zone` string
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (JSON); labels (JSON)

### incident-list
List insight incidents
- `--asc` bool — Sort ascending when 'true', descending (default) otherwise. Used by the incident list and export; '/insight/alert/topk-by-label' has its own 'asc'.
- `--channel-ids` intSlice — Filter by channel IDs. At most 100 entries.
- `--description-html-to-text` bool — Strip HTML markup from the description column when exporting.
- `--end-time` string (required) — End time, Unix seconds. Must be greater than 'start_time'. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice — CSV column keys to include in the export, in the given order; unknown or duplicate keys are rejected. The valid key set differs per export endpoint — see each export operation's description. Only used by the export endpoints; at most 50 entries.
- `--incident-ids` stringSlice — Filter by incident IDs (24-character hex). Used only by the incident list and export. At most 100 entries.
- `--include-ever-muted` bool — Include incidents that have ever been muted. By default, they are excluded.
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool — Restrict results to the caller's teams (intersected with 'team_ids' when both are set). When that intersection is empty, or the caller belongs to no team, the result is empty.
- `--limit` int64 — Page size, max 100, default 20. (0-100)
- `--orderby` string — Sort field of the incident list; only 'created_at' (incident creation time, the default). Used by '/insight/incident/list' and '/insight/incident/export'. · enum: created_at
- `--page` int64 — Page number, starting at 1. Used when 'search_after_ctx' is not provided; 'p * limit' must stay within 10,000 records. (min 0)
- `--query` string — Substring match on the incident title (SQL 'LIKE %query%').
- `--responder-ids` intSlice — Filter by responder member IDs. Used by '/insight/responder' (which responders to return) and the incident list/export (incidents any of them responded to); ignored by the account/team/channel and top-K endpoints. At most 100 entries.
- `--search-after-ctx` string — Cursor token returned by a previous page (the incident ID of its last row). Pass it back to fetch the next page.
- `--seconds-to-ack-from` int64 — Lower bound (inclusive) on time-to-acknowledge, in seconds. (min 0)
- `--seconds-to-ack-to` int64 — Upper bound (exclusive) on time-to-acknowledge, in seconds. Must be greater than 'seconds_to_ack_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--seconds-to-close-from` int64 — Lower bound (inclusive) on time-to-close, in seconds. (min 0)
- `--seconds-to-close-to` int64 — Upper bound (exclusive) on time-to-close, in seconds. Must be greater than 'seconds_to_close_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--severities` stringSlice — Filter by severity: 'Critical', 'Warning', 'Info', or 'Ok'. At most 3 entries. · enum: Critical | Warning | Info | Ok
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` string (required) — Start time, Unix seconds. Must be greater than 0. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice — Filter by team IDs. At most 100 entries.
- `--time-zone` string — IANA time zone (for example 'Asia/Shanghai' or 'UTC') used to cut 'aggregate_unit' buckets; abbreviations such as 'EST' and 'Etc/GMT±N' are rejected. Defaults to UTC. '/insight/incident/export' uses it to render times, falling back to the account time zone and then 'Asia/Shanghai'.
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (object); labels (object)
- response: `{items: [...], has_next_page, search_after_ctx, total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: acknowledgements (integer); active_alert_cnt (integer); alert_cnt (integer); alert_event_cnt (integer); assigned_to (object); assignments (integer); channel_id (integer); channel_name (string); closed_by (string); closer_id (integer); closer_name (string); created_at (string); creator_id (integer); creator_name (string); description (string); engaged_seconds (integer); escalations (integer); ever_muted (boolean); fields (object); frequency (string); hours (string); incident_id (string); interruptions (integer); labels (object); manual_escalations (integer); notifications (integer); owner_id (integer); owner_name (string); progress (string); reassignments (integer); responders (array<object>); seconds_to_ack (integer); seconds_to_close (integer); severity (string); snoozed_before (string); team_id (integer); team_name (string); timeout_escalations (integer); title (string)

### incidents
Query incidents with performance metrics
- `--fields` string
- `--limit` int
- `--page` int
- `--since` string
- `--until` string
- response: TOP-LEVEL array — pipe `--json | jq '.[]'` (NOT `.items[]`) — fields: acknowledgements (integer); active_alert_cnt (integer); alert_cnt (integer); alert_event_cnt (integer); assigned_to (object); assignments (integer); channel_id (integer); channel_name (string); closed_by (string); closer_id (integer); closer_name (string); created_at (string); creator_id (integer); creator_name (string); description (string); engaged_seconds (integer); escalations (integer); ever_muted (boolean); fields (object); frequency (string); hours (string); incident_id (string); interruptions (integer); labels (object); manual_escalations (integer); notifications (integer); owner_id (integer); owner_name (string); progress (string); reassignments (integer); responders (array<object>); seconds_to_ack (integer); seconds_to_close (integer); severity (string); snoozed_before (string); team_id (integer); team_name (string); timeout_escalations (integer); title (string)

### responder
Get responder insight
- `--aggregate-unit` string — Split the range into time buckets; omit for a single bucket covering the whole range. Requires a range of at least 24 hours, and 'day' allows at most 31 days. - 'day': calendar days in 'time_zone' (the first bucket runs from 'start_time' to the next midnight). - 'week': consecutive 7-day buckets starting at 'start_time' (not aligned to Monday). - 'month': calendar months in 'time_zone' (the first bucket runs from 'start_time' to the 1st of the next month). · enum: day | week | month
- `--asc` bool — Sort ascending when 'true', descending (default) otherwise. Used by the incident list and export; '/insight/alert/topk-by-label' has its own 'asc'.
- `--channel-ids` intSlice — Filter by channel IDs. At most 100 entries.
- `--description-html-to-text` bool — Strip HTML markup from the description column when exporting.
- `--end-time` string (required) — End time, Unix seconds. Must be greater than 'start_time'. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice — CSV column keys to include in the export, in the given order; unknown or duplicate keys are rejected. The valid key set differs per export endpoint — see each export operation's description. Only used by the export endpoints; at most 50 entries.
- `--incident-ids` stringSlice — Filter by incident IDs (24-character hex). Used only by the incident list and export. At most 100 entries.
- `--include-ever-muted` bool — Include incidents that have ever been muted. By default, they are excluded.
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool — Restrict results to the caller's teams (intersected with 'team_ids' when both are set). When that intersection is empty, or the caller belongs to no team, the result is empty.
- `--orderby` string — Sort field of the incident list; only 'created_at' (incident creation time, the default). Used by '/insight/incident/list' and '/insight/incident/export'. · enum: created_at
- `--query` string — Substring match on the incident title (SQL 'LIKE %query%').
- `--responder-ids` intSlice — Filter by responder member IDs. Used by '/insight/responder' (which responders to return) and the incident list/export (incidents any of them responded to); ignored by the account/team/channel and top-K endpoints. At most 100 entries.
- `--seconds-to-ack-from` int64 — Lower bound (inclusive) on time-to-acknowledge, in seconds. (min 0)
- `--seconds-to-ack-to` int64 — Upper bound (exclusive) on time-to-acknowledge, in seconds. Must be greater than 'seconds_to_ack_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--seconds-to-close-from` int64 — Lower bound (inclusive) on time-to-close, in seconds. (min 0)
- `--seconds-to-close-to` int64 — Upper bound (exclusive) on time-to-close, in seconds. Must be greater than 'seconds_to_close_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--severities` stringSlice — Filter by severity: 'Critical', 'Warning', 'Info', or 'Ok'. At most 3 entries. · enum: Critical | Warning | Info | Ok
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--split-hours` bool — When 'true', each bucket is further split into 'work', 'sleep' and 'off' hours, returned as separate rows with 'hours' set.
- `--start-time` string (required) — Start time, Unix seconds. Must be greater than 0. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice — Filter by team IDs. At most 100 entries.
- `--time-zone` string — IANA time zone (for example 'Asia/Shanghai' or 'UTC') used to cut 'aggregate_unit' buckets; abbreviations such as 'EST' and 'Etc/GMT±N' are rejected. Defaults to UTC. '/insight/incident/export' uses it to render times, falling back to the account time zone and then 'Asia/Shanghai'.
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (object); labels (object)
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: acknowledgement_pct (number); channel_id (integer); channel_name (string); hours (string); mean_seconds_to_ack (number); responder_id (integer); responder_name (string); team_id (integer); team_name (string); total_engaged_seconds (integer); total_incident_cnt (integer); total_incidents_acknowledged (integer); total_incidents_escalated (integer); total_incidents_manually_escalated (integer); total_incidents_reassigned (integer); total_incidents_timeout_escalated (integer); total_interruptions (integer); total_notifications (integer); total_seconds_to_ack (integer); ts (string)

### responder-export
Export responder insight
- `--aggregate-unit` string — Split the range into time buckets; omit for a single bucket covering the whole range. Requires a range of at least 24 hours, and 'day' allows at most 31 days. - 'day': calendar days in 'time_zone' (the first bucket runs from 'start_time' to the next midnight). - 'week': consecutive 7-day buckets starting at 'start_time' (not aligned to Monday). - 'month': calendar months in 'time_zone' (the first bucket runs from 'start_time' to the 1st of the next month). · enum: day | week | month
- `--asc` bool — Sort ascending when 'true', descending (default) otherwise. Used by the incident list and export; '/insight/alert/topk-by-label' has its own 'asc'.
- `--channel-ids` intSlice — Filter by channel IDs. At most 100 entries.
- `--description-html-to-text` bool — Strip HTML markup from the description column when exporting.
- `--end-time` string (required) — End time, Unix seconds. Must be greater than 'start_time'. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice — CSV column keys to include in the export, in the given order; unknown or duplicate keys are rejected. The valid key set differs per export endpoint — see each export operation's description. Only used by the export endpoints; at most 50 entries.
- `--incident-ids` stringSlice — Filter by incident IDs (24-character hex). Used only by the incident list and export. At most 100 entries.
- `--include-ever-muted` bool — Include incidents that have ever been muted. By default, they are excluded.
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool — Restrict results to the caller's teams (intersected with 'team_ids' when both are set). When that intersection is empty, or the caller belongs to no team, the result is empty.
- `--orderby` string — Sort field of the incident list; only 'created_at' (incident creation time, the default). Used by '/insight/incident/list' and '/insight/incident/export'. · enum: created_at
- `--query` string — Substring match on the incident title (SQL 'LIKE %query%').
- `--responder-ids` intSlice — Filter by responder member IDs. Used by '/insight/responder' (which responders to return) and the incident list/export (incidents any of them responded to); ignored by the account/team/channel and top-K endpoints. At most 100 entries.
- `--seconds-to-ack-from` int64 — Lower bound (inclusive) on time-to-acknowledge, in seconds. (min 0)
- `--seconds-to-ack-to` int64 — Upper bound (exclusive) on time-to-acknowledge, in seconds. Must be greater than 'seconds_to_ack_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--seconds-to-close-from` int64 — Lower bound (inclusive) on time-to-close, in seconds. (min 0)
- `--seconds-to-close-to` int64 — Upper bound (exclusive) on time-to-close, in seconds. Must be greater than 'seconds_to_close_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--severities` stringSlice — Filter by severity: 'Critical', 'Warning', 'Info', or 'Ok'. At most 3 entries. · enum: Critical | Warning | Info | Ok
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--split-hours` bool — When 'true', each bucket is further split into 'work', 'sleep' and 'off' hours, returned as separate rows with 'hours' set.
- `--start-time` string (required) — Start time, Unix seconds. Must be greater than 0. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice — Filter by team IDs. At most 100 entries.
- `--time-zone` string — IANA time zone (for example 'Asia/Shanghai' or 'UTC') used to cut 'aggregate_unit' buckets; abbreviations such as 'EST' and 'Etc/GMT±N' are rejected. Defaults to UTC. '/insight/incident/export' uses it to render times, falling back to the account time zone and then 'Asia/Shanghai'.
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (object); labels (object)

### team
Get team insight
- `--aggregate-unit` string — Split the range into time buckets; omit for a single bucket covering the whole range. Requires a range of at least 24 hours, and 'day' allows at most 31 days. - 'day': calendar days in 'time_zone' (the first bucket runs from 'start_time' to the next midnight). - 'week': consecutive 7-day buckets starting at 'start_time' (not aligned to Monday). - 'month': calendar months in 'time_zone' (the first bucket runs from 'start_time' to the 1st of the next month). · enum: day | week | month
- `--asc` bool — Sort ascending when 'true', descending (default) otherwise. Used by the incident list and export; '/insight/alert/topk-by-label' has its own 'asc'.
- `--channel-ids` intSlice — Filter by channel IDs. At most 100 entries.
- `--description-html-to-text` bool — Strip HTML markup from the description column when exporting.
- `--end-time` string (required) — End time, Unix seconds. Must be greater than 'start_time'. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice — CSV column keys to include in the export, in the given order; unknown or duplicate keys are rejected. The valid key set differs per export endpoint — see each export operation's description. Only used by the export endpoints; at most 50 entries.
- `--incident-ids` stringSlice — Filter by incident IDs (24-character hex). Used only by the incident list and export. At most 100 entries.
- `--include-ever-muted` bool — Include incidents that have ever been muted. By default, they are excluded.
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool — Restrict results to the caller's teams (intersected with 'team_ids' when both are set). When that intersection is empty, or the caller belongs to no team, the result is empty.
- `--orderby` string — Sort field of the incident list; only 'created_at' (incident creation time, the default). Used by '/insight/incident/list' and '/insight/incident/export'. · enum: created_at
- `--query` string — Substring match on the incident title (SQL 'LIKE %query%').
- `--responder-ids` intSlice — Filter by responder member IDs. Used by '/insight/responder' (which responders to return) and the incident list/export (incidents any of them responded to); ignored by the account/team/channel and top-K endpoints. At most 100 entries.
- `--seconds-to-ack-from` int64 — Lower bound (inclusive) on time-to-acknowledge, in seconds. (min 0)
- `--seconds-to-ack-to` int64 — Upper bound (exclusive) on time-to-acknowledge, in seconds. Must be greater than 'seconds_to_ack_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--seconds-to-close-from` int64 — Lower bound (inclusive) on time-to-close, in seconds. (min 0)
- `--seconds-to-close-to` int64 — Upper bound (exclusive) on time-to-close, in seconds. Must be greater than 'seconds_to_close_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--severities` stringSlice — Filter by severity: 'Critical', 'Warning', 'Info', or 'Ok'. At most 3 entries. · enum: Critical | Warning | Info | Ok
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--split-hours` bool — When 'true', each bucket is further split into 'work', 'sleep' and 'off' hours, returned as separate rows with 'hours' set.
- `--start-time` string (required) — Start time, Unix seconds. Must be greater than 0. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice — Filter by team IDs. At most 100 entries.
- `--time-zone` string — IANA time zone (for example 'Asia/Shanghai' or 'UTC') used to cut 'aggregate_unit' buckets; abbreviations such as 'EST' and 'Etc/GMT±N' are rejected. Defaults to UTC. '/insight/incident/export' uses it to render times, falling back to the account time zone and then 'Asia/Shanghai'.
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (object); labels (object)
- response: same shape as `account` above

### team-export
Export team insight
- `--aggregate-unit` string — Split the range into time buckets; omit for a single bucket covering the whole range. Requires a range of at least 24 hours, and 'day' allows at most 31 days. - 'day': calendar days in 'time_zone' (the first bucket runs from 'start_time' to the next midnight). - 'week': consecutive 7-day buckets starting at 'start_time' (not aligned to Monday). - 'month': calendar months in 'time_zone' (the first bucket runs from 'start_time' to the 1st of the next month). · enum: day | week | month
- `--asc` bool — Sort ascending when 'true', descending (default) otherwise. Used by the incident list and export; '/insight/alert/topk-by-label' has its own 'asc'.
- `--channel-ids` intSlice — Filter by channel IDs. At most 100 entries.
- `--description-html-to-text` bool — Strip HTML markup from the description column when exporting.
- `--end-time` string (required) — End time, Unix seconds. Must be greater than 'start_time'. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--export-fields` stringSlice — CSV column keys to include in the export, in the given order; unknown or duplicate keys are rejected. The valid key set differs per export endpoint — see each export operation's description. Only used by the export endpoints; at most 50 entries.
- `--incident-ids` stringSlice — Filter by incident IDs (24-character hex). Used only by the incident list and export. At most 100 entries.
- `--include-ever-muted` bool — Include incidents that have ever been muted. By default, they are excluded.
- `--integration-ids` intSlice — Keep only incidents holding an alert from any of these integrations. At most 100 entries, and every ID must be positive. The deprecated 'data_source_ids' is folded into this list.
- `--is-my-team` bool — Restrict results to the caller's teams (intersected with 'team_ids' when both are set). When that intersection is empty, or the caller belongs to no team, the result is empty.
- `--orderby` string — Sort field of the incident list; only 'created_at' (incident creation time, the default). Used by '/insight/incident/list' and '/insight/incident/export'. · enum: created_at
- `--query` string — Substring match on the incident title (SQL 'LIKE %query%').
- `--responder-ids` intSlice — Filter by responder member IDs. Used by '/insight/responder' (which responders to return) and the incident list/export (incidents any of them responded to); ignored by the account/team/channel and top-K endpoints. At most 100 entries.
- `--seconds-to-ack-from` int64 — Lower bound (inclusive) on time-to-acknowledge, in seconds. (min 0)
- `--seconds-to-ack-to` int64 — Upper bound (exclusive) on time-to-acknowledge, in seconds. Must be greater than 'seconds_to_ack_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--seconds-to-close-from` int64 — Lower bound (inclusive) on time-to-close, in seconds. (min 0)
- `--seconds-to-close-to` int64 — Upper bound (exclusive) on time-to-close, in seconds. Must be greater than 'seconds_to_close_from' when both are set: the incident list and export reject such a range with 'InvalidParameter', and other endpoints return an empty result. (min 0)
- `--severities` stringSlice — Filter by severity: 'Critical', 'Warning', 'Info', or 'Ok'. At most 3 entries. · enum: Critical | Warning | Info | Ok
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--split-hours` bool — When 'true', each bucket is further split into 'work', 'sleep' and 'off' hours, returned as separate rows with 'hours' set.
- `--start-time` string (required) — Start time, Unix seconds. Must be greater than 0. Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--team-ids` intSlice — Filter by team IDs. At most 100 entries.
- `--time-zone` string — IANA time zone (for example 'Asia/Shanghai' or 'UTC') used to cut 'aggregate_unit' buckets; abbreviations such as 'EST' and 'Etc/GMT±N' are rejected. Defaults to UTC. '/insight/incident/export' uses it to render times, falling back to the account time zone and then 'Asia/Shanghai'.
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): fields (object); labels (object)

### top-alerts
Query top alert sources by label
- `--channel-ids` int64Slice
- `--label` string
- `--limit` int
- `--since` string
- `--until` string
- response: TOP-LEVEL array — pipe `--json | jq '.[]'` (NOT `.items[]`) — fields: hours (string); label (string); total_alert_cnt (integer); total_alert_event_cnt (integer)

<!-- GENERATED:insight END -->

## Time window

Every `insight` command takes `--since` / `--until`: a duration before now (`30d`, `24h`), `now`, `+7d`, RFC3339, a date, or Unix seconds/ms. Never compute epoch seconds by hand.

| command | without `--since` |
|---|---|
| `top-alerts`, `incidents` | defaults `--since 7d` / `--until now` |
| all others (`account`, `alert-topk-by-label`, `channel`, `channel-export`, `incident-export`, `incident-list`, `responder`, `responder-export`, `team`, `team-export`) | the window is required; `--since` alone ends it now |

The others also keep `--start-time` / `--end-time` (same value forms). Setting a window end through both `--since`/`--until` and `--start-time`/`--end-time` or `--data` is an error, not a silent pick.

## Gotchas

- **`top-alerts --label`** only accepts `check` or `resource`. Any other value (e.g. `integration_name`) returns HTTP 400.
- **Export commands output raw CSV, not JSON.** Redirect to a file; dumping CSV into context burns tokens and is unreadable. No `--limit`/`--page` — exports emit the full filtered set.
- **`insight incidents` and `incident-list` are siblings**, not the same. `incidents` paginates and is token-light. `incident-list` adds `--severities`/`--responder-ids`/`--query`/cursor (`--search-after-ctx`), and is the filterable variant.
- **All `insight` commands hit the OLAP backend.** HTTP 500 means the backend is down — report it, do not retry.
- **Empty result is authoritative.** A zero-row response means no matching data for that scope/window — do not widen filters or re-query with shifted keywords.
- **A window-over-window claim (day-over-day, WoW) needs one call spanning every window compared.** A `--since 1d` call only proves that one range — reporting other days, or a delta against a prior period no call touched, is the SKILL.md "未查询" fabrication, not a finding. Use `--aggregate-unit day|week|month` on a `--since`/`--until` range wide enough to cover every window you're comparing — one call, bucketed, so every number is real.
- **`--aggregate-unit`** (on `account`, `alert-topk-by-label`, `channel`, `responder`, `team` and their exports) splits results into time buckets: `day` / `week` / `month`. When set, the window must span ≥24 h; `day` additionally caps the range at 31 days.
- **`top-alerts` and `alert-topk-by-label` return the same top-K breakdown** (`label`, `hours`, `total_alert_cnt`, `total_alert_event_cnt`) — `alert-topk-by-label` is the superset (adds `--team-ids`/`--channel-ids`/severity filters). Pick one; don't call both for the same question.
- **`responder` has no `--limit`/`--page`** — one call returns every responder's rollup for the account. For account-wide load analysis, use that single response; don't cap it and re-fetch for the rest.
- **Iterating on a `jq` filter? Save `--json` once, then re-run `jq` against the saved file.** Each `flashduty insight ...` invocation is a real backend query — re-running the whole command per filter tweak multiplies OLAP load for nothing and risks a timeout on a heavy window.

## Worked example — identify noisiest check sources

```bash
# Top-20 noisiest check sources in the past 7 days, sorted by raw event count
flashduty insight alert-topk-by-label \
  --label check \
  --k 20 \
  --orderby total_alert_event_cnt \
  --since 7d \
  --output-format toon
# → returns label, total_alert_cnt, total_alert_event_cnt per check
# Drill into a specific team: add --team-ids <id>
```
