<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Linear API: issue, part 1

## Contents

- `issue`
- `issue-add-label`
- `issue-archive`
- `issue-batch-create`
- `issue-batch-update`
- `issue-create`
- `issue-delete`
- `issue-external-sync-disable`
- `issue-figma-file-key-search`
- `issue-filter-suggestion`
- `issue-priority-values`
- `issue-reminder`
- `issue-remove-label`
- `issue-repository-suggestions`

## `lnr api issue [options]`

- What: Finds an issue by UUID or a human-readable identifier such as ENG-123. Archived issues can also be returned. The query fails if the issue does not exist or you cannot access it.
- Call: `query issue`, effect: read
- Body: `IssueRequest`, required

| Flag | Required | What |
|---|---|---|
| `--id <value>` | no | Issue UUID or identifier, such as ENG-123. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-add-label [options]`

- What: Add a label without replacing the issue’s existing labels. The label must be available to the issue’s team.
- Call: `mutation issueAddLabel`, effect: write
- Body: `IssueAddLabelRequest`, required

| Flag | Required | What |
|---|---|---|
| `--label-id <value>` | no | The identifier of the label to add. |
| `--id <value>` | no | The identifier of the issue to add the label to. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-archive [options]`

- What: Archives an issue and its sub-issues, keeping their data available for later restoration. Archived issues are excluded from normal issue lists. Pass trash only when you want the deletion grace period to apply instead.
- Call: `mutation issueArchive`, effect: destructive
- Permission keys: `linear.delete`
- Body: `IssueArchiveRequest`, required

| Flag | Required | What |
|---|---|---|
| `--trash <value>` | no | Whether to trash the issue and its sub-issues. |
| `--id <value>` | no | The identifier of the issue to archive. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-batch-create [options]`

- What: Creates one to 50 issues in a single batch. If any creation fails, none of the issues in the batch are saved. Put parent inputs before their sub-issues and supply parent UUIDs to connect issues created in the same batch.
- Call: `mutation issueBatchCreate`, effect: write
- Body: `IssueBatchCreateRequest`, required

| Flag | Required | What |
|---|---|---|
| `--input <value>` | no | A list of issue objects to create. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-batch-update [options]`

- What: Applies the same update input to one to 50 issues. The batch runs as one transaction, so a failed update rolls back the other updates. Use the returned issues to read the resulting values.
- Call: `mutation issueBatchUpdate`, effect: write
- Body: `IssueBatchUpdateRequest`, required

| Flag | Required | What |
|---|---|---|
| `--input <value>` | no | A partial issue object to update the issues with. |
| `--ids <value>` | no | One to 50 distinct issue UUIDs to update. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-create [options]`

- What: Creates an issue in the chosen team and returns it with its assigned identifier. You can supply a template to populate defaults and create any sub-issues it defines. Team settings and automation may set values such as the initial status, assignee, and cycle.
- Call: `mutation issueCreate`, effect: write
- Body: `IssueCreateRequest`, required

| Flag | Required | What |
|---|---|---|
| `--input <value>` | no | The issue object to create. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-delete [options]`

- What: Moves an issue to the trash and trashes its unarchived sub-issues that you can access. Trashed issues can be restored during the 30-day grace period; permanentlyDelete skips that period and requires workspace entity-management permission.
- Call: `mutation issueDelete`, effect: destructive
- Permission keys: `linear.delete`
- Body: `IssueDeleteRequest`, required

| Flag | Required | What |
|---|---|---|
| `--permanently-delete <value>` | no | Delete immediately, skipping the 30-day grace period. Requires workspace permission to manage entities and access to the issue’s team. |
| `--id <value>` | no | The identifier of the issue to delete. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-external-sync-disable [options]`

- What: Stop syncing an issue with the Jira or GitHub integration identified by its sync attachment.
- Call: `mutation issueExternalSyncDisable`, effect: write
- Body: `IssueExternalSyncDisableRequest`, required

| Flag | Required | What |
|---|---|---|
| `--attachment-id <value>` | no | The ID of the sync attachment to disable. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-figma-file-key-search [options]`

