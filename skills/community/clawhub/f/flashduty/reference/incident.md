# flashduty incident — command card

Prereq: `SKILL.md` read. Read verbs are free. **Mutating verbs notify responders or alter state** — confirm scope first. `merge` and `remove` are **irreversible**; `remove` permanently deletes.

## Route here when

"告警 / 故障 / 事件 / 响应 / 值班 / incident / page / outage / triage / acknowledge / resolve / snooze / escalate" → **incident**, NOT `alert` (alert = deduplicated signal; incident = actionable item responders work). NOT `insight` (metrics/MTTA/MTTR). Post-mortem reports (复盘) have their own card: `reference/postmortem.md`. Every verb that takes an incident id (positional, `--incident-id(s)`, `--source`, or `--data`) accepts either the 24-char `incident_id` or the 6-char `num` shown in the UI: a num resolves through a 30-day lookback; one that matches several incidents fails listing the candidates and nothing is sent; a write states on stderr which incident (full id, title, start time) each num resolved to before acting; for an incident older than 30 days use its full id.

## Intent → verb

| want | verb |
|---|---|
| list / search active incidents | `list` |
| CSV export of incidents | `flashduty insight incident-export` |
| look up by 6-char UI num | `info --num <num>` |
| full detail + AI summary for a 24-char id | `detail <id>` (narrative) or `info --incident-id <id>` (same endpoint) |
| get structured data for one or more ids | `get <id> [<id2>...]` |
| responders with resolved names + ack state | `detail <id> --json \| jq '.responders[]'` (schema in Gotchas) |
| contributing alerts (overview: counts, labels, groups by title) | `alerts <id>`; rows: `alerts <id> --output-format json --limit 100 --page N` |
| full event history (short) | `timeline <id>` |
| paginated event history | `feed <id>` |
| past similar incidents | `similar <id>` |
| historical incidents related to this one | `past-list <incident-id>` |
| create a manual incident | `create` |
| edit title/description/severity | `update <id>` |
| edit title/description/severity/impact/root-cause/resolution | `reset <incident-id>` |
| set one custom field | `field-reset <incident-id>` |
| acknowledge (Triggered → Processing) | `ack <incident-id> [<id2>...]` |
| un-acknowledge | `unack <incident-id> [<id2>...]` |
| close | `close <id> [<id2>...]` |
| reopen | `reopen <incident-id> [<id2>...]` |
| resolve with optional note | `resolve <incident-id> [<id2>...]` |
| snooze / un-snooze | `snooze <id> [<id2>...]` / `wake <incident-id> [<id2>...]` |
| add comment | `comment <id> [<id2>...]` |
| add responder by member ID | `add-responder <id>` |
| add responders (alternate; positional person IDs) | `responder-add <person-id> [<id2>...] --incident-id <id>` |
| dispatch to an escalation level / responder | `assign --data '{"incident_id":"<id>","assigned_to":{...}}'` (body-only `assigned_to`) |
| replace responder list | `reassign <id>` |
| merge duplicates (IRREVERSIBLE) | `merge <target_id>` |
| stop auto-merging alerts in | `disable-merge <incident-id> [<id2>...]` |
| permanently delete (IRREVERSIBLE) | `remove <id> [<id2>...]` |
| post-mortem reports (复盘) | `reference/postmortem.md` |
| war room (IM chat) | `war-room-list <incident-id>` → `war-room-create <incident-id>` |
| war room (IM chat), nested subcommand form | `war-room list <incident-id>` / `war-room create <incident-id>` / `war-room get <chat-id>` / `war-room add-member <chat-id>` / `war-room default-observers <incident-id>` / `war-room delete <incident-id>` |

## Hot flow — triage an active incident

```bash
# 1. Find unacknowledged critical incidents (last 4h)
flashduty incident list --severity Critical --progress Triggered --since 4h --fields incident_id,num,title,incident_severity,progress,start_time,channel_id,detail_url --output-format toon

# 2. Get AI summary + full detail (use the 24-char incident_id from step 1)
flashduty incident detail <incident-id> --fields incident_id,num,title,incident_severity,progress,ai_summary,root_cause,resolution,alert_cnt,start_time,channel_id,detail_url --output-format toon

# 3. See contributing alerts: an overview (counts, shared labels, groups by title); rows via --output-format json
flashduty incident alerts <incident-id>

# 4. Check for prior similar incidents (channel-backed only; see Gotchas)
flashduty incident similar <incident-id> --limit 5 --output-format toon

# 5. Acknowledge ownership
flashduty incident ack <incident-id>

# 6. Post a status comment — content goes into a file, never a shell argument
ID=<incident-id>
COMMENT_FILE=$(mktemp)
# Before running, choose a fresh delimiter that is absent as a full line in the intended comment.
cat > "$COMMENT_FILE" <<'FDUTY_COMMENT_7F3A9C2E_EOF'
Root cause identified: DB failover.
Fix deploying.
FDUTY_COMMENT_7F3A9C2E_EOF
flashduty incident comment "$ID" --comment-file "$COMMENT_FILE"

# 7. Resolve with root-cause note
flashduty incident resolve <incident-id> --root-cause "DB primary failover delay" --resolution "Failover completed; latency normal."
```

