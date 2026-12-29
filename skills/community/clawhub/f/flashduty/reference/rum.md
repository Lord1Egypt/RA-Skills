# flashduty rum — command card

Prereq: `SKILL.md` read. Read verbs are free. `application-create` / `application-update` / `application-delete` / `issue-update` / `issue-note-create` / `issue-note-delete` mutate state — confirm before running. `application-delete` and `issue-note-delete` are **irreversible**.

## Route here when

"前端监控 / RUM / web应用 / iOS应用 / Android应用 / 前端报错 / JS报错 / 崩溃 / crash / error tracking / RUM application / real user monitoring" → **rum**, NOT `monit` (server-side rules), NOT `channel`, NOT `team`. You need two distinct IDs: **`application_id` (string)** from `application-list`, and **`issue_id` (string)** from `issue-list` — they are NOT interchangeable.

## Intent → verb

| want | verb |
|---|---|
| find a RUM app by name / list all | `application-list` |
| config detail for one app | `application-info` |
| config detail for several apps at once | `application-infos` |
| **create** a new RUM app | `application-create` |
| edit app name / privacy / tracing / alerting | `application-update` |
| delete an app | `application-delete` |
| list front-end error issues (with time window) | `issue-list` |
| full detail of one error issue | `issue-info` |
| mark issue resolved / label cause / set or clear assignee | `issue-update` (`--assignee-id 0` clears; omit to leave unchanged) |
| add a note / comment on how an issue is being handled | `issue-note-create` |
| read an issue's notes (newest 200) | `issue-note-list` |
| delete a note (only its author can) | `issue-note-delete` (needs `--issue-id` and `--note-id`) |
| run raw SQL-style queries over RUM data | `data-query` |
| top values for one facet field, by occurrence count | `facet-count` |
| browse facet-enabled RUM fields | `field-list --is-facet true` |
| browse all RUM field definitions | `field-list` |
| send a test alert to an app's webhook | `application-webhook-test` |
| session replay metadata (app/device/views for a session) | `session-replay-metadata` |
| page through a session's replay segments | `session-replay-segments` |

## Hot flow — triage front-end errors

```bash
# 1. find the app (application_id is a string)
flashduty rum application-list --query "checkout" --output-format toon

# 2. list open errors in the last 7 days (--since alone ends the window now)
flashduty rum issue-list \
  --application-ids <application_id> \
  --since 7d \
  --statuses for_review --orderby error_count \
  --output-format toon

# 3. get full detail of the top issue
flashduty rum issue-info <issue_id> --output-format toon

# 4. record what you found (1–2,000 characters)
flashduty rum issue-note-create <issue_id> --content "Null discount object on the checkout screen; fixed in 3.2.1"

# 5. mark resolved after fix is confirmed
flashduty rum issue-update <issue_id> --status resolved --suspected-cause code.exception
```

## Hot flow — create a new RUM application

```bash
# team-id is POSITIONAL (use: "application-create <team-id>"); other fields are flags
flashduty rum application-create <team_id> \
  --application-name "Checkout Web" \
  --type browser
# → returns application_id + client_token for SDK init
```

<!-- GENERATED:rum START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### application-create <team-id>
Create application
- `--application-name` string (required) — Application name. 1–40 characters. (1-40 chars)
- `--is-private` bool — If 'true', only the account owner, account admins, the creator and members of the owning team can see or edit the application. Default 'false'.
- `--no-geo` bool — If 'true', geographic location is not inferred from the client IP. Default 'false'.
- `--no-ip` bool — If 'true', client IP addresses are not collected. Default 'false'.
- `<team-id>` (positional, required) int64 — Owning team ID. Get team IDs via 'POST /team/list'. (min 1)
- `--type` string (required) — Platform identifier: | Value | Meaning | |---|---| | 'browser' | Web browser application (JavaScript SDK) | | 'ios' | Apple iOS application | | 'android' | Android application | | 'react-native' | React Native application | | 'flutter' | Flutter application | | 'kotlin-multiplatform' | Kotlin Multiplatform application | | 'roku' | Roku channel application | | 'unity' | Unity application | | 'miniprogram' | WeChat mini program | | 'harmony' | HarmonyOS application | | 'electron' | Electron desktop application | · enum: browser | ios | android | react-native | flutter | kotlin-multiplatform | roku | unity | miniprogram | harmony | electron
- body-only (`--data`): alerting (object); links (object); repositories (array<object>); tracing (object)
- response: single object (`data` unwrapped to the top level) — fields: application_id (string); application_name (string); client_token (string)

### application-delete <application-id>
Delete application
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.

### application-info <application-id>
Get application detail
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- response: single object (`data` unwrapped to the top level) — fields: account_id (integer); active_devices_enabled (boolean); alerting (object); application_id (string); application_name (string); client_token (string); created_at (string); created_by (integer); is_private (boolean); links (object); no_geo (boolean); no_ip (boolean); repositories (array<object>); session_summary_enabled (boolean); status (string); team_id (integer); tracing (object); type (string); updated_at (string); updated_by (integer)

### application-infos <application-id> [<id2>...]
Batch get applications
- `<application-ids>` (positional, required) stringSlice — Up to 200 application IDs. Duplicates are collapsed, and unknown or deleted IDs are skipped. Get IDs via 'POST /rum/application/list'.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: account_id (integer); active_devices_enabled (boolean); alerting (object); application_id (string); application_name (string); client_token (string); created_at (string); created_by (integer); is_private (boolean); links (object); no_geo (boolean); no_ip (boolean); repositories (array<object>); session_summary_enabled (boolean); status (string); team_id (integer); tracing (object); type (string); updated_at (string); updated_by (integer)

### application-list
List applications
- `--asc` bool — Sort ascending if 'true'; default 'false' (descending).
- `--is-my-starred` bool — When true, return only applications the caller starred. Cannot be combined with 'is_my_team: true'.
- `--is-my-team` bool — If 'true', return only applications owned by teams the caller belongs to. When the caller belongs to no team, the list is empty.
- `--limit` int64 — Page size. Range: 1–100. Default: 20. (1-100)
- `--orderby` string — Sort field: 'created_at' (creation time) or 'updated_at' (last update time); defaults to 'updated_at' when omitted. · enum: created_at | updated_at
- `--page` int64 — Page number, starting at 1. Defaults to 1; at most 100000 (page × limit is bounded to avoid int overflow). (1-100000)
- `--query` string — Substring match on the application name (SQL 'LIKE', so '%' and '_' act as wildcards).
- `--search-after-ctx` string
- `--team-id` int64 — Filter by team ID. Get team IDs via 'POST /team/list'.
- response: `{items: [...], has_next_page, total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: account_id (integer); active_devices_enabled (boolean); alerting (object); application_id (string); application_name (string); client_token (string); created_at (string); created_by (integer); is_private (boolean); links (object); no_geo (boolean); no_ip (boolean); repositories (array<object>); session_summary_enabled (boolean); status (string); team_id (integer); tracing (object); type (string); updated_at (string); updated_by (integer)

### application-remote-config-get <application-id>
Get remote config detail
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- response: single object (`data` unwrapped to the top level) — fields: config (any); updated_at (string); version (integer)

### application-remote-config-history-list <application-id>
List remote config history
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--asc` bool — Ascending order. Default: false (descending).
- `--limit` int64 — Page size. '0' or a negative value means 20; values above 100 are treated as 100.
- `--orderby` string — Sort field: - 'updated_at': publish time (default). - 'version': version number. Any other value falls back to 'updated_at'. · enum: updated_at | version
- `--page` int64 — Zero-based page index; offset is p multiplied by limit. (0-100000)
- `--search-after-ctx` string
- response: `{items: [...], has_next_page, total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: config (object); content_hash (string); equivalent_to (integer); reason (string); updated_at (string); updated_by (integer); updated_by_name (string); version (integer)

### application-remote-config-history-revert <application-id>
Revert remote config
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--reason` string — Optional free-text note (not an enum), at most 255 characters, stored verbatim and returned as 'reason' by 'POST /rum/application/remote-config/history/list'. The server does not fill it in when omitted. (≤255 chars)
- `--version` int64 (required) — Version to restore. Must be one of the retained versions listed by 'POST /rum/application/remote-config/history/list'. (min 1)
- response: single object (`data` unwrapped to the top level) — fields: version (integer)

