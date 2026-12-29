# flashduty template — command card

Prereq: `SKILL.md` read. Read verbs are free. `create`, `update`, `delete` mutate account-wide notification templates — confirm before running. `delete <template-id>` is **irreversible**.

**`update` writes only the fields you send.** A channel you omit keeps its current
content; a channel you send as an empty string is cleared. So a one-channel edit sends one
channel — but read the clearing caveat under Gotchas before you try to empty one.

## Route here when

"通知模板 / 消息模板 / 告警通知格式 / 飞书模板 / Slack 模板 / 邮件模板 / template CRUD / custom template / preview notification / validate template" → **template**. NOT `channel` (channel = escalation policy routing; template = the rendered text/card body). The key ID is **`template_id`** (string), returned by `list` or `create`.

## Intent → verb

| want | verb |
|---|---|
| list all custom templates | `list` |
| detail of one template | `info <template-id>` |
| create a new template | `create` |
| update an existing template | `update <template-id>` |
| delete a template | `delete <template-id>` |
| see the built-in preset for a channel | `get-preset` |
| validate + preview a template file | `validate` |
| render inline template content against incident data | `preview` |
| browse available Go template variables | `variables` |
| browse Sprig / custom template functions | `functions` |

## Hot flow — customize and deploy a channel template

```bash
# 1. Fetch the built-in preset as a starting point (channel enum below)
flashduty template get-preset --channel feishu --output-format toon

# 2. Save the source, edit in an editor, then validate from file
flashduty template validate --channel feishu --file ./feishu.tpl

# 3. Preview with a real incident for realistic rendering (no file — inline content)
flashduty template preview \
  --type feishu \
  --content "$(cat ./feishu.tpl)" \
  --incident-id <incident-id>

# 4. Create the template (template-name unique per account)
flashduty template create \
  --template-name "Critical-Feishu-v2" \
  --feishu "$(cat ./feishu.tpl)" \
  --team-id 0

# 5. Verify
flashduty template info <template-id> --output-format toon
```

## Hot flow — change one channel on an existing template

`update` patches, so you send only the channel you are changing. What still bites is the
*body*: carry it with `jq --rawfile` and `--data -`, never through `"$(...)"`.

```bash
T=<template-id>          # POSITIONAL on update/info/delete; --template-name always required

# 1. Pull the current source of the channel you are changing
flashduty template info "$T" --json > /tmp/tpl.json
jq -r '.feishu_app' /tmp/tpl.json > /tmp/feishu_app.tpl
#    …edit /tmp/feishu_app.tpl…

# 2. Preview the edited source against a REAL incident before writing
jq -n --rawfile c /tmp/feishu_app.tpl \
  '{type:"feishu_app", content:$c, incident_id:"<incident-id>"}' \
  | flashduty template preview --data -

# 3. Write that one channel. NEVER move the body through "$(...)": command substitution
#    strips every trailing newline, so a body ending in a blank line is silently shortened.
jq -n --rawfile feishu_app /tmp/feishu_app.tpl \
  --arg t "$T" --arg n "<template-name>" \
  '{template_id:$t, template_name:$n, feishu_app:$feishu_app}' \
  | flashduty template update --data -

# 4. Verify the body round-tripped byte-for-byte — cmp catches a silent truncation that
#    "the field is still non-empty" would not.
flashduty template info "$T" --json | jq -r '.feishu_app' | cmp - /tmp/feishu_app.tpl \
  && echo "round-trip OK"
```

Every channel you did not name is untouched — that is the server contract now, not luck.
Verify the body you wrote anyway: `cmp` is what separates "wrote the right bytes" from
"wrote something non-empty".