- What: Find issues that are related to a given Figma file key.
- Call: `query issueFigmaFileKeySearch`, effect: read
- Pages: cursor: send `after` (body), read the next one from `pageInfo.endCursor`; items in `nodes`; `pageInfo.hasNextPage` is false on the last page; page size in `first` (body)
- Body: `IssueFigmaFileKeySearchRequest`, required

| Flag | Required | What |
|---|---|---|
| `--before <value>` | no | Returns results before this cursor. Pair with \`last\` to paginate backward, using a cursor returned by the same connection. Keep the filters and ordering unchanged between pages. Cannot be combined with \`first\` or \`after\`. |
| `--after <value>` | no | Returns results after this cursor. Pair with \`first\` and the previous page's \`endCursor\` to fetch the next page. Keep the filters and ordering unchanged between pages. Cannot be combined with \`last\` or \`before\`. |
| `--first <value>` | no | The maximum number of results to return, starting after \`after\` if supplied. Between 1 and 250. Defaults to 50 when neither \`first\` nor \`last\` is supplied. Cannot be combined with \`last\` or \`before\`. |
| `--last <value>` | no | The maximum number of results to return, ending before \`before\` if supplied. Between 1 and 250. Cannot be combined with \`first\` or \`after\`. |
| `--include-archived <value>` | no | Includes archived resources alongside active ones. Defaults to false, which returns only active resources. This does not include deleted resources. |
| `--order-by <value>` | no | Orders results by creation time or last meaningful update time. Defaults to \`createdAt\`. Results are newest first with \`first\` and oldest first with \`last\`; use the returned \`endCursor\` as \`before\` to continue backward. Cannot be combined with custom \`sort\` options on fields that support them. |
| `--file-key <value>` | no | The Figma file key. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
| `--all` | no | read every page, as the API pages it |

## `lnr api issue-filter-suggestion [options]`

- What: Suggests filters for an issue view based on a text prompt.
- Call: `query issueFilterSuggestion`, effect: read
- Body: `IssueFilterSuggestionRequest`, required

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | no | \[Internal\] The ID of the team if filtering a team view. |
| `--project-id <value>` | no | The ID of the project if filtering a project view. |
| `--prompt <value>` | no | The text prompt to generate a filter suggestion from. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-priority-values`

- What: Issue priority values and corresponding labels.
- Call: `query issuePriorityValues`, effect: read

## `lnr api issue-reminder [options]`

- What: Creates a reminder notification for you at reminderAt. The time must be in the future, and existing reminders for this issue are replaced. The payload returns success without an issue object.
- Call: `mutation issueReminder`, effect: write
- Body: `IssueReminderRequest`, required

| Flag | Required | What |
|---|---|---|
| `--reminder-at <value>` | no | Future time at which to deliver the reminder notification. |
| `--id <value>` | no | The identifier of the issue to add a reminder for. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-remove-label [options]`

- What: Remove one label while keeping the issue’s other labels.
- Call: `mutation issueRemoveLabel`, effect: write
- Body: `IssueRemoveLabelRequest`, required

| Flag | Required | What |
|---|---|---|
| `--label-id <value>` | no | The identifier of the label to remove. |
| `--id <value>` | no | The identifier of the issue to remove the label from. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-repository-suggestions [options]`

- What: Returns code repositories that are most likely to be relevant for implementing an issue.
- Call: `query issueRepositorySuggestions`, effect: read
- Body: `IssueRepositorySuggestionsRequest`, required

| Flag | Required | What |
|---|---|---|
| `--agent-session-id <value>` | no | Optional AgentSession ID associated with the issue for which the suggestions are being generated. |
| `--candidate-repositories <value>` | no | List of candidate repositories to restrict suggestions to. |
| `--issue-id <value>` | no | The ID of the issue to get repository suggestions for. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