### application-remote-config-preview <application-id>
Preview remote config
- `--app-version` string — App version the simulated client reports, compared exactly with rules' 'match.app_version' (no range or prefix matching). Omitted = not reported.
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--env` string — Environment the simulated client reports, compared exactly with rules' 'match.env'. Omitted = not reported, so rules that test 'env' cannot match.
- `--sdk` string — SDK identifier the simulated client reports, e.g. 'web@2.4.1', compared exactly with rules' 'match.sdk'. Omitted = not reported.
- body-only (`--data`): config (object)
- response: single object (`data` unwrapped to the top level) — fields: hit_rule_index (integer); values (object)

### application-remote-config-update <application-id>
Update remote config
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--reason` string — Optional free-text note (not an enum) on why this version was published, at most 255 characters; stored verbatim and returned as 'reason' by 'POST /rum/application/remote-config/history/list'. (≤255 chars)
- body-only (`--data`): config (object) (required)
- response: same shape as `application-remote-config-history-revert <application-id>` above

### application-update <application-id>
Update application
- `<application-id>` (positional, required) string — Application ID to update. Get application IDs via 'POST /rum/application/list'.
- `--application-name` string — New application name, 1–40 characters. Omit to leave unchanged. (1-40 chars)
- `--is-private` bool — 'true' limits access to the account owner, account admins, the creator and members of the owning team; 'false' makes the application visible to everyone in the account. Omit to leave unchanged.
- `--no-geo` bool — When 'true', stop inferring geographic location from IP; when 'false', resume inferring it. Omit to leave unchanged.
- `--no-ip` bool — When 'true', stop collecting user IP addresses; when 'false', resume collecting them. Omit to leave unchanged.
- `--team-id` int64 — New owning team ID. Get team IDs via 'POST /team/list'. Omit to leave unchanged. Moving the application to another team changes who can edit it.
- `--type` string — Application type. Omit to leave unchanged. Platform identifier: | Value | Meaning | |---|---| | 'browser' | Web browser application (JavaScript SDK) | | 'ios' | Apple iOS application | | 'android' | Android application | | 'react-native' | React Native application | | 'flutter' | Flutter application | | 'kotlin-multiplatform' | Kotlin Multiplatform application | | 'roku' | Roku channel application | | 'unity' | Unity application | | 'miniprogram' | WeChat mini program | | 'harmony' | HarmonyOS application | | 'electron' | Electron desktop application | · enum: browser | ios | android | react-native | flutter | kotlin-multiplatform | roku | unity | miniprogram | harmony | electron
- body-only (`--data`): alerting (object); links (object); repositories (array<object>); tracing (object)

### application-webhook-test <application-id>
Test application webhook
- `<application-id>` (positional, required) string — RUM application whose name is put in the sample event's 'labels.application_name'. The caller must be able to edit it. Get application IDs via 'POST /rum/application/list'.
- `--webhook-url` string (required) — Webhook URL to receive the sample alert event; must use 'http' or 'https'. Not saved: use 'POST /rum/application/update' with 'alerting.webhook_url' to store it.
- response: single object (`data` unwrapped to the top level) — fields: message (string); ok (boolean); status_code (integer)

### behavior-event-create <application-id>
Create a behavior event
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--description` string — Free-text description, at most 512 bytes. (≤512 chars)
- `--name` string (required) — Event name, unique per application. 1-128 characters. (1-128 chars)
- body-only (`--data`): rules (array<object>) (required)
- response: single object (`data` unwrapped to the top level) — fields: created_at (string); created_by (integer); description (string); event_id (string); name (string); rules (array<object>); status (string); updated_at (string); updated_by (integer); version (integer)

### behavior-event-delete
Delete a behavior event
- `--application-id` string (required) — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--event-id` string (required) — Behavior event ID (a short UUID assigned at creation).

### behavior-event-hide
Hide a behavior event
- `--application-id` string (required) — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--event-id` string (required) — Behavior event ID (a short UUID assigned at creation).

### behavior-event-history
List behavior event history
- `--application-id` string (required) — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--event-id` string (required) — Behavior event ID (a short UUID assigned at creation).
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: name (string); rules (array<object>); updated_at (string); updated_by (integer); version (integer)

### behavior-event-info
Get behavior event detail
- `--application-id` string (required) — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--event-id` string (required) — Behavior event ID (a short UUID assigned at creation).
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: single object (`data` unwrapped to the top level) — fields: daily (array<object>); event (object); funnels (array<object>)

### behavior-event-list <application-id>
List behavior events
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: created_at (string); created_by (integer); description (string); event_id (string); funnels (array<object>); hits (integer); name (string); prev_hits (integer); rules (array<object>); status (string); updated_at (string); updated_by (integer); version (integer); visitors (integer)

### behavior-event-preview <application-id>
Preview behavior event rules
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--except-event-id` string — Event to leave out of the overlap list, typically the one being edited.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): rules (array<object>) (required)
- response: single object (`data` unwrapped to the top level) — fields: daily (array<object>); hits (integer); matches (array<object>); overlaps (array<object>); page_clicks (integer); rage_clicks (integer); visitors (integer)

### behavior-event-raw-clicks <application-id>
List raw captured clicks
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--limit` int64 — Maximum groups to return. 1-200, default 100. (1-200)
- `--only-unclassified` bool — When 'true', return only groups no saved event matches yet.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], sample_rate}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: clicks (integer); error_clicks (integer); event_id (string); event_name (string); frustrated (integer); name (string); page (string); selector_count (integer); selectors (array<string>); visitors (integer)

### behavior-event-unhide
Unhide a behavior event
- `--application-id` string (required) — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--event-id` string (required) — Behavior event ID (a short UUID assigned at creation).

