# flashduty channel — command card

Prereq: `SKILL.md` read. Read verbs are free; `create`, `update`, `delete`, `disable`, `enable` mutate state — confirm before acting. `delete` is **irreversible**.

## Route here when

"协作空间 / 频道 / 渠道 / 告警分组 / channel / collaboration space / alert grouping / flapping" → **channel**, NOT `incident` (incidents live _inside_ a channel) or `alert` (alerts are routed _into_ a channel). **`协作空间` (collaboration space) IS the `channel` API noun** — a naive translation would be "频道", but Flashduty's product surfaces it as 协作空间. Key ID: **`channel-id` (int)** from `channel list`.

Dedicated integrations owned by a channel use `channel integration-*`; read `reference/integration.md` to choose between dedicated and public integrations and check their different permissions.

Rules INSIDE a channel have their own cards: escalation / 分派策略 → `reference/escalation.md`; silence / inhibit / drop (静默 / 抑制 / 丢弃 / 降噪) → `reference/noise.md`.

**Flashcat workspace exception.** When the user asks whether a "空间" is healthy, red/green, or specifically mentions **灭火图 / firemap**, do not assume they mean a Flashduty channel. In that context, "空间" may be a **Flashcat workspace**, and the answer must come from the Flashcat/firemap surface rather than channel incident stats. If you first resolved a name as a Flashduty `channel-id` and later resolve the same visible name as a Flashcat `workspace-id`, **do not silently switch** — tell the user these are different objects and state which ID/surface each conclusion uses.

## Intent → verb

| want | verb |
|---|---|
| list all channels (with team/name filter) | `list` |
| channel detail | `info <channel-id>` |
| batch fetch channels | `infos <channel-id> [id2 ...]` |
| create a channel | `create` |
| rename / reconfigure a channel | `update <channel-id>` |
| disable / re-enable a channel | `disable <channel-id>` / `enable <channel-id>` |
| delete a channel | `delete <channel-id>` |
| escalation rules (分派策略) | `reference/escalation.md` |
| silence / inhibit / drop rules (降噪) | `reference/noise.md` |

## Hot flow — create a channel

```bash
# 1. find owning team-id (from `flashduty team list --output-format toon`)
flashduty channel list --output-format toon
# 2. create the channel (no positional; --channel-name and --team-id are required)
flashduty channel create --channel-name "production-api" --team-id <team-id> \
  --auto-resolve-timeout 3600 --auto-resolve-mode trigger
# → returns channel_id; next, add an escalation rule so incidents page someone:
#   see reference/escalation.md
```

<!-- GENERATED:channel START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### create
Create channel
- `--auto-resolve-mode` string — How the auto-resolve timer runs. 'trigger' (default) starts the timer once when the incident is triggered; 'update' restarts it whenever a new alert merges into the incident. · enum: trigger | update
- `--auto-resolve-timeout` int64 — Auto-resolve timeout in seconds. 0 disables auto-resolve. Max 30 days. (0-2592000)
- `--channel-name` string (required) — Channel name, 1–59 characters, unique within the account. Must not contain a comma or start or end with whitespace. (1-59 chars)
- `--description` string — Free-form description. Up to 500 characters. (≤500 chars)
- `--disable-auto-close` bool — Disable automatic incident closing.
- `--disable-outlier-detection` bool — Disable outlier incident detection.
- `--is-external-report-enabled` bool — When true, external reporters can file incidents into this channel, and the response carries the generated 'external_report_token'.
- `--is-private` bool — When true, the channel is visible only to its managing teams.
- `--managing-team-ids` intSlice — Additional teams that can manage the channel. Up to 3 entries.
- `--plugin-ids` intSlice — Integration type IDs (the 'plugin_id' shown on integrations returned by 'POST /integration/list'). For each ID, a channel-exclusive integration of that type is created, named after the type. An unknown ID returns 'InvalidParameter'. At most 50 items per request; split larger sets into several calls. Duplicates are ignored.
- `--team-id` int64 (required) — Owning team ID; obtain it from 'POST /team/list'. Required and must exist.
- body-only (`--data`): escalate_rule (object); event_group (object); flapping (object); group (object)
- response: single object (`data` unwrapped to the top level) — fields: channel_id (integer); channel_name (string); external_report_token (string)

### delete <channel-id>
Delete channel
- `<channel-id>` (positional, required) int64 — Channel ID; obtain it from 'POST /channel/list'.

### disable <channel-id>
Disable channel
- `<channel-id>` (positional, required) int64 — Channel ID; obtain it from 'POST /channel/list'.

### enable <channel-id>
Enable channel
- `<channel-id>` (positional, required) int64 — Channel ID; obtain it from 'POST /channel/list'.

### inbound-route-list <channel-id>
List shared integration routes into a channel
- `<channel-id>` (positional, required) int64 — Collaboration space whose incoming shared-integration routes to list.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: integration_id (integer); integration_name (string); integration_status (string); matched (array<object>); other_cases (array<object>); plugin_type (string); plugin_type_name (string); route_updated_at (string); route_version (integer); total_cases (integer)

### info <channel-id>
Get channel detail
- `<channel-id>` (positional, required) int64 — ID of the channel to query; obtain it from 'POST /channel/list'.
- response: single object (`data` unwrapped to the top level) — fields: account_id (integer); active_incident_highest_severity (string); auto_resolve_mode (string); auto_resolve_timeout (integer); channel_id (integer); channel_name (string); created_at (string); creator_id (integer); creator_name (string); deleted_at (string); description (string); disable_auto_close (boolean); disable_outlier_detection (boolean); event_group (object); external_report_token (string); flapping (object); group (object); is_external_report_enabled (boolean); is_private (boolean); is_starred (boolean); last_incident_at (string); managing_team_ids (array<integer>); progress_to_incident_cnts (object); status (string); team_id (integer); team_name (string); updated_at (string)