`comment` never accepts the text as a command-line argument — only `--comment-file <path>` (or `--comment-file -` to read stdin), so backticks/`$()`/quotes inside the comment are inert. The command also reads back every target's timeline after writing and exits non-zero unless it finds an entry matching what it sent, so its first output line — `Commented on 2 incident(s); confirmed on each timeline.` — is proof of content fidelity, not just acceptance, and no separate manual read-back is needed. That line is the whole of the default output, so it survives a `| head`. A member mention written as `[@Label](flashduty://ref/member/<member-id>)` is matched by member id, not by label: the server replaces the label with the member's canonical name and refreshes it again when serving the timeline, so the stored label is never the one you sent. Everything else in the body, a mention's member id included, must match exactly. With `--json` (or `--output-format toon`) it prints the confirmed entries themselves — a TOP-LEVEL array, one object per incident in the order the ids were given, with `incident_id`, the stored `comment` (canonical mention labels included, so this is where you read back the real names), `creator_id` (`0` when the server attributed the write to the system) and `created_at` — so `jq '.[].created_at'` answers "what landed, as whom, when" without an `incident timeline` call. The array shape does not change with batch size: a one-incident call is a one-element array, never a bare object. The API itself returns nothing for this write (`POST /incident/comment` answers with an empty `data` envelope, and feed entries carry no per-entry id), so these four fields are the whole of what any Flashduty endpoint can report about a stored comment — there is no comment id to ask for. Leading and trailing whitespace is stripped before sending (the server strips it too, so this is what gets stored); everything else, including interior blank lines, is preserved exactly.

> `incident list --output-format json|toon` prints full list records. Pass `--fields incident_id,num,title,channel_id,start_time,detail_url` to keep only the columns you need; any list-response field — including `labels` — is selectable. The one exception is `alerts`: neither list nor detail responses ever fill it — use `incident alerts <id>` for an incident's alerts. For distributions, use `insight` aggregates instead of dumping labels row by row.

## Hot flow — full fault analysis (read-only summary)

When asked to **summarize / analyze** an incident — 详情 + 关联告警 + 变更 + 时间线 + 相似故障 + 复盘 + 同时段故障 — `incident detail` does **not** contain the alerts / timeline / similar / post-mortem / change data; each is its own command. **Your first action must be the bundled script** — do not hand-pick one or two commands and write the rest from memory. One call fetches all seven aspects:

```bash
bash <skill-dir>/scripts/incident-summary.sh <incident-id>
```

`<skill-dir>` is this skill's base directory — you were given it when the skill loaded (it is also the folder you read this card from). The script runs every command below and prints the results in one block, so each section of your summary is backed by real output and there is nothing to guess. (To tie post-mortems to *this* incident, re-run `incident post-mortem-list --channel-ids <channel-id>` with the `channel_id` from `detail`.)

If you fetch the pieces by hand instead, run **all seven** — they are cheap reads:

```bash
ID=<incident-id>                                          # incident_id from `incident list`, or its 6-char num
flashduty incident detail   "$ID" --fields incident_id,num,title,incident_severity,progress,ai_summary,root_cause,resolution,alert_cnt,start_time,channel_id,detail_url --output-format toon  # ① 详情 + AI summary + alert counts + channel
flashduty incident alerts   "$ID"                             # ② contributing alerts as an overview: counts, shared labels, groups by title (detail's embedded alerts are empty here)
flashduty incident timeline "$ID"                             # ④ timeline  (or `incident feed "$ID"` for the paginated view)
flashduty incident similar  "$ID" --limit 5 --fields incident_id,num,title,incident_severity,progress,start_time,close_time,root_cause,score,detail_url --output-format toon  # ⑤ similar past incidents (channel-backed; see Gotchas)
flashduty incident post-mortem-list --channel-ids <channel-id> # ⑥ post-mortems for this incident's channel (verb card: reference/postmortem.md)
flashduty change list --since 24h                              # ③ correlated changes — by shared labels + time; see reference/change.md
flashduty incident list --since <start-15m> --until <start+15m> --limit 50 --fields incident_id,num,title,incident_severity,progress,start_time,channel_id --output-format toon  # ⑦ concurrent incidents — all channels, any progress, ±15 min around this incident's start_time (from ①)
```

> **Never report a result you didn't fetch.** Do not write "返回空" / "无" / a count for any aspect whose command is **absent from your tool-call history this turn** — write `未查询 — 可运行 <command>` instead. "Empty" is a claim only a command you actually ran can make; inventing it is the worst failure mode of a fault summary.

**Reading ⑦ (concurrent incidents).** Alert grouping runs per channel, so one root cause that spans several services or channels arrives as several incidents opened within minutes of each other — ⑦ is the only section that looks sideways at them, and the incident you were given stays the one you are analysing (⑦ is context, not a re-identification). When it lists other incidents: compare titles, channels, and labels (re-run the same window with `--fields incident_id,num,title,channel_id,labels` and a small `--limit`, or `incident alerts <id>` per sibling) for a shared factor — same host, cluster, upstream dependency, or deploy. A shared factor is a root-cause hypothesis to test against ② and ③, not a conclusion; in the report say which siblings you judge to share the cause and why, and name them by `num` in the timeline comment so responders can merge. When the list is cut at `--limit` (the trailing note carries the window total), you are looking at a storm: analyse the common factor across the batch instead of this incident in isolation. `incident merge` is irreversible — only on an explicit human confirmation, never on an unattended channel.

## Hot flow — resolve, document, and merge duplicates

```bash
# Merge two duplicate incidents into a primary (IRREVERSIBLE — confirm first)
flashduty incident merge <primary-incident-id> --source <dup1-id>,<dup2-id>

# Record post-incident narrative on the primary
flashduty incident reset <primary-incident-id> \
  --root-cause "Redis OOM on shard-3" \
  --impact "Checkout latency P99 >5s for 12 min" \
  --resolution "Increased memory limit; deployed hot patch"

# Review the event timeline
flashduty incident timeline <primary-incident-id>
```

<!-- GENERATED:incident START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### ack <incident-id> [<id2>...]
Acknowledge incident
- `<incident-ids>` (positional, required) stringSlice — Incident IDs to acknowledge. At most 100 per call.
- `--summary` string — Form summary recorded as a timeline comment. Accepted only when the acknowledgement form contains a summary element.
- body-only (`--data`): custom_fields (object); images (array<object>)