### behavior-event-update
Update a behavior event
- `--application-id` string (required) — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--description` string — New description. Omit to keep the current one; a description-only edit does not bump 'version'. (≤512 chars)
- `--event-id` string (required) — Behavior event ID (a short UUID assigned at creation).
- `--name` string — New name. Omit to keep the current one; a name or rule change bumps 'version'. (1-128 chars)
- body-only (`--data`): rules (array<object>)
- response: same shape as `behavior-event-create <application-id>` above

### dashboard-create
Create dashboard
- `--application-id` string (required) — Application the dashboard belongs to. Every query in 'definition' must read this same application. 1 to 64 bytes.
- `--dashboard-id` string (required) — Dashboard ID to create, a canonical UUIDv7.
- `--schema-version` string (required) — Wire schema of the definition. Must be 'dashboard.v1'. · enum: dashboard.v1
- body-only (`--data`): definition (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: application_id (string); created_at (string); created_by (object); dashboard_id (string); definition (object); revision (integer); schema_version (string); updated_at (string); updated_by (object)

### dashboard-delete <dashboard-id>
Delete dashboard
- `<dashboard-id>` (positional, required) string — Dashboard ID, a canonical UUIDv7.
- `--expected-revision` int64 (required) — Revision the caller last read. Must be at least 1. (min 1)
- response: single object (`data` unwrapped to the top level) — fields: dashboard_id (string); revision (integer)

### dashboard-get <dashboard-id>
Get dashboard detail
- `<dashboard-id>` (positional, required) string — Dashboard ID, a canonical UUIDv7.
- response: same shape as `dashboard-create` above

### dashboard-list
List dashboards
- `--application-id` string — Keep only the dashboards of this application. Omit to list the dashboards of every application.
- `--limit` int64 — Page size, 1–100. Defaults to 20. (1-100)
- `--page` int64 — Page number, 1-based. Defaults to 1. (min 1)
- `--query` string — Search text, at most 128 characters. Split on spaces; each word must appear in the title or the description.
- `--search-after-ctx` string
- body-only (`--data`): sort (array<object>)
- response: `{items: [...], total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: application_id (string); dashboard_id (string); description (string); revision (integer); title (string); updated_at (string); updated_by (object)

### dashboard-restore <dashboard-id>
Restore dashboard
- `<dashboard-id>` (positional, required) string — Dashboard ID, a canonical UUIDv7.
- `--expected-revision` int64 (required) — Revision the caller last read. Must be at least 1. (min 1)
- response: same shape as `dashboard-create` above

### dashboard-revisions-get <dashboard-id>
Get dashboard revision
- `<dashboard-id>` (positional, required) string — Dashboard ID, a canonical UUIDv7.
- `--revision` int64 (required) — Revision number to read. Must be at least 1. (min 1)
- response: single object (`data` unwrapped to the top level) — fields: actor (object); created_at (string); dashboard_id (string); definition (object); message (string); revision (integer); schema_version (string)

### dashboard-revisions-list <dashboard-id>
List dashboard revisions
- `<dashboard-id>` (positional, required) string — Dashboard ID, a canonical UUIDv7.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: actor (object); created_at (string); dashboard_id (string); message (string); revision (integer)

### dashboard-trash-list
List deleted dashboards
- `--limit` int64 — Page size, 1–100. Defaults to 20. (1-100)
- `--page` int64 — Page number, 1-based. Defaults to 1. (min 1)
- `--search-after-ctx` string
- body-only (`--data`): sort (array<object>)
- response: `{items: [...], total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: dashboard_id (string); deleted_at (string); deleted_by (object); description (string); revision (integer); title (string)

### dashboard-update <dashboard-id>
Update dashboard
- `<dashboard-id>` (positional, required) string — Dashboard ID, a canonical UUIDv7.
- `--expected-revision` int64 (required) — Revision the caller last read. Must be at least 1. (min 1)
- `--message` string — Optional change message stored with the revision, at most 1024 characters. (≤1024 chars)
- `--schema-version` string (required) — Wire schema of the definition. Must be 'dashboard.v1'. · enum: dashboard.v1
- body-only (`--data`): definition (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: changed (boolean); resource (object)

### data-query
Query RUM data
- `--end-time` int64 (required) — End of the query window, Unix epoch milliseconds. Maximum 31-day span.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 (required) — Start of the query window, Unix epoch milliseconds.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): queries (array<object>) (required)

### error-ingestion-rules-create <application-id>
Create an error ingestion rule
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--description` string — Rule description, up to 512 characters. Defaults to an empty string. (≤512 chars)
- `--rule-name` string (required) — Rule name, 1-128 characters. (1-128 chars)
- body-only (`--data`): filters (array<array<object>>) (required)
- response: single object (`data` unwrapped to the top level) — fields: rule_id (string); rule_name (string)

### error-ingestion-rules-delete
Delete an error ingestion rule
- `--application-id` string (required) — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--rule-id` string (required) — Rule ID. Get rule IDs via 'POST /rum/error-ingestion/rules/list'.

### error-ingestion-rules-disable
Disable an error ingestion rule
- `--application-id` string (required) — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--rule-id` string (required) — Rule ID. Get rule IDs via 'POST /rum/error-ingestion/rules/list'.

### error-ingestion-rules-enable
Enable an error ingestion rule
- `--application-id` string (required) — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--rule-id` string (required) — Rule ID. Get rule IDs via 'POST /rum/error-ingestion/rules/list'.

### error-ingestion-rules-history-list <application-id>
List error ingestion rule history
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--asc` bool — 'true' sorts ascending; 'false' (default) sorts descending, newest first.
- `--limit` int64 — Page size. Default 20; values above 100 are clamped to 100, and values of 0 or below fall back to 20.
- `--orderby` string — Sort column: - 'updated_at': time of the change that created the version (default). - 'version': version number. Any other value falls back to 'updated_at'. · enum: updated_at | version
- `--page` int64 — Zero-based page number. Default 0. (min 0)
- `--search-after-ctx` string
- response: `{items: [...], has_next_page, total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: rules (array<object>); updated_at (string); updated_by (integer); updated_by_name (string); version (integer)

### error-ingestion-rules-history-revert <application-id>
Revert error ingestion rules to a history version
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--version` int64 (required) — History version number to revert to. Get versions via 'POST /rum/error-ingestion/rules/history/list'. (min 1)

### error-ingestion-rules-list <application-id>
List error ingestion rules
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: created_at (string); description (string); filters (array<array<object>>); rule_id (string); rule_name (string); status (string); updated_at (string)

### error-ingestion-rules-update
Update an error ingestion rule
- `--application-id` string (required) — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--description` string — New rule description, up to 512 characters. Omit to leave unchanged. (≤512 chars)
- `--rule-id` string (required) — Rule ID to update. Get rule IDs via 'POST /rum/error-ingestion/rules/list'.
- `--rule-name` string — New rule name, 1-128 characters. Omit to leave unchanged. (1-128 chars)
- body-only (`--data`): filters (array<array<object>>)

### facet-count
Count facet value distribution
- `--dql` string — RUM DQL filter expression applied before counting. Fields in it are validated against the 'scope'. A value list in a filter ('field:(a OR b ...)') may hold at most 100 values.
- `--end-time` int64 (required) — End of the time range, Unix epoch milliseconds. Maximum 31-day span.
- `--facet-key` string (required) — Field key whose value distribution to count, such as 'error_type'. Must be a facet field of the given 'scope' with 'show_type: list' and a non-array 'value_type'. List candidates with 'POST /rum/field/list'.
- `--kind` string — Symbol kind, used only when 'scope' is 'sourcemap' and only meaningful for 'android'/'harmony': 'mapping' (default) selects ProGuard/R8 mappings or ArkTS sourcemaps, 'native' selects native .so symbols. · enum: mapping | native
- `--limit` int64 — Maximum number of top values to return. Default 100, maximum 100. (max 100)
- `--scope` string (required) — RUM data scope to query. One of: | Value | Meaning | |---|---| | 'session' | User sessions | | 'view' | Page views | | 'action' | User actions | | 'error' | Error events | | 'resource' | Resource loads | | 'long_task' | Long tasks | | 'vital' | Performance vitals (Web Vitals, etc.) | | 'issue' | Aggregated error-tracking issues | | 'sourcemap' | Sourcemap / symbol files | · enum: session | view | action | error | resource | long_task | vital | issue | sourcemap
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--sql` string — Bare SQL 'WHERE' condition (without the 'WHERE' keyword) for extra filtering, such as 'env = 'prod''. A second statement, a subquery or a 'UNION' is rejected; a value that merely contains the word 'select' is plain text. A value list in a filter ('field IN (...)') may hold at most 100 values.
- `--start-time` int64 (required) — Start of the time range, Unix epoch milliseconds.
- `--type` string — Symbol-store platform, used only when 'scope' is 'sourcemap'. Defaults to 'browser' when omitted; 'web' and 'javascript' are accepted aliases of 'browser'. | Value | Store queried | |---|---| | 'browser' / 'web' / 'javascript' | JavaScript sourcemaps (excluding HarmonyOS ArkTS and React Native rows) | | 'android' | Android ProGuard/R8 mappings; with 'kind=native', Android NDK .so symbols | | 'ios' | iOS dSYM symbols | | 'miniprogram' | WeChat mini program sourcemaps | | 'harmony' | HarmonyOS ArkTS sourcemaps; with 'kind=native', HarmonyOS .so symbols | | 'flutter' | Flutter Dart AOT symbols | | 'electron' | Electron Breakpad symbols | | 'react-native' | React Native JS sourcemaps | · enum: browser | web | javascript | android | ios | miniprogram | harmony | flutter | electron | react-native
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): facet_value (any)
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: count (integer); facet_value (any)