### infos <channel-id> [<id2>...]
Batch get channels
- `<channel-ids>` (positional, required) intSlice — Channel IDs to look up. Up to 1000.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: channel_id (integer); channel_name (string); status (string)

### list
List channels
- `--asc` bool
- `--channel-ids` int64Slice
- `--channel-name` string
- `--fields` string
- `--is-brief` bool
- `--is-my-created` bool
- `--is-my-managed` bool
- `--is-my-starred` bool
- `--is-my-team` bool
- `--limit` int
- `--name` string
- `--orderby` string
- `--page` int
- `--team-ids` int64Slice
- response: TOP-LEVEL array — pipe `--json | jq '.[]'` (NOT `.items[]`) — fields: account_id (integer); active_incident_highest_severity (string); auto_resolve_mode (string); auto_resolve_timeout (integer); channel_id (integer); channel_name (string); created_at (string); creator_id (integer); creator_name (string); deleted_at (string); description (string); disable_auto_close (boolean); disable_outlier_detection (boolean); event_group (object); external_report_token (string); flapping (object); group (object); is_external_report_enabled (boolean); is_private (boolean); is_starred (boolean); last_incident_at (string); managing_team_ids (array<integer>); progress_to_incident_cnts (object); status (string); team_id (integer); team_name (string); updated_at (string)

### update <channel-id>
Update channel
- `--auto-resolve-mode` string — How the auto-resolve timer runs: 'trigger' starts it once when the incident is triggered, 'update' restarts it whenever a new alert merges in. Applied only together with 'auto_resolve_timeout'; if 'auto_resolve_timeout' is sent without it, the mode resets to 'trigger'. · enum: trigger | update
- `--auto-resolve-timeout` int64 — Auto-resolve timeout in seconds. 0 disables auto-resolve. Max 30 days. (0-2592000)
- `<channel-id>` (positional, required) int64 — ID of the channel to update; obtain it from 'POST /channel/list'.
- `--channel-name` string — New channel name, 1–59 characters, unique within the account. A changed name must not contain a comma or start or end with whitespace. Omit or pass 'null' to keep the current name. (1-59 chars)
- `--description` string — New description. Up to 500 characters. (≤500 chars)
- `--disable-auto-close` bool — Disable automatic incident closing.
- `--disable-outlier-detection` bool — Disable outlier incident detection.
- `--is-external-report-enabled` bool — 'true' enables external reporting and generates a new token, returned in the response (any previous token stops working); 'false' disables it and clears the token.
- `--is-private` bool — When true, the channel is visible only to its managing teams.
- `--managing-team-ids` intSlice — Replaces the additional managing teams, up to 3; every ID must exist. Pass '[]' to remove them all; omit to keep the current list.
- `--team-id` int64 — New owning team ID; obtain it from 'POST /team/list'. Must exist. Omit or pass 'null' to keep the current team.
- body-only (`--data`): event_group (object); flapping (object); group (object)
- response: single object (`data` unwrapped to the top level) — fields: external_report_token (string)

<!-- GENERATED:channel END -->

## Key concepts

- **`--auto-resolve-mode`** enum: `trigger` (timer resets on each new alert trigger) | `update` (timer resets on any alert update).
- **Alert grouping `group.method`**: `i` = intelligent (embedding similarity), `p` = pattern (label equality), `n` = none. **`group.time_window` is in minutes** (default cap 1440 = 24h; extended accounts may allow up to 43200 = 30 days). Set via `--data` on `create`/`update`:

  ```bash
  --data '{"group":{"method":"p","equals":[["labels.service","labels.env"]],"time_window":30}}'
  ```

  **Every entry in `equals` (and in `i_keys`, and in each `cases[].equals`) must
  be either one of the three built-in fields — `title`, `description`,
  `severity` — or a label written with its `labels.` prefix.** A bare label name
  is rejected: `equals: [["service"]]` returns `equal service is not supported`
  (400). This is the most common way a grouping update fails, and it bites
  hardest right after `flashduty enrichment upsert` creates a new label — the label
  exists, but it is `labels.<name>` here, never the bare name.

Escalation, silence, inhibit and unsubscribe rules live on their own cards: `reference/escalation.md` and `reference/noise.md`.

## Gotchas

- **`channel-id` can be passed positionally or via `--channel-id` — both work** on every verb of this card (`info`, `infos`, `update`, `delete`, `disable`, `enable`). The fence heading `### verb <channel-id>` shows the shorter positional form; the flag is an equally valid alternative, and if both are given the flag value wins.
- **`channel create` requires `--channel-name` and `--team-id`** even though they are not marked `required` in the flag list — the server rejects the request without them.
- **`--plugin-ids` subscribes integrations that already exist.** Public integration creation, configuration, and inbound keys are available through the `integration` commands; read `reference/integration.md`. Channel-owned dedicated integrations are outside that public API surface and are managed in the console. `channel info` reports the channel's own fields, not integration credentials.
- **`delete` on a channel is irreversible** — all rules within it (escalation, silence, inhibit, drop) are also removed. Confirm the `channel-id` against `list` before proceeding.