### add-responder <id>
Add responders to an incident
- `--follow-preference` bool
- `--notify-channel` string
- `--person` string
- `--template-id` string

### alert-list <incident-id>
List alerts of incident
- `<incident-id>` (positional, required) string — Incident ID (MongoDB ObjectID).
- `--include-events` bool — When true, include at most the 20 newest raw events in each alert item as a preview.
- `--is-active` bool — When true return only active alerts (Critical/Warning/Info); when false return only recovered alerts (Ok). Omit to include all.
- `--limit` int64 — Page size, at most 1000. (0-1000)
- `--page` int64 — Page number starting at 1. (min 0)
- `--search-after-ctx` string
- response: `{items: [...], total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: account_id (integer); alert_id (string); alert_key (string); alert_severity (string); alert_status (string); channel_id (integer); channel_name (string); channel_status (string); created_at (string); data_source_id (integer); data_source_name (string); data_source_ref_id (string); data_source_type (string); deleted_at (string); description (string); detail_url (string); end_time (string); event_cnt (integer); events (array<object>); ever_muted (boolean); images (array<object>); incident (object); integration_id (integer); integration_name (string); integration_ref_id (string); integration_type (string); labels (object); last_time (string); responder_email (string); responder_name (string); start_time (string); title (string); title_rule (string); updated_at (string)

### alerts <id>
View incident alerts
- `--limit` int
- `--page` int
- response: TOP-LEVEL array — pipe `--json | jq '.[]'` (NOT `.items[]`) — fields: account_id (integer); alert_id (string); alert_key (string); alert_severity (string); alert_status (string); channel_id (integer); channel_name (string); channel_status (string); created_at (string); data_source_id (integer); data_source_name (string); data_source_ref_id (string); data_source_type (string); deleted_at (string); description (string); detail_url (string); end_time (string); event_cnt (integer); events (array<object>); ever_muted (boolean); images (array<object>); incident (object); integration_id (integer); integration_name (string); integration_ref_id (string); integration_type (string); labels (object); last_time (string); responder_email (string); responder_name (string); start_time (string); title (string); title_rule (string); updated_at (string)

### assign
Assign incident
- `--incident-id` string — Single incident ID. Ignored when 'incident_ids' is also provided.
- `--incident-ids` stringSlice — Incident IDs to assign in bulk; obtain them from 'POST /incident/list'.
- body-only (`--data`): assigned_to (object) (required)

### close <id> [<id2> ...]
Close incidents

### comment <id> [<id2> ...]
Add a comment to incident timelines
- `--comment-file` string
- `--comment-type-id` string
- `--mute-reply` bool

### comment-type-create
Create a comment type
- `--color` string (required) — Label color as a hex value in #RRGGBB format. Normalized to uppercase.
- `--name` string (required) — Display name. Trimmed before storing; must be unique within the account (case-insensitive). At most 40 characters. Must not contain control or text-direction characters. (≤40 chars)
- response: single object (`data` unwrapped to the top level) — fields: comment_type_id (string); item (object)

### comment-type-delete <comment-type-id>
Delete a comment type
- `<comment-type-id>` (positional, required) string — ID of the comment type to delete (24-character hex ObjectID).

### comment-type-list
List comment types
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: account_id (integer); color (string); comment_type_id (string); created_at (string); creator_id (integer); name (string); position (integer); updated_at (string); updated_by (integer)

### comment-type-reorder <comment-type-id> [<id2>...]
Reorder comment types
- `<comment-type-ids>` (positional, required) stringSlice — IDs of every comment type of the account in the desired order (24-character hex ObjectIDs).

### comment-type-update <comment-type-id>
Update a comment type
- `--color` string — New label color as a hex value in #RRGGBB format. Normalized to uppercase.
- `<comment-type-id>` (positional, required) string — ID of the comment type to update (24-character hex ObjectID).
- `--name` string — New display name. Trimmed before storing; must be unique within the account (case-insensitive). At most 40 characters. Must not contain control or text-direction characters. (≤40 chars)

### create
Create a new incident
- `--assign` intSlice
- `--assign-emails` stringSlice
- `--channel` int64
- `--description` string
- `--escalate-layer` int64
- `--escalate-rule-id` string
- `--field` stringArray
- `--labels` stringToString
- `--severity` string
- `--title` string

### custom-action-do
Execute custom action
- `--incident-id` string (required) — Incident ID (MongoDB ObjectID).
- `--integration-id` int64 (required) — Custom action integration ID. Must be enabled and associated with the incident's channel.
- response: single object (`data` unwrapped to the top level) — fields: message (string)

### detail <id>
View full incident detail with AI summary
- `--fields` string
- response: single object (`data` unwrapped to the top level) — fields: account_id (integer); account_locale (string); account_name (string); account_time_zone (string); ack_time (string); active_alert_cnt (integer); ai_summary (string); alert_cnt (integer); alert_event_cnt (integer); alerts (array<object>); assigned_to (object); channel_id (integer); channel_name (string); channel_status (string); close_time (string); closer (object); closer_id (integer); created_at (string); creator (object); creator_id (integer); data_source_id (integer); data_source_ids (array<integer>); data_source_type (string); data_source_types (array<string>); dedup_key (string); deleted_at (string); description (string); detail_url (string); end_time (string); equals_md5 (string); ever_muted (boolean); fields (object); frequency (string); group_method (string); has_unfinished_work_item (boolean); images (array<object>); impact (string); incident_id (string); incident_severity (string); incident_status (string); integration_id (integer); integration_ids (array<integer>); integration_type (string); integration_types (array<string>); labels (object); last_time (string); links (array<object>); manual_overrides (array<string>); num (string); owner (object); owner_id (integer); post_mortem_id (string); progress (string); reporter_email (string); resolution (string); responders (array<object>); root_cause (string); silence_url (string); snoozed_before (string); start_time (string); team_id (integer); title (string); updated_at (string)

### disable-merge <incident-id> [<id2>...]
Disable incident merge
- `<incident-ids>` (positional, required) stringSlice — Incident IDs whose automatic merge should be disabled.

### feed <id>
View incident feed (paginated timeline)
- `--asc` bool
- `--limit` int
- `--page` int
- `--types` string
- response: TOP-LEVEL array — pipe `--json | jq '.[]'` (NOT `.items[]`) — fields: account_id (integer); agent_session_id (string); created_at (string); creator_id (integer); deleted_at (string); detail (object); ref_id (string); type (string); updated_at (string); via (string)

### field-reset <incident-id>
Update incident custom field
- `--field-name` string (required) — Custom field name (the field's 'field_name', not its display name). The field must exist and be enabled; list fields with 'POST /field/list'.
- `<incident-id>` (positional, required) string — Incident ID (MongoDB ObjectID).
- body-only (`--data`): field_value (any)

### get <id> [<id2> ...]
Get incident details
- response: TOP-LEVEL array — pipe `--json | jq '.[]'` (NOT `.items[]`) — fields: account_id (integer); account_locale (string); account_name (string); account_time_zone (string); ack_time (string); active_alert_cnt (integer); ai_summary (string); alert_cnt (integer); alert_event_cnt (integer); alerts (array<object>); assigned_to (object); channel_id (integer); channel_name (string); channel_status (string); close_time (string); closer (object); closer_id (integer); created_at (string); creator (object); creator_id (integer); data_source_id (integer); data_source_ids (array<integer>); data_source_type (string); data_source_types (array<string>); dedup_key (string); deleted_at (string); description (string); detail_url (string); end_time (string); equals_md5 (string); ever_muted (boolean); fields (object); frequency (string); group_method (string); has_unfinished_work_item (boolean); images (array<object>); impact (string); incident_id (string); incident_severity (string); incident_status (string); integration_id (integer); integration_ids (array<integer>); integration_type (string); integration_types (array<string>); labels (object); last_time (string); links (array<object>); manual_overrides (array<string>); num (string); owner (object); owner_id (integer); post_mortem_id (string); progress (string); reporter_email (string); resolution (string); responders (array<object>); root_cause (string); silence_url (string); snoozed_before (string); start_time (string); team_id (integer); title (string); updated_at (string)

### info [<incident-id>]
Get incident detail
- `--incident-id` string — Incident ID (MongoDB ObjectID).
- `--num` string — Short incident ID (the 6-character uppercased id shown in the UI). Not unique — resolves to the most recent match. Supply either incident_id or num.
- response: same shape as `detail <id>` above

### list
List incidents
- `--acker-ids` string
- `--asc` bool
- `--channel-ids` int64Slice
- `--closer-ids` string
- `--creator-ids` string
- `--ever-muted` bool
- `--fields` string
- `--has-unfinished-work-item` bool
- `--incident-ids` string
- `--integration-ids` string
- `--integration-type` string
- `--is-my-channel` bool
- `--is-my-team` bool
- `--is-rare` bool
- `--is-snoozed` bool
- `--limit` int
- `--nums` string
- `--page` int
- `--progress` string
- `--query` string
- `--responder-ids` string
- `--severity` string
- `--since` string
- `--team-ids` string
- `--until` string
- response: same shape as `get <id> [<id2> ...]` above

### list-by-ids <incident-id> [<id2>...]
List incidents by IDs
- `<incident-ids>` (positional, required) stringSlice — Incident IDs to query, at most 100 per call; obtain them from 'POST /incident/list'.
- response: `{items: [...], has_next_page, search_after_ctx, total, total_capped}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: account_id (integer); account_locale (string); account_name (string); account_time_zone (string); ack_time (string); active_alert_cnt (integer); ai_summary (string); alert_cnt (integer); alert_event_cnt (integer); alerts (array<object>); assigned_to (object); channel_id (integer); channel_name (string); channel_status (string); close_time (string); closer (object); closer_id (integer); created_at (string); creator (object); creator_id (integer); data_source_id (integer); data_source_ids (array<integer>); data_source_type (string); data_source_types (array<string>); dedup_key (string); deleted_at (string); description (string); detail_url (string); end_time (string); equals_md5 (string); ever_muted (boolean); fields (object); frequency (string); group_method (string); has_unfinished_work_item (boolean); images (array<object>); impact (string); incident_id (string); incident_severity (string); incident_status (string); integration_id (integer); integration_ids (array<integer>); integration_type (string); integration_types (array<string>); labels (object); last_time (string); links (array<object>); manual_overrides (array<string>); num (string); owner (object); owner_id (integer); post_mortem_id (string); progress (string); reporter_email (string); resolution (string); responders (array<object>); root_cause (string); silence_url (string); snoozed_before (string); start_time (string); team_id (integer); title (string); updated_at (string)