### field-list
List RUM fields
- `--is-facet` bool — When omitted or 'null', return all fields. When 'true', return only facet-enabled fields. When 'false', return only fields that are not facet-enabled.
- `--scopes` stringSlice — Filter by RUM data scopes; unknown values are rejected with a parameter error. Omit to list fields of all scopes. | Value | Meaning | |---|---| | 'session' | User sessions | | 'view' | Page views | | 'action' | User actions | | 'error' | Error events | | 'resource' | Resource loads | | 'long_task' | Long tasks | | 'vital' | Performance vitals (Web Vitals, etc.) | | 'issue' | Aggregated error-tracking issues | | 'sourcemap' | Sourcemap / symbol files | · enum: session | view | action | error | resource | long_task | vital | issue | sourcemap
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: account_id (integer); description (string); edit_able (boolean); enum_values (array<any>); field_key (string); field_name (string); group (string); high_cardinality (boolean); is_facet (boolean); queryable (boolean); scopes (array<string>); show_type (string); status (string); unit_family (string); unit_name (string); value_type (string)

### funnel-breakdown <application-id>
Break down funnel by dimension
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--field` string (required) — Dimension to split by. Unsupported values return 'InvalidParameter'. Dimension to split by: 'env', 'version', 'device_type', 'browser_name', 'os_name' or 'geo_country' — the columns shared by the views and actions tables. · enum: env | version | device_type | browser_name | os_name | geo_country
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): definition (object) (required)
- response: `{items: [...], field, others}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: completed (integer); conversion (number); entered (integer); steps (array<integer>); value (string); completed (integer); conversion (number); entered (integer); steps (array<integer>); value (string)

### funnel-create <application-id>
Create a funnel
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--group` string — Optional group name used to file the funnel in the list, up to 64 characters after trimming. Empty files it without a group.
- `--name` string (required) — Funnel name. 1-128 characters. (1-128 chars)
- body-only (`--data`): definition (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: created_at (string); created_by (integer); definition (object); funnel_id (string); group (string); name (string); updated_at (string); updated_by (integer)

### funnel-delete
Delete a funnel
- `--application-id` string (required) — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--funnel-id` string (required) — Funnel ID (a short UUID assigned at creation).

### funnel-drivers <application-id>
Explain a step's drop-off
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--compare` string — Split the funnel by this dimension before explaining the drop: 'env', 'version', 'device_type', 'browser_name', 'os_name' or 'geo_country'. Omit for the overall funnel. · enum: env | version | device_type | browser_name | os_name | geo_country
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--from-step` int64 (required) — Step the drill-down starts from, 1-based. It must be a step with a following one. (min 1)
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): definition (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: converted (integer); exit_clicks (array<object>); exit_no_click (integer); factors (array<object>); factors_skipped (string); flow (array<object>); from_step (integer); next_pages (array<object>); reached (integer); sessions (array<object>)

### funnel-info
Get funnel detail
- `--application-id` string (required) — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--funnel-id` string (required) — Funnel ID (a short UUID assigned at creation).
- response: same shape as `funnel-create <application-id>` above

### funnel-list <application-id>
List funnels
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: created_at (string); created_by (integer); definition (object); funnel_id (string); group (string); name (string); updated_at (string); updated_by (integer)

### funnel-paths <application-id>
Query the page path flow
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--depth` int64 — How many distinct pages to follow. 2-5, default 3. (2-5)
- `--direction` string (required) — Direction along the session: 'after' follows the pages viewed after the start, 'before' the pages viewed before it. · enum: after | before
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start` string — Page path group to follow. Omit to follow the session's entry; 'direction=before' requires it.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): filters (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: flow (array<object>); names (object); sample_rate (number); sessions (integer)

### funnel-paths-sessions <application-id>
List sessions of a path flow node
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--depth` int64 — Depth the flow was queried with. 2-5, default 3. (2-5)
- `--direction` string (required) — Direction along the session: 'after' follows the pages viewed after the start, 'before' the pages viewed before it. · enum: after | before
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--from` string — Page path group at the previous level, to pick one band of the flow. Not checked at level 1; an empty string is a real value (the session's entry, or that it left).
- `--level` int64 (required) — Level of the flow the sessions come from; 0 is the start page itself, whose sessions all reached it. (min 0)
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start` string — Page path group the flow was built from. Omit to follow the session's entry.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--to` string — Page path group at 'level'. Omit to describe the node whatever the session came from; an empty string is a real value.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): filters (array<object>)
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: application_id (string); browser (string); device_type (string); duration_ms (integer); error_count (integer); has_replay (boolean); more_after (boolean); more_before (boolean); os (string); path (array<string>); session_id (string); start_index (integer); time (string); user (string); usr_id (string); version (string); view_count (integer)

### funnel-query <application-id>
Run a funnel query
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--compare` string — Split the funnel by this dimension and return its two most frequent values. Omit for the overall funnel only. Dimension to split by: 'env', 'version', 'device_type', 'browser_name', 'os_name' or 'geo_country' — the columns shared by the views and actions tables. · enum: env | version | device_type | browser_name | os_name | geo_country
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): definition (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: groups (array<object>); result (object)

### funnel-suggest <application-id>
Suggest funnel starting paths
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: pages (array<string>); sessions (integer)

### funnel-trend <application-id>
Get daily funnel conversion
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): definition (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: days (array<object>); versions (array<object>)

### funnel-update
Update a funnel
- `--application-id` string (required) — RUM application ID. The caller needs read access to it; for write operations, manage access.
- `--funnel-id` string (required) — Funnel to update. Required by the handler; the call fails with 'InvalidParameter' when it is missing.
- `--group` string — Optional group name used to file the funnel in the list, up to 64 characters after trimming. Empty files it without a group.
- `--name` string (required) — New funnel name. 1-128 characters. (1-128 chars)
- body-only (`--data`): definition (object) (required)
- response: same shape as `funnel-create <application-id>` above

### heatmap-background <application-id>
Get the heatmap background frame
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--max-width` int64 — Exclusive upper bound on the viewport width: views narrower than 'max_width' are included. 0 or omitted means no upper bound; it must be greater than 'min_width' when both are set. (min 0)
- `--min-width` int64 — Smallest viewport width in CSS pixels to include. 0 or omitted means no lower bound. (min 0)
- `--page` string (required) — Page path group the heatmap is about, e.g. '/checkout'. Required.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): cohort (object)
- response: single object (`data` unwrapped to the top level) — fields: background (object)