<!-- GENERATED:template START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### create
Create a template
- `--description` string — Free-form description. Up to 500 characters. (≤500 chars)
- `--dingtalk` string — DingTalk robot message template source.
- `--dingtalk-app` string — DingTalk app message template source.
- `--dingtalk-app-war-room-enabled` bool — Show the Create War Room button on DingTalk app cards.
- `--email` string — Email body template source (Go 'html/template' syntax).
- `--feishu` string — Feishu robot message template source.
- `--feishu-app` string — Feishu app message template source.
- `--feishu-app-card-v2-preserve-blank-lines` bool — Keep blank lines in the body of Feishu app card v2 messages.
- `--feishu-app-card-v2-table-enabled` bool — Render Markdown tables in the 'feishu_app' content as native Feishu card tables.
- `--feishu-app-war-room-enabled` bool — Show the Create War Room button on Feishu app cards.
- `--incident-card-closed-action-apps` stringSlice — IM apps whose closed-incident cards keep the custom action buttons. Supported values: 'feishu_app', 'dingtalk_app', 'wecom_app', 'slack_app', 'teams_app', 'zoom_app'. An empty list hides the buttons on every app. · enum: feishu_app | dingtalk_app | wecom_app | slack_app | teams_app | zoom_app
- `--slack` string — Slack robot message template source.
- `--slack-app` string — Slack app message template source.
- `--slack-app-war-room-enabled` bool — Show the Create War Room button on Slack app cards.
- `--sms` string — SMS template source (Go 'text/template' syntax).
- `--team-id` int64 — Owning team ID from 'POST /team/list'; '0' (default) means account-wide. A non-zero ID must be an existing team.
- `--teams-app` string — Microsoft Teams app message template source.
- `--teams-app-war-room-enabled` bool — Whether Microsoft Teams app cards sent with this template carry the Create War Room button. Defaults to 'false'.
- `--telegram` string — Telegram bot message template source.
- `--template-name` string (required) — Template name, 1–39 characters, unique among the account's non-deleted templates and different from the built-in preset template's name in every supported language. (1-39 chars)
- `--voice` string — Voice call script template source.
- `--wecom` string — WeCom robot message template source.
- `--wecom-app` string — WeCom app message template source.
- `--wecom-markdown-v2-enabled` bool — Send WeCom robot notifications as 'markdown_v2' messages instead of plain markdown. While enabled, the rendered 'wecom' content must be at most 4,096 bytes.
- `--zoom` string — Zoom bot message template source.
- `--zoom-app` string — Zoom app message template source.
- `--zoom-app-war-room-enabled` bool — Whether Zoom app cards sent with this template carry the Create War Room button. Defaults to 'false'.
- body-only (`--data`): incident_card_footers (any); incident_card_hidden_fields (object); incident_card_inline_actions (object)
- response: single object (`data` unwrapped to the top level) — fields: template_id (string); template_name (string)

### delete <template-id>
Delete a template
- `<template-id>` (positional, required) string — Target template ID. Pass '6321aad26c12104586a88916' to address the built-in preset.

### functions
List available template functions
- `--type` string

### get-preset
Get the preset template for a channel
- `--channel` string
- response: single object (`data` unwrapped to the top level) — fields: account_id (integer); created_at (string); creator_id (integer); deleted_at (string); description (string); dingtalk (string); dingtalk_app (string); dingtalk_app_war_room_enabled (boolean); email (string); feishu (string); feishu_app (string); feishu_app_card_v2_preserve_blank_lines (boolean); feishu_app_card_v2_table_enabled (boolean); feishu_app_war_room_enabled (boolean); incident_card_closed_action_apps (array<string>); incident_card_footers (any); incident_card_hidden_fields (object); incident_card_inline_actions (object); slack (string); slack_app (string); slack_app_war_room_enabled (boolean); sms (string); status (string); team_id (integer); teams_app (string); teams_app_war_room_enabled (boolean); telegram (string); template_id (string); template_name (string); updated_at (string); updated_by (integer); voice (string); wecom (string); wecom_app (string); wecom_markdown_v2_enabled (boolean); zoom (string); zoom_app (string); zoom_app_war_room_enabled (boolean)

### info <template-id>
Get template detail
- `<template-id>` (positional, required) string — Target template ID. Pass '6321aad26c12104586a88916' to address the built-in preset.
- response: same shape as `get-preset` above