### merge <target_id>
Merge incidents into a target incident
- `--comment-file` string
- `--remove-source-incidents` bool
- `--source` string
- `--title` string

### past-list <incident-id>
List past incidents
- `<incident-id>` (positional, required) string — Reference incident ID (MongoDB ObjectID).
- `--limit` int64 — Maximum number of similar incidents to return. (0-100)
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: account_id (integer); account_locale (string); account_name (string); account_time_zone (string); ack_time (string); active_alert_cnt (integer); ai_summary (string); alert_cnt (integer); alert_event_cnt (integer); alerts (array<object>); assigned_to (object); channel_id (integer); channel_name (string); channel_status (string); close_time (string); closer (object); closer_id (integer); created_at (string); creator (object); creator_id (integer); data_source_id (integer); data_source_ids (array<integer>); data_source_type (string); data_source_types (array<string>); dedup_key (string); deleted_at (string); description (string); detail_url (string); end_time (string); equals_md5 (string); ever_muted (boolean); fields (object); frequency (string); group_method (string); has_unfinished_work_item (boolean); images (array<object>); impact (string); incident_id (string); incident_severity (string); incident_status (string); integration_id (integer); integration_ids (array<integer>); integration_type (string); integration_types (array<string>); labels (object); last_time (string); links (array<object>); manual_overrides (array<string>); num (string); owner (object); owner_id (integer); post_mortem_id (string); progress (string); reporter_email (string); resolution (string); responders (array<object>); root_cause (string); score (number); silence_url (string); snoozed_before (string); start_time (string); team_id (integer); title (string); updated_at (string)