### heatmap-click-points <application-id>
List heatmap click points
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--max-width` int64 — Exclusive upper bound on the viewport width: views narrower than 'max_width' are included. 0 or omitted means no upper bound; it must be greater than 'min_width' when both are set. (min 0)
- `--min-width` int64 — Smallest viewport width in CSS pixels to include. 0 or omitted means no lower bound. (min 0)
- `--page` string (required) — Page path group the heatmap is about, e.g. '/checkout'. Required.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): cohort (object)
- response: single object (`data` unwrapped to the top level) — fields: clicks_without_xy (integer); points (array<object>); positions_since (string); truncated (boolean)

### heatmap-elements <application-id>
Rank heatmap elements
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--max-width` int64 — Exclusive upper bound on the viewport width: views narrower than 'max_width' are included. 0 or omitted means no upper bound; it must be greater than 'min_width' when both are set. (min 0)
- `--min-width` int64 — Smallest viewport width in CSS pixels to include. 0 or omitted means no lower bound. (min 0)
- `--page` string (required) — Page path group the heatmap is about, e.g. '/checkout'. Required.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): cohort (object)
- response: single object (`data` unwrapped to the top level) — fields: elements (array<object>); page_units (integer); total_clicks (integer)

### heatmap-pages <application-id>
List heatmap pages
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: clicks (integer); name (string); page (string); views (integer)

### heatmap-scroll-map <application-id>
Get the scroll map
- `<application-id>` (positional, required) string — RUM application ID. The caller needs read access to it.
- `--end-time` int64 — End of the window, Unix timestamp in milliseconds. Defaults to now when omitted.
- `--max-width` int64 — Exclusive upper bound on the viewport width: views narrower than 'max_width' are included. 0 or omitted means no upper bound; it must be greater than 'min_width' when both are set. (min 0)
- `--min-width` int64 — Smallest viewport width in CSS pixels to include. 0 or omitted means no lower bound. (min 0)
- `--page` string (required) — Page path group the heatmap is about, e.g. '/checkout'. Required.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 — Start of the window, Unix timestamp in milliseconds. Omit both bounds to use the last 7 days; a range wider than 14 days is rejected.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- body-only (`--data`): cohort (object)
- response: single object (`data` unwrapped to the top level) — fields: all_views (integer); avg_fold_px (integer); avg_page_height_px (integer); bands (array<object>); views (integer)

