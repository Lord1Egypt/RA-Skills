# flashduty o11y (dashboards & folders) — command card

Prereq: `SKILL.md` and `reference/o11y.md` read. Covers Observability dashboards (CRUD, revisions, trash, starring, export/save) and folder management.

## Quick hints

- **`dashboard-list` defaults to `--scope mine`**: unlike `folder-list` / `slo-list` / `alert-rule-list`, calling `dashboard-list` without `--scope` only returns dashboards you created. Pass `--scope all` to list all visible dashboards in the account.
- **Optimistic concurrency**: `folder-update`, `folder-delete`, `dashboard-update`, and `dashboard-delete` require the current `--version` from `*-info` / `*-list`.

Read verbs are free. Mutating verbs (`*-create`, `*-update`, `*-delete`, `*-move`, `*-restore`, `*-star`, `*-unstar`, `*-save`, `*-batch-*`) change state — confirm before running, and back up existing dashboard JSON before overwriting or deleting.

<!-- GENERATED:o11y[dashboard,folder] START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### dashboard-batch-delete
Batch delete dashboards
- `--dry-run` bool — When true, validate and preview deletions without moving anything to the trash.
- body-only (`--data`): documents (array<object>) (required)
- response: `{items: [...], changed, dry_run, summary}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: action (string); diff (array<object>); folder (string); folder_id (integer); hints (array<object>); id (string); index (integer); kind (string); message (string); name (string); reason (string); status (string); version (integer); violations (array<object>); create (integer); delete (integer); failed (integer); unchanged (integer); update (integer)

### dashboard-create <folder-id>
Create a dashboard
- `<folder-id>` (positional, required) int64 — ID of the folder to create the dashboard in (required, positive integer).
- `--schema-version` string (required) — Dashboard schema version. Allowed value: dashboard.v1. · enum: dashboard.v1
- body-only (`--data`): definition (object) (required)
- response: single object (`data` unwrapped to the top level) — fields: created_at (string); created_by (object); definition (object); folder_breadcrumb (array<string>); folder_id (integer); id (string); query_language_upgrades (array<object>); schema_version (string); starred (boolean); updated_at (string); updated_by (object); version (integer); writable (boolean)

### dashboard-delete <dashboard-id>
Delete a dashboard
- `<dashboard-id>` (positional, required) string — Canonical lowercase UUIDv7 ID of the dashboard to move to the trash.
- `--version` int64 (required) — Current dashboard version for optimistic concurrency check.
- response: single object (`data` unwrapped to the top level) — fields: id (string); version (integer)

### dashboard-export
Export dashboards
- `--dashboard-ids` stringSlice — Export only the specified dashboard IDs (up to 5000). Mutually exclusive with folder_id.
- `--folder-id` int64 — Export dashboards in this folder and its subfolders. Mutually exclusive with dashboard_ids.
- `--portable` bool — When true, omit id, version, and folder_id and emit folder path for cross-account portability.
- response: single object (`data` unwrapped to the top level) — fields: documents (array<object>); missing (array<string>); warnings (array<object>)

### dashboard-info <dashboard-id>
Get dashboard details
- `<dashboard-id>` (positional, required) string — Canonical lowercase UUIDv7 ID of the dashboard.
- response: same shape as `dashboard-create <folder-id>` above

### dashboard-list
List dashboards
- `--cursor` string — Pagination cursor returned as next_cursor from the previous page.
- `--folder-id` int64 — Filter dashboards under this folder (0 or omitted means no folder filter).
- `--include-subfolders` bool — Include dashboards in subfolders when folder_id is set (default true).
- `--limit` int64 — Page size between 1 and 100 (default 20).
- `--query` string — Whitespace-separated search keywords matched against name and description (max 128 chars).
- `--scope` string — Folder visibility scope. One of: mine, all. Defaults to mine when folder_id is omitted, or all when folder_id is set. · enum: mine | all
- `--sort-by` string — Sort field. One of: name, updated_at (default updated_at). · enum: name | updated_at
- `--sort-order` string — Sort direction. One of: asc, desc (default asc for name, desc for updated_at). · enum: asc | desc
- body-only (`--data`): filter (object)
- response: `{items: [...], next_cursor, team_lookup_failed, total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: created_at (string); created_by (object); description (string); folder_breadcrumb (array<string>); folder_id (integer); id (string); name (string); starred (boolean); updated_at (string); updated_by (object); version (integer); writable (boolean)

### dashboard-move
Move a dashboard
- `--dashboard-id` string (required) — Canonical lowercase UUIDv7 ID of the dashboard to move.
- `--folder-id` int64 (required) — Destination folder ID (must be writable by the caller).
- `--version` int64 (required) — Current dashboard version for optimistic concurrency check.
- response: single object (`data` unwrapped to the top level) — fields: changed (boolean); resource (object)

### dashboard-restore <dashboard-id>
Restore a deleted dashboard
- `<dashboard-id>` (positional, required) string — Canonical lowercase UUIDv7 ID of the trashed dashboard to restore.
- `--folder-id` int64 — Optional destination folder ID; defaults to the original folder. Required if the original folder was deleted (Admin only).
- `--version` int64 (required) — Current version of the trashed dashboard.
- response: same shape as `dashboard-create <folder-id>` above

### dashboard-revision-info <dashboard-id>
Get dashboard revision details
- `<dashboard-id>` (positional, required) string — Canonical lowercase UUIDv7 ID of the dashboard.
- `--revision` int64 (required) — Positive revision number to retrieve (last 20 revisions kept).
- response: single object (`data` unwrapped to the top level) — fields: actor (object); created_at (string); dashboard_id (string); definition (object); folder_id (integer); message (string); revision (integer); schema_version (string)

### dashboard-revision-list <dashboard-id>
List dashboard revisions
- `<dashboard-id>` (positional, required) string — Canonical lowercase UUIDv7 ID of the dashboard.
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: actor (object); created_at (string); dashboard_id (string); folder_id (integer); message (string); revision (integer)

### dashboard-save
Batch save dashboards
- `--dry-run` bool — When true, validate and compute diffs without persisting changes.
- body-only (`--data`): documents (array<object>) (required)
- response: `{items: [...], changed, documents, dry_run, summary}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: action (string); diff (array<object>); folder (string); folder_id (integer); hints (array<object>); id (string); index (integer); kind (string); message (string); name (string); reason (string); status (string); version (integer); violations (array<object>); create (integer); delete (integer); failed (integer); unchanged (integer); update (integer)

### dashboard-search
Search dashboards
- `--cursor` string — Pagination cursor returned as next_cursor from the previous page.
- `--limit` int64 — Page size between 1 and 100 (default 20).
- `--locale` string — Display language for built-in integration dashboard names. One of: en-US, zh-CN (default en-US). · enum: en-US | zh-CN
- `--query` string (required) — Required search keywords matched against names and descriptions (max 128 chars).
- `--scope` string — Folder visibility scope. One of: mine, all (default all). · enum: mine | all
- `--sort-by` string — Sort field. One of: name, updated_at (default updated_at). · enum: name | updated_at
- `--sort-order` string — Sort direction. One of: asc, desc (default asc for name, desc for updated_at). · enum: asc | desc
- body-only (`--data`): filter (object)
- response: `{items: [...], builtin_items, next_cursor, team_lookup_failed, total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: builtin (boolean); id (string); integration_id (string); integration_name (string); name (string); object_type (string); created_at (string); created_by (object); description (string); folder_breadcrumb (array<string>); folder_id (integer); id (string); name (string); starred (boolean); updated_at (string); updated_by (object); version (integer); writable (boolean)

### dashboard-star <dashboard-id>
Star a dashboard
- `<dashboard-id>` (positional, required) string — Canonical lowercase UUIDv7 ID of the dashboard to star or unstar.
- response: single object (`data` unwrapped to the top level) — fields: dashboard_id (string); starred (boolean)

### dashboard-trash-list
List deleted dashboards in trash
- `--cursor` string — Pagination cursor returned as next_cursor from the previous page.
- `--limit` int64 — Page size between 1 and 100 (default 20).
- `--sort-by` string — Sort field. One of: name, deleted_at (default deleted_at). · enum: name | deleted_at
- `--sort-order` string — Sort direction. One of: asc, desc (default asc for name, desc for deleted_at). · enum: asc | desc
- response: `{items: [...], next_cursor, retention_days, team_lookup_failed, total}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: deleted_at (string); deleted_by (object); description (string); folder_breadcrumb (array<string>); folder_id (integer); id (string); name (string); purge_at (string); version (integer)

### dashboard-unstar <dashboard-id>
Unstar a dashboard
- `<dashboard-id>` (positional, required) string — Canonical lowercase UUIDv7 ID of the dashboard to star or unstar.
- response: same shape as `dashboard-star <dashboard-id>` above

### dashboard-update <dashboard-id>
Update a dashboard
- `<dashboard-id>` (positional, required) string — Canonical lowercase UUIDv7 ID of the dashboard to update.
- `--message` string — Optional revision message (max 1024 characters, no NUL).
- `--schema-version` string (required) — Dashboard schema version. Allowed value: dashboard.v1. · enum: dashboard.v1
- `--version` int64 (required) — Current dashboard version for optimistic concurrency check.
- body-only (`--data`): definition (object) (required)
- response: same shape as `dashboard-move` above

### folder-batch-delete
Batch delete folders
- `--dry-run` bool — When true, validate and preview deletions without deleting folders.
- body-only (`--data`): documents (array<object>) (required)
- response: `{items: [...], changed, dry_run, summary}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: action (string); contents (object); diff (array<object>); hints (array<object>); id (integer); index (integer); kind (string); message (string); name (string); path (string); reason (string); status (string); version (integer); violations (array<object>); create (integer); delete (integer); failed (integer); unchanged (integer); update (integer)

### folder-create
Create a folder
- `--description` string — Optional folder description (up to 1000 characters).
- `--name` string (required) — Folder name (required, 1 to 100 characters).
- `--parent-id` int64 — Parent folder ID (0 or omitted creates a top-level folder).
- `--team-id` int64 — Optional owning team ID (0 means unassigned).
- response: single object (`data` unwrapped to the top level) — fields: changed (boolean); created_at (string); created_by (integer); description (string); id (integer); mine (boolean); name (string); parent_id (integer); team_id (integer); updated_at (string); updated_by (integer); version (integer); writable (boolean)

### folder-delete <folder-id>
Delete a folder
- `<folder-id>` (positional, required) int64 — ID of the empty folder to delete.
- `--version` int64 (required) — Current folder version for optimistic concurrency check.
- response: single object (`data` unwrapped to the top level) — fields: id (integer)

### folder-export
Export folders
- `--folder-id` int64 — Optional root folder ID to export with its descendants (0 or omitted exports all folders).
- `--portable` bool — When true, omit id, version, and team_id for cross-account portability.
- response: single object (`data` unwrapped to the top level) — fields: documents (array<object>)

### folder-info <folder-id>
Get folder details
- `<folder-id>` (positional, required) int64 — ID of the folder to retrieve.
- response: single object (`data` unwrapped to the top level) — fields: created_at (string); created_by (integer); description (string); id (integer); mine (boolean); name (string); parent_id (integer); team_id (integer); team_lookup_failed (boolean); updated_at (string); updated_by (integer); version (integer); writable (boolean)

### folder-list
List folders
- `--view` string — Visibility view. One of: all, mine (default all). mine includes ancestors of matching folders. · enum: all | mine
- response: `{items: [...], team_lookup_failed}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: created_at (string); created_by (integer); description (string); id (integer); mine (boolean); name (string); parent_id (integer); team_id (integer); updated_at (string); updated_by (integer); version (integer); writable (boolean)

### folder-move
Move a folder
- `--folder-id` int64 (required) — ID of the folder to move.
- `--parent-id` int64 (required) — New parent folder ID (0 moves the folder to the top level).
- `--version` int64 (required) — Current folder version for optimistic concurrency check.
- response: same shape as `folder-create` above

### folder-save
Batch save folders
- `--dry-run` bool — When true, validate and compute diffs without persisting changes.
- body-only (`--data`): documents (array<object>) (required)
- response: `{items: [...], changed, documents, dry_run, summary}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: action (string); contents (object); diff (array<object>); hints (array<object>); id (integer); index (integer); kind (string); message (string); name (string); path (string); reason (string); status (string); version (integer); violations (array<object>); create (integer); delete (integer); failed (integer); unchanged (integer); update (integer)

### folder-update <folder-id>
Update a folder
- `--description` string — Folder description (up to 1000 characters; defaults to empty when omitted).
- `<folder-id>` (positional, required) int64 — ID of the folder to update.
- `--name` string (required) — Folder name (required, 1 to 100 characters).
- `--team-id` int64 — Owning team ID (defaults to 0 when omitted).
- `--version` int64 (required) — Current folder version for optimistic concurrency check.
- response: same shape as `folder-create` above

<!-- GENERATED:o11y[dashboard,folder] END -->