### reassign <id>
Reassign an incident to new responders
- `--person` string

### remove <id> [<id2> ...]
Permanently remove incidents
- `--force` bool

### reopen <incident-id> [<id2>...]
Reopen incident
- `<incident-ids>` (positional, required) stringSlice — Incident IDs to reopen. At most 100 per call.
- `--reason` string — Optional free-text reason, recorded on the 'i_reopen' timeline entry. At most 1,024 characters. (≤1024 chars)

### reset <incident-id>
Update incident fields
- `--description` string — New description. (3-6144 chars)
- `--impact` string — New impact description. (3-6144 chars)
- `<incident-id>` (positional, required) string — Incident ID (MongoDB ObjectID).
- `--incident-severity` string — New severity: 'Info', 'Warning' or 'Critical' (most severe). · enum: Info | Warning | Critical
- `--resolution` string — New resolution notes. (3-6144 chars)
- `--root-cause` string — New root cause analysis. (3-6144 chars)
- `--title` string — New incident title. (3-200 chars)

### resolve <incident-id> [<id2>...]
Resolve incident
- `--description` string — New incident description, up to 6,144 characters. When set, it replaces the current description before the incident closes. (≤6144 chars)
- `<incident-ids>` (positional, required) stringSlice — Incident IDs to resolve. At most 100 per call.
- `--resolution` string — Optional resolution note applied to every resolved incident. (≤1024 chars)
- `--root-cause` string — Optional root cause note applied to every resolved incident. (≤1024 chars)
- `--summary` string — Form summary recorded as a timeline comment. Accepted only when the resolution form contains a summary element.
- body-only (`--data`): custom_fields (object); images (array<object>)

### responder-add <incident-id>
Add incident responder
- `<incident-id>` (positional, required) string — Incident ID (MongoDB ObjectID).
- `--person-ids` intSlice — Member IDs to add as responders (at most 100). IDs that are already responders, or that do not exist in the account, are skipped.
- `--team-ids` intSlice — Team IDs whose members are added as responders (at most 20). Each team is expanded to its enabled members, merged with 'person_ids', and the result is capped at 100 responders.
- body-only (`--data`): notify (object)