### issue-export
Export issues as CSV
- `--application-ids` stringSlice — Filter by application IDs. Get IDs via 'POST /rum/application/list'.
- `--asc` bool — Sort ascending when 'true'; descending by default.
- `--assignee-ids` intSlice — Filter by assignee Person IDs. Include '0' to also match issues nobody handles.
- `--by-intersection` bool — When 'true', match by time-range overlap: export issues still active within the window ('last_seen_timestamp' >= 'start_time') even if created before it. Default 'false' exports only issues created inside the window.
- `--console-origin` string — Console origin used to build the 'issue_url' column, e.g. 'https://console.flashduty.com'; a trailing '/' is trimmed. The service cannot infer it. When omitted, 'issue_url' holds only the path '/rum/error-tracking/issue/<issue_id>'.
- `--dql` string — DQL query for advanced filtering. Field names must be fields of the 'issue' scope (see 'POST /rum/field/list' with 'scopes: ["issue"]'); a bare full-text term searches the error message. Cannot be used with 'sql'. A value list in a filter ('field:(a OR b ...)') may hold at most 100 values.
- `--end-time` int64 (required) — End of the time range, Unix epoch milliseconds. Must be greater than 'start_time'; maximum range: 183 days.
- `--error-required` bool — If 'true', only export issues with at least one associated error event.
- `--export-fields` stringSlice — CSV columns to export, in the order they appear. Unknown keys are rejected with a parameter error and duplicates are dropped. Empty or omitted: every column below except the 'sample_first_*' group. | Value | Column content | |---|---| | 'issue_id' | Issue ID | | 'issue_url' | Console URL of the issue detail page (built from 'console_origin') | | 'application_name' | Owning application name | | 'service' | Service name | | 'error_type' | Error type | | 'error_message' | Error message | | 'status' | Triage status | | 'severity' | Severity | | 'is_crash' | Whether the error caused a crash | | 'error_count' | Error occurrence count | | 'session_count' | Affected session count | | 'first_seen_at' | First occurrence time (rendered in 'time_zone') | | 'first_seen_version' | Application version at first occurrence | | 'last_seen_at' | Most recent occurrence time (rendered in 'time_zone') | | 'last_seen_version' | Application version at the most recent occurrence | | 'versions' | All affected versions | | 'suspected_cause' | Suspected cause category | | 'resolved_at' | Resolution time (rendered in 'time_zone'); empty while unresolved | | 'sample_time' | Latest error event in the time window: time of the event (rendered in 'time_zone') | | 'sample_version' | Latest error event in the time window: application version | | 'sample_view' | Latest error event in the time window: view name, or the view URL when the name is empty | | 'sample_session_id' | Latest error event in the time window: session ID | | 'sample_device' | Latest error event in the time window: device brand and model | | 'sample_os' | Latest error event in the time window: OS name and version | | 'sample_browser' | Latest error event in the time window: browser name and version | | 'sample_stack' | Latest error event in the time window: error stack, truncated to the first 20 lines | | 'sample_first_time' | Earliest error event in the time window: time of the event (rendered in 'time_zone') | | 'sample_first_version' | Earliest error event in the time window: application version | | 'sample_first_view' | Earliest error event in the time window: view name, or the view URL when the name is empty | | 'sample_first_session_id' | Earliest error event in the time window: session ID | | 'sample_first_device' | Earliest error event in the time window: device brand and model | | 'sample_first_os' | Earliest error event in the time window: OS name and version | | 'sample_first_browser' | Earliest error event in the time window: browser name and version | | 'sample_first_stack' | Earliest error event in the time window: error stack, truncated to the first 20 lines | · enum: issue_id | issue_url | application_name | service | error_type | error_message | status | severity | is_crash | error_count | session_count | first_seen_at | first_seen_version | last_seen_at | last_seen_version | versions | suspected_cause | resolved_at | sample_time | sample_version | sample_view | sample_session_id | sample_device | sample_os | sample_browser | sample_stack | sample_first_time | sample_first_version | sample_first_view | sample_first_session_id | sample_first_device | sample_first_os | sample_first_browser | sample_first_stack
- `--limit` int64 — Page size (1–100). Ignored by the export — the row cap is fixed at 100. (1-100)
- `--orderby` string — Sort field; defaults to 'updated_at' when omitted. | Value | Meaning | |---|---| | 'created_at' | Issue creation time | | 'updated_at' | Last update time | | 'session_count' | Affected session count | | 'error_count' | Error occurrence count | | 'severity' | Severity rank ('Critical' > 'Warning' > 'Info') | · enum: created_at | updated_at | session_count | error_count | severity
- `--page` int64 — Page number (1-based). Ignored by the export — the first 100 matching rows are always read. (min 1)
- `--search-after-ctx` string
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--sql` string — SQL-style WHERE condition for advanced filtering, without the 'WHERE' keyword (for example 'error_count > 100'). Field names must be fields of the 'issue' scope; a second statement, a subquery or a 'UNION' is rejected. Cannot be used with 'dql'. A value list in a filter ('field IN (...)') may hold at most 100 values.
- `--start-time` int64 (required) — Start of the time range, Unix timestamp in milliseconds (a value that looks like seconds is rejected). Issues are matched by creation time unless 'by_intersection' is 'true'.
- `--statuses` stringSlice — Filter by triage status; any other value is rejected with a parameter error. | Value | Meaning | |---|---| | 'for_review' | Pending triage | | 'reviewed' | Reviewed | | 'ignored' | Ignored | | 'resolved' | Resolved | · enum: for_review | reviewed | ignored | resolved
- `--suspected-causes` stringSlice — Filter by suspected cause category. | Value | Meaning | |---|---| | 'api.failed_request' | API request failure (e.g. HTTP 4xx/5xx responses) | | 'network.error' | Network connectivity error (offline, aborted requests, etc.) | | 'code.exception' | Code exception (Syntax/Reference/Range and similar runtime errors) | | 'code.invalid_object_access' | Invalid object access (e.g. reading a property of 'undefined'/'null') | | 'code.invalid_argument' | Invalid argument passed to a function | | 'unknown' | Cause could not be determined | · enum: api.failed_request | network.error | code.exception | code.invalid_object_access | code.invalid_argument | unknown
- `--team-ids` intSlice — Filter by team IDs. Get team IDs via 'POST /team/list'.
- `--time-zone` string — IANA time zone used to render the CSV time columns and the file name, e.g. 'Asia/Shanghai' or 'UTC'. Default: 'Asia/Shanghai'. An unknown zone name returns 'InvalidParameter'.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.

### issue-info <issue-id>
Get issue detail
- `--include-latest-error` bool — Whether to also return 'latest_error': the issue's most recent error event with its stack symbolicated. Defaults to 'false'.
- `<issue-id>` (positional, required) string — Issue ID. Get issue IDs via 'POST /rum/issue/list'.
- response: single object (`data` unwrapped to the top level) — fields: age (integer); application_id (string); application_name (string); assignee_id (integer); created_at (string); error (object); error_count (integer); first_seen (object); is_crash (boolean); issue_id (string); last_seen (object); latest_error (object); regression (object); resolve_mode (string); resolved_at (string); resolved_by (integer); service (string); session_count (integer); severity (string); status (string); suspected_cause (object); team_id (integer); updated_at (string); versions (array<string>)

### issue-list
List issues
- `--application-ids` stringSlice — Filter by application IDs. Get IDs via 'POST /rum/application/list'.
- `--asc` bool — Sort ascending when 'true'; descending by default.
- `--assignee-ids` intSlice — Filter by assignee Person IDs. Include '0' to also match issues nobody handles.
- `--by-intersection` bool — When 'true', match by time-range overlap: return issues still active within the window ('last_seen_timestamp' >= 'start_time') even if created before it. Default 'false' returns only issues created inside the window.
- `--dql` string — DQL query for advanced filtering. Field names must be fields of the 'issue' scope (see 'POST /rum/field/list' with 'scopes: ["issue"]'); a bare full-text term searches the error message. Cannot be used with 'sql'. A value list in a filter ('field:(a OR b ...)') may hold at most 100 values.
- `--end-time` int64 (required) — End of the time range, Unix epoch milliseconds. Must be greater than 'start_time'; maximum range: 183 days.
- `--error-required` bool — If 'true', only return issues with at least one associated error event.
- `--limit` int64 — Page size. Range: 1–100. Default: 20. (1-100)
- `--orderby` string — Sort field; defaults to 'updated_at' when omitted. | Value | Meaning | |---|---| | 'created_at' | Issue creation time | | 'updated_at' | Last update time | | 'session_count' | Affected session count | | 'error_count' | Error occurrence count | | 'severity' | Severity rank ('Critical' > 'Warning' > 'Info') | · enum: created_at | updated_at | session_count | error_count | severity
- `--page` int64 — Page number (1-based). Default: 1. (min 1)
- `--search-after-ctx` string
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--sql` string — SQL-style WHERE condition for advanced filtering, without the 'WHERE' keyword (for example 'error_count > 100'). Field names must be fields of the 'issue' scope; a second statement, a subquery or a 'UNION' is rejected. Cannot be used with 'dql'. A value list in a filter ('field IN (...)') may hold at most 100 values.
- `--start-time` int64 (required) — Start of the time range, Unix timestamp in milliseconds (a value that looks like seconds is rejected). Issues are matched by creation time unless 'by_intersection' is 'true'.
- `--statuses` stringSlice — Filter by triage status; any other value is rejected with a parameter error. | Value | Meaning | |---|---| | 'for_review' | Pending triage | | 'reviewed' | Reviewed | | 'ignored' | Ignored | | 'resolved' | Resolved | · enum: for_review | reviewed | ignored | resolved
- `--suspected-causes` stringSlice — Filter by suspected cause category. | Value | Meaning | |---|---| | 'api.failed_request' | API request failure (e.g. HTTP 4xx/5xx responses) | | 'network.error' | Network connectivity error (offline, aborted requests, etc.) | | 'code.exception' | Code exception (Syntax/Reference/Range and similar runtime errors) | | 'code.invalid_object_access' | Invalid object access (e.g. reading a property of 'undefined'/'null') | | 'code.invalid_argument' | Invalid argument passed to a function | | 'unknown' | Cause could not be determined | · enum: api.failed_request | network.error | code.exception | code.invalid_object_access | code.invalid_argument | unknown
- `--team-ids` intSlice — Filter by team IDs. Get team IDs via 'POST /team/list'.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], has_next_page, total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: age (integer); application_id (string); application_name (string); assignee_id (integer); created_at (string); error (object); error_count (integer); first_seen (object); is_crash (boolean); issue_id (string); last_seen (object); latest_error (object); regression (object); resolve_mode (string); resolved_at (string); resolved_by (integer); service (string); session_count (integer); severity (string); status (string); suspected_cause (object); team_id (integer); updated_at (string); versions (array<string>)

### issue-note-create <issue-id>
Create issue note
- `--content` string — Note text. Trimmed before it is stored; must then be 1–2,000 characters.
- `<issue-id>` (positional, required) string — Issue to note. Get issue IDs via 'POST /rum/issue/list'.
- response: single object (`data` unwrapped to the top level) — fields: content (string); created_at (string); created_by (integer); issue_id (string); note_id (integer)

### issue-note-delete
Delete issue note
- `--issue-id` string (required) — Issue the note belongs to. Get issue IDs via 'POST /rum/issue/list'.
- `--note-id` int64 (required) — Note to delete. Get note IDs via 'POST /rum/issue/note/list'. (min 1)

### issue-note-list <issue-id>
List issue notes
- `<issue-id>` (positional, required) string — Issue whose notes to return. Get issue IDs via 'POST /rum/issue/list'.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: content (string); created_at (string); created_by (integer); issue_id (string); note_id (integer)