### list
List templates
- `--asc` bool — Sort ascending when 'true'; defaults to newest first.
- `--creator-id` int64 — Filter by creator member ID; obtain member IDs from 'POST /member/list'.
- `--is-my-team` bool — When 'true', only templates of teams the caller belongs to are returned. If 'team_ids' is also sent, only teams in both lists are kept. When they share no team, or the caller belongs to no team, the result is empty.
- `--limit` int64 — Page size. Capped at 100. (1-100)
- `--orderby` string — Sort field: 'created_at' (default, creation time) or 'updated_at' (last update time). · enum: created_at | updated_at
- `--page` int64 — Page number, starting at 1. (min 1)
- `--query` string — Case-insensitive keyword search over 'template_name'. The text is split into words, and the name must contain every word, also inside a longer word; a word with a symbol must appear as written, and the text is never a regular expression. '|' separates up to 5 alternatives, and a template matching any one of them is returned. At most 200 characters.
- `--search-after-ctx` string
- `--team-ids` intSlice — Return only templates of these team IDs (from 'POST /team/list'); '0' selects account-wide templates. Empty or omitted applies no team filter. See 'is_my_team' for how the two combine.
- response: `{items: [...], has_next_page, total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: account_id (integer); created_at (string); creator_id (integer); deleted_at (string); description (string); dingtalk (string); dingtalk_app (string); dingtalk_app_war_room_enabled (boolean); email (string); feishu (string); feishu_app (string); feishu_app_card_v2_preserve_blank_lines (boolean); feishu_app_card_v2_table_enabled (boolean); feishu_app_war_room_enabled (boolean); incident_card_closed_action_apps (array<string>); incident_card_footers (any); incident_card_hidden_fields (object); incident_card_inline_actions (object); slack (string); slack_app (string); slack_app_war_room_enabled (boolean); sms (string); status (string); team_id (integer); teams_app (string); teams_app_war_room_enabled (boolean); telegram (string); template_id (string); template_name (string); updated_at (string); updated_by (integer); voice (string); wecom (string); wecom_app (string); wecom_markdown_v2_enabled (boolean); zoom (string); zoom_app (string); zoom_app_war_room_enabled (boolean)

### preview
Preview template
- `--content` string — Template source to render for the channel 'type'. Empty or omitted previews the channel's built-in preset content. Ignored for 'push'.
- `--feishu-app-card-v2-preserve-blank-lines` bool — Keep blank lines in the body of the Feishu app card v2 preview.
- `--feishu-app-card-v2-table-enabled` bool — Render Markdown tables in 'feishu_app' content as native Feishu card tables, as the template setting of the same name does.
- `--incident-card-closed-action-apps` stringSlice — IM apps whose closed-incident cards keep the custom action buttons in the preview. Supported values: 'feishu_app', 'dingtalk_app', 'wecom_app', 'slack_app', 'teams_app', 'zoom_app'. Omitted uses the template's stored value; an empty list hides the buttons on every app. · enum: feishu_app | dingtalk_app | wecom_app | slack_app | teams_app | zoom_app
- `--incident-id` string — Incident whose data is rendered (non-zero 24-character hex ID from '/incident/list'); must exist in the account, otherwise 'InvalidParameter'. When omitted or empty ('""'), a mock incident is used.
- `--preview-stage` string — Lifecycle stage used for the built-in mock incident preview; ignored when 'incident_id' is non-empty (any string is accepted and ignored for real incidents). When 'incident_id' is omitted or empty, pass '""' or one of the six mock stages (any other non-empty value returns 'InvalidParameter'): - 'triggered': incident just fired with no comments yet. - 'acked': incident acknowledged. - 'ai_comment': AI SRE posted an investigation comment. - 'normal_comment': a responder posted a regular comment after AI SRE. - 'typed_comment': a responder posted a custom-typed comment. - 'closed': incident closed.
- `--type` string (required) — Channel to preview; other values return 'InvalidParameter'. - 'email': email body (HTML template). - 'sms', 'voice': SMS text and voice call script. - 'push': mobile app push (fixed content; 'content' is ignored). - 'dingtalk', 'wecom', 'feishu', 'zoom', 'telegram', 'slack': robot (webhook) messages. - 'feishu_app', 'dingtalk_app', 'wecom_app', 'slack_app', 'teams_app', 'zoom_app': IM app cards. · enum: email | sms | voice | push | dingtalk | wecom | feishu | zoom | telegram | slack | feishu_app | dingtalk_app | wecom_app | slack_app | teams_app | zoom_app
- `--wecom-markdown-v2-enabled` bool — Preview 'wecom' content as a 'markdown_v2' message, as the template setting of the same name does (size limit 4,096 bytes).
- body-only (`--data`): incident_card_footers (any); incident_card_hidden_fields (object); incident_card_inline_actions (object)
- response: single object (`data` unwrapped to the top level) — fields: blocks (array<object>); card (object); content (string); message (string); notices (array<object>); size_bytes (integer); size_limit_bytes (integer); success (boolean)

### update <template-id>
Update a template
- `--description` string — Free-form description. Up to 500 characters. Omit to keep the current content; send an empty string to clear it. (≤500 chars)
- `--dingtalk` string — DingTalk robot message template source. Omit to keep the current content; send an empty string to clear it.
- `--dingtalk-app` string — DingTalk app message template source. Omit to keep the current content; send an empty string to clear it.
- `--dingtalk-app-war-room-enabled` bool — When set, show or hide the Create War Room button on DingTalk app cards. Omit to keep the existing setting.
- `--email` string — Email body template source (Go 'html/template' syntax). Omit to keep the current content; send an empty string to clear it.
- `--feishu` string — Feishu robot message template source. Omit to keep the current content; send an empty string to clear it.
- `--feishu-app` string — Feishu app message template source. Omit to keep the current content; send an empty string to clear it.
- `--feishu-app-card-v2-preserve-blank-lines` bool — When set, keep or drop blank lines in the body of Feishu app card v2 messages. Omit to keep the existing setting.
- `--feishu-app-card-v2-table-enabled` bool — Render Markdown tables in the 'feishu_app' content as native Feishu card tables. Omit to keep the current setting.
- `--feishu-app-war-room-enabled` bool — When set, show or hide the Create War Room button on Feishu app cards. Omit to keep the existing setting.
- `--incident-card-closed-action-apps` stringSlice — Replaces the retained-app list when sent. Supported values: 'feishu_app', 'dingtalk_app', 'wecom_app', 'slack_app', 'teams_app', 'zoom_app'. Omit the field to leave it unchanged. · enum: feishu_app | dingtalk_app | wecom_app | slack_app | teams_app | zoom_app
- `--slack` string — Slack robot message template source. Omit to keep the current content; send an empty string to clear it.
- `--slack-app` string — Slack app message template source. Omit to keep the current content; send an empty string to clear it.
- `--slack-app-war-room-enabled` bool — When set, show or hide the Create War Room button on Slack app cards. Omit to keep the existing setting.
- `--sms` string — SMS template source (Go 'text/template' syntax). Omit to keep the current content; send an empty string to clear it.
- `--team-id` int64 — Team scope. 0 for account-wide. Omit to keep the template's current team.
- `--teams-app` string — Microsoft Teams app message template source. Omit to keep the current content; send an empty string to clear it.
- `--teams-app-war-room-enabled` bool — When set, show or hide the Create War Room button on Microsoft Teams app cards. Omit to keep the existing setting.
- `--telegram` string — Telegram bot message template source. Omit to keep the current content; send an empty string to clear it.
- `<template-id>` (positional, required) string — Target template ID; obtain it from 'POST /template/list'.
- `--template-name` string (required) — Template name, 1–39 characters. Required and written on every call; must not be used by another template. (1-39 chars)
- `--voice` string — Voice call script template source. Omit to keep the current content; send an empty string to clear it.
- `--wecom` string — WeCom robot message template source. Omit to keep the current content; send an empty string to clear it.
- `--wecom-app` string — WeCom app message template source. Omit to keep the current content; send an empty string to clear it.
- `--wecom-markdown-v2-enabled` bool — Send WeCom robot notifications as 'markdown_v2' messages instead of plain markdown. While enabled, the rendered 'wecom' content must be at most 4,096 bytes. Omit to keep the current setting.
- `--zoom` string — Zoom bot message template source. Omit to keep the current content; send an empty string to clear it.
- `--zoom-app` string — Zoom app message template source. Omit to keep the current content; send an empty string to clear it.
- `--zoom-app-war-room-enabled` bool — When set, show or hide the Create War Room button on Zoom app cards. Omit to keep the existing setting.
- body-only (`--data`): incident_card_footers (any); incident_card_hidden_fields (object); incident_card_inline_actions (object)

### validate
Validate and preview a template
- `--channel` string
- `--file` string
- `--incident` string
- response: same shape as `preview` above

### variables
List available template variables
- `--category` string

<!-- GENERATED:template END -->

## Channel identifiers (load-bearing — wrong value 400s)

`--channel` / `--type` values (both flags use the same enum):

`dingtalk` · `dingtalk_app` · `email` · `feishu` · `feishu_app` · `slack` · `slack_app` · `sms` · `teams_app` · `telegram` · `wecom` · `wecom_app` · `zoom` · `zoom_app`

Note: `create` / `update` flags use **hyphenated** names (`--dingtalk-app`, `--feishu-app`, `--slack-app`, `--wecom-app`, `--teams-app`, `--zoom-app`). `get-preset` / `validate` / `preview` use **underscored enum values** (`dingtalk_app`, `feishu_app`, `zoom_app` …).

## Incident card footers (`incident_card_footers`)

Pass `incident_card_footers` as a JSON object via `--data` (or `--data -`) on `create`, `update`, and `preview`:

- **Supported IM app keys (5 only)**: `feishu_app`, `dingtalk_app`, `slack_app`, `teams_app`, `zoom_app` (`wecom_app` is not supported and rejected with `InvalidParameter`).
- **Per-channel object**:
  - `mode` (required): `latest` (default latest activity), `pinned_comment` (pin latest matching comment, falling back to latest activity until matched), or `hidden` (hide the footer activity line without affecting system banners, buttons, or chat replies).
  - `pin_ai_sre` (optional bool): when `mode` is `pinned_comment`, whether AI SRE comments can be pinned; send explicit `false` to exclude AI SRE comments.
  - `pin_comment_type_ids` (optional string array, max 10): non-zero 24-character hex custom comment type ObjectIDs belonging to the account.
  - `keep_latest_activity` (optional bool, default `false`): when `mode` is `pinned_comment`, also display one latest activity line below a divider (auto-deduplicated when identical to the pinned comment).
- **`update` semantics**: omit `incident_card_footers` or pass `null` to leave it unchanged; pass `{}` to clear all channels; pass a non-empty object to replace the stored map as a whole.
- **`preview` mock stages**: when `incident_id` is omitted, `--preview-stage` selects the built-in mock lifecycle stage (`triggered`, `acked`, `ai_comment`, `normal_comment`, `typed_comment`, `closed`).

## Gotchas

- **`info`, `update`, `delete` take `<template-id>` as a positional first argument** — pass it bare, not as `--template-id`. `create`, `list`, `preview`, `validate`, `get-preset`, `functions`, `variables` take all inputs as flags.
- **`update` is a partial update: omitting a field leaves it alone.** The server writes
  only what the request contains, so naming one channel rewrites that channel and nothing
  else. All 14 channel-content fields plus `description`, `team_id`,
  `feishu_app_card_v2_table_enabled`, `incident_card_hidden_fields`, and
  `incident_card_footers` behave this way.
  (`status` is not part of `update`'s request at all — it moves only through the separate
  enable/disable endpoints, which the CLI does not expose — so `update` can never change
  it.) `--template-name` is still required on every update even when unchanged.
- **To CLEAR a channel you must send it as an explicit empty string** — omitting it now
  means "keep", not "clear". `--dingtalk-app ''` is the intent, but a flag set to the empty
  string was dropped before it reached the wire in `flashduty` **older than v1.4.2**, which
  makes clearing a silent no-op on those builds. Check `flashduty --version` first; if it is
  older, clear via `--data` with the field spelled out — `--data '{"template_id":"…",
  "template_name":"…","dingtalk_app":""}'` — and confirm with `info --json` that the
  channel actually went empty.