### sdp-request-list
Get ServiceDeskPlus linked incidents
- `--asc` bool — When 'true', sort by internal record ID ascending; otherwise descending.
- `--channel-ids` intSlice — Channel IDs to filter by.
- `--end-time` string — Window end, Unix seconds. Must be greater than or equal to 'start_time'. Optional when 'incident_id' is provided. (min 0) Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--incident-id` string — Flashduty incident ID. When set, the time window can be omitted. (≤64 chars)
- `--integration-id` int64 — ServiceDeskPlus integration ID. (min 0)
- `--limit` int64 — Page size. Defaults to 20; maximum 100. With page-number paging, 'p × limit' may not exceed 10,000. (0-100)
- `--page` int64 — Not supported; pagination uses only 'search_after_ctx', so this value is ignored. (min 0)
- `--request-id` string — ServiceDeskPlus request ID. (≤64 chars)
- `--search-after-ctx` string — Pagination cursor: leave empty for the first page, then pass the 'search_after_ctx' returned by the previous response.
- `--since` string — Window start, written to start_time (Unix seconds): a duration before now (30m, 2h, 7d), 'now', RFC3339, a date, a datetime, or Unix seconds/ms (one-second precision). Without --until the window ends now. Setting a field --data or --start-time/--end-time also sets is an error.
- `--start-time` string — Window start, Unix seconds. Optional when 'incident_id' is provided. (min 0) Accepts a duration (7d, 24h), '+7d' for the future, 'now', a date, or Unix seconds.
- `--status` string — Filter by sync status: 'success' or 'failed'. · enum: success | failed
- `--until` string — Window end, written to end_time (Unix seconds); same forms as --since, plus '+2h' for the future.
- response: `{items: [...], has_next_page, search_after_ctx, total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: channel_id (integer); channel_name (string); created_at (string); error_message (string); incident_id (string); incident_title (string); integration_id (integer); request_id (string); request_link (string); status (string)

### similar <id>
Find similar incidents
- `--fields` string
- `--limit` int
- response: TOP-LEVEL array — pipe `--json | jq '.[]'` (NOT `.items[]`) — fields: account_id (integer); account_locale (string); account_name (string); account_time_zone (string); ack_time (string); active_alert_cnt (integer); ai_summary (string); alert_cnt (integer); alert_event_cnt (integer); alerts (array<object>); assigned_to (object); channel_id (integer); channel_name (string); channel_status (string); close_time (string); closer (object); closer_id (integer); created_at (string); creator (object); creator_id (integer); data_source_id (integer); data_source_ids (array<integer>); data_source_type (string); data_source_types (array<string>); dedup_key (string); deleted_at (string); description (string); detail_url (string); end_time (string); equals_md5 (string); ever_muted (boolean); fields (object); frequency (string); group_method (string); has_unfinished_work_item (boolean); images (array<object>); impact (string); incident_id (string); incident_severity (string); incident_status (string); integration_id (integer); integration_ids (array<integer>); integration_type (string); integration_types (array<string>); labels (object); last_time (string); links (array<object>); manual_overrides (array<string>); num (string); owner (object); owner_id (integer); post_mortem_id (string); progress (string); reporter_email (string); resolution (string); responders (array<object>); root_cause (string); score (number); silence_url (string); snoozed_before (string); start_time (string); team_id (integer); title (string); updated_at (string)

### snooze <id> [<id2> ...]
Snooze incidents
- `--duration` string

### summary
Get incident summary
- `--incident-id` string — Incident ID (MongoDB ObjectID).
- `--num` string — Short incident ID (the 6-character uppercased id shown in the UI). Not unique — resolves to the most recent match. Supply either incident_id or num.
- response: single object (`data` unwrapped to the top level) — fields: alert_cnt (integer); assignees (array<object>); channel_id (integer); channel_name (string); incident_id (string); incident_severity (string); num (string); progress (string); start_time (string); title (string)

### timeline <id>
View incident timeline
- response: same shape as `feed <id>` above

### unack <incident-id> [<id2>...]
Unacknowledge incident
- `<incident-ids>` (positional, required) stringSlice — Incident IDs to unacknowledge. At most 100 per call.

### update <id>
Update an incident
- `--description` string
- `--field` stringArray
- `--severity` string
- `--title` string

### wake <incident-id> [<id2>...]
Wake incident
- `<incident-ids>` (positional, required) stringSlice — Incident IDs to wake. At most 100 per call.

### add-member <chat_id>
Add members to an incident war room
- `--integration` int64
- `--member` string

### create <incident_id>
Create an incident war room
- `--add-observers` bool
- `--integration` int64
- `--member` string

### default-observers <incident_id>
Preview historical responders for war-room observer invitation
- response: single object (`data` unwrapped to the top level) — fields: observers (array<object>)

### delete <incident_id>
Delete an incident war room
- `--force` bool
- `--integration` int64

### get <chat_id>
Get incident war room details
- `--integration` int64
- response: single object (`data` unwrapped to the top level) — fields: chat_id (string); chat_name (string); share_link (string)

### list <incident_id>
List incident war rooms
- `--integration` int64
- response: TOP-LEVEL array — pipe `--json | jq '.[]'` (NOT `.items[]`) — fields: account_id (integer); chat_id (string); chat_name (string); created_at (string); created_by (integer); incident_id (string); integration_id (integer); integration_unavailable (boolean); plugin_type (string); share_link (string); status (string)

### war-room-add-member <chat-id>
Add war-room member
- `<chat-id>` (positional, required) string — Chat ID of the war-room group on the IM platform, as returned for the war room by 'POST /incident/war-room/list'.
- `--integration-id` int64 (required) — ID of the IM integration hosting the war room; obtain it from 'POST /datasource/im/war-room-enabled/list'.
- `--member-ids` intSlice (required) — Person IDs (member IDs, or the account ID for the owner) to add. Must not be empty.

### war-room-create
Create war room
- `--add-observers` bool — When true, also invite members who were assigned or added as responders earlier but are no longer current responders.
- `--incident-id` string (required) — Incident ID (MongoDB ObjectID).
- `--integration-id` int64 (required) — IM integration ID with war room enabled; obtain it from 'POST /datasource/im/war-room-enabled/list'. Feishu, DingTalk, WeCom (self-built app only), and Slack are supported.
- `--member-ids` intSlice — Member IDs to invite into the group; every ID must be a valid member of the account.
- response: same shape as `get <chat_id>` above

### war-room-default-observers <incident-id>
Get war-room default observers
- `<incident-id>` (positional, required) string — Incident ID (MongoDB ObjectID).
- response: same shape as `default-observers <incident_id>` above

### war-room-delete
Delete war room
- `--chat-id` string — Chat ID of the war room to unlink, from 'POST /incident/war-room/list'. Required when 'unlink_only' is 'true' and must match the current war room; ignored otherwise.
- `--incident-id` string (required) — Incident ID (MongoDB ObjectID).
- `--integration-id` int64 (required) — IM integration ID; obtain it from 'POST /datasource/im/war-room-enabled/list'.
- `--unlink-only` bool — When true, only remove the link between the incident and the war room without dissolving the group. Allowed only for account owners and admins, only when the IM integration is disabled or deleted, and requires 'chat_id'.

### war-room-detail <chat-id>
Get war room detail
- `<chat-id>` (positional, required) string — Chat ID of the IM group hosting the war room; obtain it from 'POST /incident/war-room/list'.
- `--integration-id` int64 (required) — IM integration ID that hosts the war room.
- response: same shape as `get <chat_id>` above

### war-room-list <incident-id>
List war rooms
- `--for-create` bool — When 'true', return only 'exists' instead of 'items': whether the incident has any war room, on any integration and including ones whose integration is unavailable. 'integration_id' is ignored.
- `<incident-id>` (positional, required) string — Incident ID (MongoDB ObjectID).
- `--integration-id` int64 — Optional filter: only return war rooms for this IM integration.
- response: `{items: [...], exists}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: account_id (integer); chat_id (string); chat_name (string); created_at (string); created_by (integer); incident_id (string); integration_id (integer); integration_unavailable (boolean); plugin_type (string); share_link (string); status (string)

### work-item-assignees-reset <work-item-id>
Reset work item assignees
- `--assignee-ids` intSlice — Legacy alias for the replacement assignee set. Equivalent to 'assignees' with every entry 'type' 'person'. Mutually exclusive with 'assignees': sending both returns an error. An empty array clears all assignees.
- `--version` int64 (required) — The item's current 'version' (≥ 1) for optimistic locking.
- `<work-item-id>` (positional, required) string — Work item ID (opaque string, max 128 characters). (≤128 chars)
- body-only (`--data`): assignees (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: added_assignee_ids (array<integer>); idempotent_replay (boolean); item (object); removed_assignee_ids (array<integer>)

### work-item-complete <work-item-id>
Complete a work item
- `--idempotency-key` string (required) — Client-generated idempotency key (max 128 characters; letters, digits, '_', '-', '.', ':' only). (≤128 chars)
- `--target-status` string (required) — Target status. Must be 'done'; any other value is rejected. (≤64 chars) · enum: done
- `--version` int64 (required) — Current item version for optimistic locking. Must match the stored version.
- `<work-item-id>` (positional, required) string — Work item ID (opaque string, max 128 characters). (≤128 chars)
- response: same shape as `work-item-assignees-reset <work-item-id>` above

### work-item-convert <work-item-id>
Convert a work item to a follow-up
- `--idempotency-key` string (required) — Client-generated idempotency key (max 128 characters; letters, digits, '_', '-', '.', ':' only). (≤128 chars)
- `--target-status` string — Optional status to set on the converted follow-up; omitted or 'null' keeps the current status. Values: 'open' (not started), 'in_progress' (being worked on), 'done' (finished), 'cancelled' (no longer needed). (≤64 chars) · enum: open | in_progress | done | cancelled
- `--version` int64 (required) — The item's current 'version' (≥ 1) for optimistic locking.
- `<work-item-id>` (positional, required) string — Work item ID (opaque string, max 128 characters). (≤128 chars)
- response: same shape as `work-item-assignees-reset <work-item-id>` above

### work-item-create <incident-id>
Create a work item
- `--assignee-ids` intSlice — Legacy alias for the initial assignees. Equivalent to 'assignees' with every entry 'type' 'person'. Mutually exclusive with 'assignees': sending both returns an error. Assignees must be active members who can already read the anchor; assignment never grants access.
- `--description` string — Optional longer description (max 65,535 characters). (≤65535 chars)
- `--idempotency-key` string (required) — Client-generated idempotency key (max 128 characters; letters, digits, '_', '-', '.', ':' only). (≤128 chars)
- `<incident-id>` (positional, required) string — Incident ID (MongoDB ObjectID) the item is anchored to.
- `--item-type` string (required) — Work item type. - 'action': a to-do on an incident that is not closed yet; must not set 'post_mortem_id'. - 'follow_up': a post-mortem follow-up on a closed incident; 'post_mortem_id' is optional. · enum: action | follow_up
- `--post-mortem-id` string — Post-mortem ID (32-character hex string). Forbidden for 'action'. Optional for 'follow_up': when set, the incident must be linked to that report; when omitted, the incident's post-mortem is used if it exists.
- `--priority` string — Optional free-form priority, at most 64 characters. The console uses 'high', 'medium' and 'low'; any other string is stored as-is. (≤64 chars)
- `--status` string — Initial status. One of 'open', 'in_progress', 'done', 'cancelled'; defaults to 'open' when omitted or blank. (≤64 chars) · enum: open | in_progress | done | cancelled
- `--title` string (required) — Item title, at most 512 characters; leading and trailing spaces are trimmed and it must not be blank. (≤512 chars)
- body-only (`--data`): assignees (array<object>)
- response: single object (`data` unwrapped to the top level) — fields: added_assignee_ids (array<integer>); idempotent_replay (boolean); item (object)

### work-item-delete <work-item-id>
Delete a work item
- `--version` int64 (required) — The item's current 'version' (≥ 1) for optimistic locking.
- `<work-item-id>` (positional, required) string — Work item ID (opaque string, max 128 characters). (≤128 chars)
- response: same shape as `work-item-assignees-reset <work-item-id>` above

### work-item-list
List work items
- `--assignee-id` int64 — Restrict results to items assigned to this member ID. Listing by assignee alone requires being that member or an account owner or admin. Ignored when 'assignee_type' is 'ai_sre'.
- `--assignee-type` string — Filter by assignee type: 'person' or 'ai_sre'. 'ai_sre' returns items assigned to AI SRE (an AI caller uses this to list its own tasks) and does not require 'assignee_id'. 'person' together with 'assignee_id' restricts results to that member. Omitted with a positive 'assignee_id' means 'person'. · enum: person | ai_sre
- `--cursor` string — Opaque cursor from a previous response's 'next_cursor'. An invalid cursor returns 'InvalidParameter'.
- `--incident-id` string — Incident ID (MongoDB ObjectID). Also returns follow-ups anchored on the incident's post-mortem.
- `--item-type` string — Filter by work item type: 'action' action item, 'follow_up' post-mortem follow-up. · enum: action | follow_up
- `--limit` int64 — Page size. 0, negative or omitted means 50; values above 200 are treated as 200.
- `--post-mortem-id` string — Post-mortem ID (32-character hex string). Returns follow-ups bound to this post-mortem.
- response: `{items: [...], has_more, idempotent_replay, next_cursor}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: agent_session_id (string); agent_session_venue (string); assignee_ids (array<integer>); assignees (array<object>); converted_at_seconds (string); converted_by (integer); created_at_seconds (string); created_by (integer); description (string); incident_id (string); item_type (string); legacy_source_id (string); post_mortem_id (string); priority (string); source_kind (string); status (string); title (string); updated_at_seconds (string); updated_by (integer); version (integer); work_item_id (string)

### work-item-post-mortem-bind
Bind work items to a post-mortem
- `--idempotency-key` string (required) — Client-generated idempotency key (max 128 characters; letters, digits, '_', '-', '.', ':' only). (≤128 chars)
- `--incident-id` string (required) — Incident ID (MongoDB ObjectID) whose converted, unbound items are bound. It must be linked to 'post_mortem_id'.
- `--post-mortem-id` string (required) — Post-mortem ID (32-character hex string) to bind the follow-ups to.
- response: same shape as `work-item-list` above

### work-item-update <work-item-id>
Update a work item
- `--description` string — New description, at most 65,535 characters; '""' clears it. 'null' or omitted keeps the current value. (≤65535 chars)
- `--priority` string — New free-form priority, at most 64 characters; '""' clears it. 'null' or omitted keeps the current value. (≤64 chars)
- `--status` string — New status. 'null' or omitted keeps the current status. - 'open': not started. - 'in_progress': being worked on. - 'done': finished. - 'cancelled': no longer needed. · enum: open | in_progress | done | cancelled
- `--title` string — New title, at most 512 characters; trimmed and must not be blank. 'null' or omitted keeps the current title. (≤512 chars)
- `--version` int64 (required) — The item's current 'version' (≥ 1) for optimistic locking.
- `<work-item-id>` (positional, required) string — Work item ID (opaque string, max 128 characters). (≤128 chars)
- response: same shape as `work-item-assignees-reset <work-item-id>` above

<!-- GENERATED:incident END -->

## Status / severity values

- **progress** (`--progress` filter): `Triggered` → `Processing` → `Closed`
- **severity** (`--severity` filter / `--severity` on create/update/reset): `Critical` · `Warning` · `Info`
- `ack` moves Triggered → Processing. `close`/`resolve` move any state → Closed. `reopen` moves Closed → Triggered.

## Gotchas

- **24-char `incident_id` vs 6-char `num`**: most positional-id verbs (`ack`, `close`, `resolve`, `alerts`, `timeline`, `merge`, `reassign`, `comment`, `reset`, …) require the full ObjectID. Passing a 6-char num to any of them 400s. Use `incident info --num <num>` to resolve, or `incident list --query <num>` and read `incident_id`. **Exception: `detail` and `get` accept either form** — a 6-char num auto-resolves against the last 30 days via `/incident/list`; a miss errors `no incident with short id ... in the last 30 days`, and multiple matches list full-id candidates to disambiguate.
- **`similar` only works on channel-backed incidents** (those with a real `channel_id`). Manually created incidents with no channel return HTTP 400 "Channel not found" — this is expected, not transient. Fall back to `incident list --query "<keywords>"` for text search.
- **`update` vs `reset`**: `update <id>` edits title/description/severity/custom fields. `reset <incident-id>` additionally supports `--impact`, `--root-cause`, `--resolution` (the AI narrative fields). Use `reset` for post-incident write-back.
- **If `list` returns a `total`, use it instead of page-walking.** For "how many incidents are Triggered / Processing / Closed", run one filtered `incident list --progress <bucket> ...` per bucket and read the returned `total`. Do not fetch page 1/2/3 just to derive counts the server already computed.
- **Search with `--query`, don't substring-match `title` from list output.** A local `jq test()` / `contains()` over `title` only sees the pages you fetched, so it can miss rows that really do match. `--query` is a server-side full-text search over title/labels/content — it covers every incident in the window, and is cheaper than pulling pages to filter locally. (It also resolves a 24-char `incident_id` or 6-char `num` to a direct lookup.)
- **Use `--fields` to keep list scans compact.** When the goal is to identify matching incidents or collect IDs/numbers/titles, project only the needed columns first, then fetch one target incident with `detail` / `alerts` / `timeline`. Keep `num` and `detail_url` in any projection or `grep`: a later sentence can link an incident only from a page URL that stayed in the output.
- **`list` window cap**: `--since`/`--until` window must be < 31 days; `--limit` max 100. Empty result is authoritative — do not widen filters or retry.
- **`get` has no time-window flags**: `get <id> [<id2>...]` takes one or more incident IDs, not a window — it has no `--since`, `--until`, `--start-time`, or `--end-time` at all, so passing one errors as an unknown flag rather than filtering; use `list` for time-range filtering.
- **`merge` is irreversible**: source incidents are absorbed into target permanently. Always list and confirm both IDs before running.
- **`remove --force`** bypasses the interactive confirmation prompt — never pass `--force` unless the user has explicitly said so.
- **`assign` needs `--data` for the nested `assigned_to` object** (either `person_ids` or `escalate_rule_id`). Pass member IDs from `member list` in the API field: `--data '{"incident_ids":["<id>"],"assigned_to":{"person_ids":[101]}}'`. `reassign <id> --person <ids>` is simpler for direct member assignment.
- **Responders live in the `responders` array on `detail` / `get` / `list` records — names come resolved, no `member list` join needed.** Canonical extraction: `flashduty incident detail <id> --json | jq -r '.responders[] | "\(.person_name) <\(.email)>"'`. On `get` the same array sits one level down because `get` prints a top-level array: `jq -r '.[0].responders[] | ...'`. Each responder object carries `person_id`, `person_name` (server-resolved display name), `email`, `assigned_at`, `acknowledged_at` (`0` until acknowledged), and `as` (role label). Selection trap: `list --fields` and `detail --fields` project only what you name — include `responders` in the list or the key is absent (absent ≠ empty). In plain-text mode both `detail` and single-id `get` already print a `Responders: name1, name2` line.

## Worked example

```bash
# Start: a prod alert paged out; you have the 6-char num "A3F9B1" from Slack.
# Step 1: resolve the num to full id and get AI summary in one call.
flashduty incident info --num A3F9B1 --output-format toon

# Step 2: acknowledge so teammates see it's being handled.
flashduty incident ack <incident-id>

# Step 3: after fix, resolve with context.
flashduty incident resolve <incident-id> \
  --root-cause "Misconfigured health-check threshold after deploy" \
  --resolution "Reverted threshold; all pods healthy."
```