### issue-preset-severity-rules-create <application-id>
Create preset severity rule
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--description` string — Optional description, up to 512 characters. (≤512 chars)
- `--rule-name` string (required) — Rule display name, 1-128 characters. (1-128 chars)
- `--severity` string (required) — Severity to assign to errors matching this rule. · enum: Critical | Warning | Info
- body-only (`--data`): filters (array<array<object>>) (required)
- response: single object (`data` unwrapped to the top level) — fields: priority (integer); rule_id (string); rule_name (string)

### issue-preset-severity-rules-delete
Delete preset severity rule
- `--application-id` string (required) — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--rule-id` string (required) — Rule ID. Get rule IDs via 'POST /rum/issue/preset-severity/rules/list'.

### issue-preset-severity-rules-disable
Disable preset severity rule
- `--application-id` string (required) — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--rule-id` string (required) — Rule ID. Get rule IDs via 'POST /rum/issue/preset-severity/rules/list'.

### issue-preset-severity-rules-enable
Enable preset severity rule
- `--application-id` string (required) — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--rule-id` string (required) — Rule ID. Get rule IDs via 'POST /rum/issue/preset-severity/rules/list'.

### issue-preset-severity-rules-history-list <application-id>
List preset severity rule history
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--asc` bool — Sort ascending when true; results are descending by default.
- `--limit` int64 — Page size. Values <= 0 default to 20; values above 100 are capped at 100. (max 100)
- `--orderby` string — Sort column. Any other value (including omitted) falls back to 'updated_at'. · enum: updated_at | version
- `--page` int64 — Zero-based page number. (min 0)
- `--search-after-ctx` string
- response: same shape as `error-ingestion-rules-history-list <application-id>` above

### issue-preset-severity-rules-history-revert <application-id>
Revert preset severity rules to a history snapshot
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--version` int64 (required) — Snapshot version number to revert to. Get versions via 'POST /rum/issue/preset-severity/rules/history/list'. (min 1)

### issue-preset-severity-rules-list <application-id>
List preset severity rules
- `<application-id>` (positional, required) string — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: created_at (string); description (string); filters (array<array<object>>); priority (integer); rule_id (string); rule_name (string); severity (string); status (string); updated_at (string)

### issue-preset-severity-rules-reorder
Reorder preset severity rule
- `--application-id` string (required) — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--drag-rule-id` string (required) — ID of the rule being moved. Get rule IDs via 'POST /rum/issue/preset-severity/rules/list'.
- `--target-rule-id` string (required) — ID of the rule whose evaluation position 'drag_rule_id' moves to.

### issue-preset-severity-rules-update
Update preset severity rule
- `--application-id` string (required) — RUM application ID. Get application IDs via 'POST /rum/application/list'.
- `--description` string — New description, up to 512 characters. Omit to leave unchanged. (≤512 chars)
- `--rule-id` string (required) — Rule ID to update. Get rule IDs via 'POST /rum/issue/preset-severity/rules/list'.
- `--rule-name` string — New display name, 1-128 characters. Omit to leave unchanged. (1-128 chars)
- `--severity` string — New severity. Omit to leave unchanged. · enum: Critical | Warning | Info
- body-only (`--data`): filters (array<array<object>>)

### issue-update <issue-id>
Update issue
- `--assignee-id` int64 — Assignee to set. Person ID of a member of the account; '0' clears the assignee. Omit to leave it unchanged. (min 0)
- `<issue-id>` (positional, required) string — Issue ID to update. Get issue IDs via 'POST /rum/issue/list'.
- `--resolve-mode` string — How the issue reacts when its error recurs after being resolved. Applied only together with 'status: resolved'; defaults to 'any' there when omitted, and is ignored with any other status. | Value | Meaning | |---|---| | 'any' | Reopen the issue on any recurrence | | 'version' | Reopen only when the error recurs in an application version the issue has not been seen in; errors without a version always reopen it | · enum: any | version
- `--status` string — New status. Setting 'resolved' on an unresolved issue records the resolution time and operator and clears 'regression'; switching away from 'resolved' clears the resolution time and operator. Omit to keep the current status. | Value | Meaning | |---|---| | 'for_review' | Pending triage | | 'reviewed' | Reviewed | | 'ignored' | Ignored | | 'resolved' | Resolved | · enum: for_review | reviewed | ignored | resolved
- `--suspected-cause` string — New suspected cause; setting it marks the cause source as 'user', overriding the automatic classification. One of: | Value | Meaning | |---|---| | 'api.failed_request' | API request failure | | 'network.error' | Network connectivity error | | 'code.exception' | Code exception | | 'code.invalid_object_access' | Invalid object access | | 'code.invalid_argument' | Invalid argument | | 'unknown' | Unknown cause | · enum: api.failed_request | network.error | code.exception | code.invalid_object_access | code.invalid_argument | unknown

### journey-events
List a session's key events
- `--application-id` string (required) — RUM application ID. A session ID is only unique within its application, so this is required. (≤64 chars)
- `--end-time` int64 (required) — End of the window, Unix timestamp in milliseconds. Must be later than 'start_time', and the window must not exceed 14 days.
- `--session-id` string (required) — RUM session ID, unique only within 'application_id'. (≤64 chars)
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 (required) — Start of the window, Unix timestamp in milliseconds; a session that started before it is left out.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: single object (`data` unwrapped to the top level) — fields: events (array<object>); truncated (boolean)

### journey-paths <usr-id>
Query a user's page flow
- `--depth` int64 — How many distinct pages to follow, 2-5; defaults to 3 when omitted. (2-5)
- `--direction` string (required) — Direction along the user's use: 'after' follows the pages viewed after the start, 'before' the pages viewed before it. · enum: after | before
- `--end-time` int64 (required) — End of the window, Unix timestamp in milliseconds. Must be later than 'start_time', and the window must not exceed 14 days.
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start` string — Page path group to follow, named '<application_id>:<path group>'. Omit to follow the user's entry. (≤1024 chars)
- `--start-time` int64 (required) — Start of the window, Unix timestamp in milliseconds; a session that started before it is left out.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- `<usr-id>` (positional, required) string — User ID whose sessions to follow, as the application reports it ('usr.id'). (≤255 chars)
- response: same shape as `funnel-paths <application-id>` above