- **Never move a template body through `"$(cat …)"` or `"$(jq -r …)"`.** Bash command
  substitution strips *all* trailing newlines, so a body that legitimately ends in a blank
  line is written back shortened — and a check that only asks which fields are non-empty
  cannot see it, because the field is still non-empty. Carry bodies with `jq --rawfile`
  and write with `--data -`, as the hot flow does.
- **`--feishu-app-card-v2-table-enabled` uses pointer semantics on `update`** — unlike the plain string channel-content flags, it patches the table-rendering setting only when the flag is explicitly passed; omit it to leave the existing setting untouched. It is a plain bool on `create` (no prior setting to preserve).
- **`list` returns every channel's full template source for every row** — a few dozen
  templates blow past a tool-output cap in one call. Never render it directly: go to a
  file and project. `flashduty template list --limit 100 --json > /tmp/tpl_list.json && jq -r
  '.items[] | [.template_id, .template_name, .team_id] | @tsv' /tmp/tpl_list.json`.
- **`delete` is permanent.** The built-in preset (`template_id = 000000000000000000000001`) can be addressed by that sentinel ID in `info` and `delete` — don't delete it.
- **`validate` reads from a local `--file`; `preview` takes inline `--content`.** They are complementary: `validate` gives size-vs-limit diagnostics; `preview` renders against real or mock incident data.
- **`email` uses `html/template` syntax; `sms` and `voice` use `text/template`** — auto-escaping rules differ. Don't mix them.
- **`functions --type` values**: `custom`, `sprig`, or `all`. **`variables --category` values**: `core`, `time`, `people`, `alerts`, `labels`, `context`, `notification`, `post_incident`.

## Worked example

```bash
# Browse variables available in templates, then validate a draft
flashduty template variables --category core --output-format toon
flashduty template validate --channel slack --file ./slack-draft.tpl --incident <incident-id>
# On success, create it
flashduty template create --template-name "Ops-Slack-Alert" --slack "$(cat ./slack-draft.tpl)"
# → returns template_id; assign it to a channel in the escalation policy UI.
```
