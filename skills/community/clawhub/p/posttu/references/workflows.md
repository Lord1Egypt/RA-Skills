# Simple Automations & Workflows Reference

Covers 10 **Simple Automations** tools (`/api/v1/automations/*`) and 18 **workflow** tools (`/api/v1/workflow/*`) through MCP and REST.

For automatic clipping of future publications, see [Clipper](clipper.md). Use `list_clipper_rules`, `preview_clipper_rule` and `save_clipper_rule` with `clipper:read` and `clipper:rules`. Review the per-publication and monthly credit limits. A saved proposal stays paused until a workspace member activates it in Posttu.

> Note: Use **Simple Automations** for template-driven or rule-based social automations (Auto-Plug, IG/FB Comment-to-DM price replies, Auto-Repost, Auto-Repurpose, Moderation, Auto-Cleanup) across `GLOBAL`, `CHANNEL`, or `POST` scopes. Upgrade to the DAG Workflow Builder (`convert_automation_to_dag`) when branching, loops, custom JS code, or third-party integrations are required. Management DAG REST endpoints use singular `/api/v1/workflow/*`. Public inbound webhook URLs returned by `GET /api/v1/workflow/{id}/webhook` use `/api/workflows/{id}`.

## Find automation templates

Use [list_automation_templates](https://docs.posttu.com/api-reference/automations/list-templates) on the full MCP server with `workflows:read`. Call with `{}` to discover `data.platforms`, `data.categories` and `data.triggers`. Try `{"platforms":["BLUESKY","MASTODON"],"category":"comment_to_dm","triggers":["new_dm"]}` or `{"triggers":["rss"]}`. Each list matches any value. All supplied filters must match.

Use `TWITTER` for X. A template with an empty `supportedPlatforms` list has no platform restriction. Use `category` for one category ID and `triggers` for event IDs. For RSS, platforms are destinations. Supply the feed URL and channel IDs in the template configuration before activation.

## Simple Automations Operations (10 tools)
- **List Templates**: `list_automation_templates` (Scope: `workflows:read`) → `GET /api/v1/automations/templates` (optional `platforms`, `category`, `triggers`).
- **List Automations**: `list_automations` (Scope: `workflows:read`) → `GET /api/v1/automations` (optional `scope`, `channelId`, `postId`, `includeCompleted`, `onlyReusable`).
- **Create Automation**: `create_automation` (Scope: `workflows:write`) → `POST /api/v1/automations` (`name`, optional `templateId`, `scope`, `channelIds`, `postIds`, `platforms`, `config`, `isActive`, `isOneOff`).
- **Get Automation**: `get_automation` (Scope: `workflows:read`) → `GET /api/v1/automations/{id}`.
- **Update Automation**: `update_automation` (Scope: `workflows:write`) → `PATCH /api/v1/automations/{id}` (auto-publishes when active).
- **Delete Automation**: `delete_automation` (Scope: `workflows:write`) → `DELETE /api/v1/automations/{id}`.
- **Pause / Resume**: `set_automation_active` (Scope: `workflows:write`) → `POST /api/v1/automations/{id}/active` (`isActive`).
- **Dry-Run Rules**: `dry_run_automation` (Scope: `workflows:read`) → `POST /api/v1/automations/{id}/dry-run` (`postId` or `samplePayload`).
- **Attach / Mute / Customize on Posts**: `attach_automation_posts` (Scope: `workflows:write`) → `POST /api/v1/automations/{id}/posts` (`postIds`, optional `muted`, `overrideSettings`).
- **Convert to DAG Workflow**: `convert_automation_to_dag` (Scope: `workflows:write`) → `POST /api/v1/automations/{id}/convert-to-dag` (`mode`: `"in_place"` | `"duplicate"`).

---

## Recommended DAG Workflow Construction Protocol

1. **Discover pieces & auth**: Call `list_pieces` (`search`, `includeProps: true`) and `get_piece` (`pieceName` in lowercase snake_case like `ai`, `x`, `slack`, `rss_feed`). For Posttu social actions (`x_create_post`, etc.), fetch connected social `channel` IDs via `list_channels`. For third-party OAuth/API pieces, fetch `__connectionId` via `list_workflow_connections`.
2. **Create container**: Call `create_workflow` (`name`, optional `description`).
3. **Configure trigger**: Call `set_workflow_trigger`.
   - For `schedule` triggers, ALWAYS set `settings.scheduleType` (`"cron"`, `"interval"`, or `"preset"`) plus the corresponding field (`settings.cronExpression`, `settings.intervalValue`/`intervalUnit`, or `settings.preset`) and optional `settings.timezone` — leaving `settings: {}` falls back to daily 9:00 AM UTC even if top-level `cronExpression` is passed.
   - For `webhook` triggers, retrieve the public URL via REST `GET /api/v1/workflow/{id}/webhook` (`https://posttu.com/api/workflows/{id}`).
4. **Build steps**: Call `upsert_workflow_step` sequentially (`afterStepId` / `previousStepId`), inside condition branches (`parentStepId` + `branchId`), or inside loops (`parentStepId`).
5. **Test draft**: Confirm the destinations of live draft actions before running. Both `started` and `queued` indicate acceptance. Call `test_workflow` with optional `triggerPayload` (for webhook workflows referencing `trigger.body.*`, nest fields under `{ "body": { ... } }`), then inspect `get_workflow_run_details`.
6. **Publish**: Call `publish_workflow` — this creates an immutable release version **and automatically activates** production schedules and listeners. Use `activate_workflow` (`isActive: false` / `true`) to pause or re-activate an already-published workflow.

---

## Core Operations

### 1. Listing & Creating Workflows
- **List Workflows**: `list_workflows` (Scope: `workflows:read`) → `GET /api/v1/workflow` (Query: `isActive` boolean, `limit` 1–100 default 50, `cursor`).
- **Create Workflow**: `create_workflow` (Scope: `workflows:write`) → `POST /api/v1/workflow` (Body: `name` required, optional `description`).

### 2. Workflow CRUD
- **Get Details**: `get_workflow` (Scope: `workflows:read`) → `GET /api/v1/workflow/{id}` (`id` path param).
- **Update Workflow**: `update_workflow` (Scope: `workflows:write`) → `PATCH /api/v1/workflow/{id}` (`id` path param; optional `name`, `description`).
- **Delete Workflow**: `delete_workflow` (Scope: `workflows:write`) → `DELETE /api/v1/workflow/{id}` (`id` path param).

### 3. Publishing & Pausing/Re-Activating Workflows
- **Publish Draft (and Activate)**: `publish_workflow` (Scope: `workflows:write`) → `POST /api/v1/workflow/{id}/publish` (Path: `id`; optional Body: `note`). Requires a configured trigger on the draft; promotes an immutable snapshot and activates triggers.
- **Pause / Re-Activate**: `activate_workflow` (Scope: `workflows:write`) → `POST /api/v1/workflow/{id}/active` (Path: `id`; Body: `isActive` boolean required). Requires a published version.

Publishing creates a new production version on every call. Check the current version before repeating. Use `get_workflow_webhook` (`GET /api/v1/workflow/{id}/webhook`, `workflows:read`) to retrieve a private URL. Verify `isWebhookTrigger` before use.

### 4. Configuring Triggers & Steps
- **Set Trigger**: `set_workflow_trigger` (Scope: `workflows:write`) → `POST /api/v1/workflow/{id}/trigger`
  - Parameters: `id` (path, required), `name` (string, required), `displayName` (string, required), `settings` (object, optional), `cronExpression` (string, optional).
- **Get Webhook URL (REST)**: `GET /api/v1/workflow/{id}/webhook` → returns `{ url: "https://posttu.com/api/workflows/{id}", isWebhookTrigger }`.
- **Upsert Step**: `upsert_workflow_step` (Scope: `workflows:write`) → `POST /api/v1/workflow/{id}/step`
  - Parameters: `id` (path, required), `name` (string, required), `displayName` (string, required), optional `stepId`, `settings`, `parentStepId`, `branchId`, `afterStepId`, `previousStepId`.
- **Delete Step**: `delete_workflow_step` (Scope: `workflows:write`) → `DELETE /api/v1/workflow/{id}/step/{stepId}` (`id`, `stepId` path params).

### 5. Testing & Execution Runs
- **Test Draft Run**: `test_workflow` (Scope: `workflows:write`) → `POST /api/v1/workflow/{id}/test` (`id`, optional `triggerPayload` object).
- **List Runs**: `get_workflow_runs` (Scope: `workflows:read`) → `GET /api/v1/workflow/{id}/runs` (`id`, optional `limit`, `cursor`).
- **Run Details**: `get_workflow_run_details` (Scope: `workflows:read`) → `GET /api/v1/workflow/runs/{runId}` (`runId`).
- **Cancel Run**: `cancel_workflow_run` (Scope: `workflows:write`) → `POST /api/v1/workflow/runs/{runId}/cancel` (`runId`).

### 6. Connections & Integration Pieces
- **List Connections**: `list_workflow_connections` (Scope: `workflows:read`) → `GET /api/v1/workflow/connections` (optional query `pieceNames` comma-separated).
- **List Pieces**: `list_pieces` (Scope: `workflows:read`) → `GET /api/v1/workflow/pieces` (optional queries `search`, `category`, `limit`, `cursor`, `excludeCore`, `excludeActions`, `excludeTriggers`, `includeProps`).
- **Get Piece Details**: `get_piece` (Scope: `workflows:read`) → `GET /api/v1/workflow/pieces/{pieceName}` (`pieceName` in lowercase snake_case, e.g. `ai`, `x`, `slack`, `rss_feed`).

---

## Expression Engine & Flow Control Rules

### Template Expression Namespaces (`{{...}}`)
- **Trigger**: `{{trigger.<path>}}`
  - `schedule`: `{{trigger.scheduledTime}}`, `{{trigger.timezone}}`, `{{trigger.executionCount}}`
  - `webhook`: `{{trigger.body.<field>}}`, `{{trigger.headers.<name>}}`, `{{trigger.query.<param>}}`, `{{trigger.method}}`, `{{trigger.timestamp}}`
  - `rss_new_item`: `{{trigger.title}}`, `{{trigger.link}}`, `{{trigger.description}}`, `{{trigger.summary}}`, `{{trigger.pubDate}}`
  - `channel_new_comment`: `{{trigger.payload.text}}`, `{{trigger.payload.postId}}`, `{{trigger.commentId}}`, `{{trigger.channelId}}`
  - `channel_new_mention`: `{{trigger.payload.text}}`, `{{trigger.payload.sourceUrl}}`, `{{trigger.mentionId}}`
  - `channel_new_conversation_message`: `{{trigger.payload.contentPreview}}`, `{{trigger.payload.senderId}}`, `{{trigger.payload.senderName}}`, `{{trigger.conversationId}}`
- **Predecessor Step**: `{{steps.<stepId>.<field>}}` (optional `.output.` segment is automatically normalized; only ancestor steps in the execution path are valid).
- **Condition Convergence**: `{{steps.<conditionStepId>.mergedData.<branchId>}}` (for `KEYED_OBJECT` combine strategy; `ARRAY` uses `mergedData[0]`; `DEEP_MERGE` uses `mergedData.<field>`).
- **Loop Context**: `{{loop.item}}` (or custom `itemVariableName`) and `{{loop.index}}` (or custom `indexVariableName`), valid only inside a `loop` step's descendants.
- **Variables**: `{{variables.<key>}}`.
- Supports bracket indexing (`items[0].name`) and null-safe optional chaining (`a?.b`).

### Condition Router (`condition`) & Loop (`loop`) Rules
- In `condition` rules, pass `field` as a raw dot-path string (e.g. `"trigger.body.priority"`), without `{{...}}`.
- Place branch steps with `parentStepId: "<conditionStepId>"` and `branchId: "<branchId>"`.
- Place loop body steps with `parentStepId: "<loopStepId>"`.

---

## Execution Templates

### Example 1: Schedule Trigger + AI Summary + X Post
```json
{
  "name": "set_workflow_trigger",
  "arguments": {
    "id": "wkf_123",
    "name": "schedule",
    "displayName": "Every Monday at 9 AM UTC",
    "cronExpression": "0 9 * * 1",
    "settings": {
      "scheduleType": "cron",
      "cronExpression": "0 9 * * 1",
      "timezone": "UTC"
    }
  }
}
```
```json
{
  "name": "upsert_workflow_step",
  "arguments": {
    "id": "wkf_123",
    "name": "ai_ask_ai",
    "displayName": "Draft Weekly Update",
    "settings": {
      "prompt": "Write a concise 240-character weekly developer update.",
      "systemPrompt": "Keep tone direct and technical."
    }
  }
}
```
```json
{
  "name": "upsert_workflow_step",
  "arguments": {
    "id": "wkf_123",
    "name": "x_create_post",
    "displayName": "Publish to X",
    "afterStepId": "step_ai_1",
    "settings": {
      "channel": "ch_x_123",
      "text": "{{steps.step_ai_1.text}}",
      "shouldPostImmediately": true
    }
  }
}
```

### Example 2: Publish (Auto-Activates) or Pause
```json
{
  "name": "publish_workflow",
  "arguments": {
    "id": "wkf_123",
    "note": "Initial production release"
  }
}
```
```json
{
  "name": "activate_workflow",
  "arguments": {
    "id": "wkf_123",
    "isActive": false
  }
}
```