### journey-paths-sessions <usr-id>
List a user's flow sessions
- `--depth` int64 — How many distinct pages to follow, 2-5; defaults to 3 when omitted. (2-5)
- `--direction` string (required) — Direction along the user's use: 'after' follows the pages viewed after the start, 'before' the pages viewed before it. · enum: after | before
- `--end-time` int64 (required) — End of the window, Unix timestamp in milliseconds. Must be later than 'start_time', and the window must not exceed 14 days.
- `--from` string — Page path group at the previous hop, to pick one band of the flow. Omit to describe the node whatever the session came from; an empty string is a real value.
- `--level` int64 (required) — Hop of the flow the sessions come from; 0 is the start page itself, 1 the first hop after (or before) it. (min 0)
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start` string — Page path group to follow, named '<application_id>:<path group>'. Omit to follow the user's entry. (≤1024 chars)
- `--start-time` int64 (required) — Start of the window, Unix timestamp in milliseconds; a session that started before it is left out.
- `--to` string — Page path group at 'level'; required past level 0. '*' is the band of pages outside that hop's top few.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- `<usr-id>` (positional, required) string — User ID whose sessions to follow, as the application reports it ('usr.id'). (≤255 chars)
- response: same shape as `funnel-paths-sessions <application-id>` above

### journey-sessions <usr-id>
List a user's sessions
- `--end-time` int64 (required) — End of the window, Unix timestamp in milliseconds. Must be later than 'start_time', and the window must not exceed 14 days.
- `--page` string — Also report which returned sessions viewed a page whose path group or view name contains this text, ignoring case; no session is dropped. (≤255 chars)
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 (required) — Start of the window, Unix timestamp in milliseconds; a session that started before it is left out.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- `<usr-id>` (positional, required) string — User ID whose sessions to follow, as the application reports it ('usr.id'). (≤255 chars)
- response: single object (`data` unwrapped to the top level) — fields: apps (array<object>); matched (array<object>); sessions (array<object>); truncated (boolean); user (object)

### journey-users
Search users
- `--end-time` int64 (required) — End of the window, Unix timestamp in milliseconds. Must be later than 'start_time', and the window must not exceed 14 days.
- `--query` string — Text matched against the user id, name and email, ignoring case; at least 2 characters. Omit to list the people active most recently. (≤255 chars)
- `--since` string — Window start, written to start_time (Unix milliseconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` int64 (required) — Start of the window, Unix timestamp in milliseconds; a session that started before it is left out.
- `--until` string — Window end, written to end_time (Unix milliseconds); same forms as --since, plus '+2h' for the future.
- response: single object (`data` unwrapped to the top level) — fields: users (array<object>)

### resource-info
Get RUM resource info
- `--no-cache` bool — Bypass the short-lived cache of the resource record (plan version, quotas, status) and read it from source. Does not refresh the usage counts. Default 'false'.
- response: single object (`data` unwrapped to the top level) — fields: account_id (integer); action.days (integer); created_at (string); error.days (integer); expired_at (string); long_task.days (integer); offering_id (integer); order_id (string); product (string); resource.days (integer); resource_id (string); resource_name (string); session.days (integer); session_investigate.free_cnt (integer); session_investigate.used_cnt (integer); session_limit_reached (boolean); session_measure.free_cnt (integer); session_measure.used_cnt (integer); session_replay.free_cnt (integer); session_replay.used_cnt (integer); status (string); updated_at (string); version (string); view.days (integer); window_end_time (string); window_start_time (string)

### session-replay-metadata <session-id>
Get session replay metadata
- `--application-id` string — Identifies the application the session belongs to. Optional; when set, only that application's session rows are considered, and the caller must be able to read it. Use it when one 'session_id' was recorded under several applications.
- `<session-id>` (positional, required) string — RUM session ID (the 'session.id' attribute on RUM events).
- `--ts` int64 — Session start time, Unix milliseconds. Optional. When set, it must match the session's start exactly; use it to pick one session when a 'session_id' was reused. (min 1)
- response: single object (`data` unwrapped to the top level) — fields: application (object); device (object); foreground_periods (array<object>); session (object); views (array<object>)

### session-replay-segments <session-id>
List session replay segments
- `--application-id` string — Identifies the application the session belongs to. Optional; when set, the call fails unless that application is one of the session's recorded applications, and only its segments are served.
- `--limit` int64 — Maximum number of segments to return. 1-99, default 20. (1-99)
- `--search-after-ctx` string — Pagination cursor from a previous call. Take it from the 'search_after_ctx' field (URL mode) or the 'X-Search-After-Ctx' response header (streaming mode).
- `<session-id>` (positional, required) string — RUM session ID (the 'session.id' attribute on RUM events).
- `--ts` int64 — Unix timestamp in milliseconds. When set and 'search_after_ctx' is empty, paging starts at the last full-snapshot segment at or before this time (searching up to 4 hours back); if none is found, paging starts from the beginning. (min 1)
- `--url-mode` bool — When 'true', return presigned download URLs as a JSON envelope instead of streaming segment bytes. Defaults to 'false'.
- `--view-id` string — Restrict results to segments belonging to this view. Omit to page through the entire session.
- response: single object (`data` unwrapped to the top level) — fields: items (array<string>); search_after_ctx (string)

<!-- GENERATED:rum END -->

## Key enums & state machine

**`--type` (application-create / update) — closed enum:**
`browser` · `ios` · `android` · `react-native` · `flutter` · `kotlin-multiplatform` · `roku` · `unity`
No `miniprogram` / `wechat` — you cannot create an application with these; do not guess a value. (Session/view `source` on `session-replay-metadata` does include `miniprogram` — that enum describes what recorded the data, not what you can create.)

**Issue `--status` (issue-update / issue-list `--statuses`):**
`for_review` → `reviewed` → `ignored` | `resolved`
Regression: a `resolved` issue that recurs gets a `regression{}` object on its record.

**Issue `--suspected-cause` / `--suspected-causes`:**
`api.failed_request` · `network.error` · `code.exception` · `code.invalid_object_access` · `code.invalid_argument` · `unknown`

**Application `status` (read-only on list/info):** `enabled` · `disabled` · `deleted`

## Gotchas

- **Set RUM windows with `--since` / `--until`** (`7d`, `now`, RFC3339, a date, Unix seconds/ms) on `issue-list`, `issue-export`, `data-query` and `facet-count`; the CLI writes the wire's MILLISECOND `start_time`/`end_time`, so never compute epoch ms by hand. `--start-time` / `--end-time` still take raw epoch milliseconds; setting the same end both ways is an error. `issue-list` allows at most 183 days.
- **`application_id` ≠ `issue_id`.** `issue_id` comes from `issue-list` — never pass an `application_id` where `issue_id` is expected.
- **`application-create <team-id>` can be passed positionally or via `--team-id`** — both work; positional is shorter. Same pattern on `application-delete`, `application-info`, `application-update`, `issue-info`, `issue-update`: each takes its primary id either as the bare positional shown in the fence heading, or via the matching `--application-id`/`--issue-id` flag. `application-infos` only has the plural `--application-ids` as its flag alternative (comma-separated, vs space-separated positionals). If both positional and flag are given, the flag wins. `application-list` and `issue-list` are all-flags.
- **`alerting` and `tracing` are nested objects** — configure them via `--data '{"alerting":{...},"tracing":{...}}'`; there are no flat flags for their sub-fields. Scalar flags (`--application-name`, `--type`, …) override matching `--data` keys.
- **Application records hold CONFIG only** — no traffic volume, error-rate, or session-count fields. For trend data, query `monit` RUM series.
- **Empty `issue-list` is authoritative** — a filter returning no items means no matching issues, not a missing feature. Do not widen the query or guess.
- **No `rum sourcemap` subcommand** — sourcemap lookup and stack enrichment are top-level: read `reference/sourcemap.md` and use `flashduty sourcemap ...`.

## Worked example

```bash
# Find the worst unreviewed crash in the "payment" app this week, then mark it resolved
APP_ID=$(flashduty rum application-list --query "payment" --output-format json | jq -r '.items[0].application_id')
flashduty rum issue-list \
  --application-ids "$APP_ID" \
  --since 7d \
  --statuses for_review --orderby session_count \
  --limit 1 --output-format json | jq -r '.items[0].issue_id'
# → paste the returned issue_id below
flashduty rum issue-update <issue_id> --status resolved --suspected-cause code.exception
```
