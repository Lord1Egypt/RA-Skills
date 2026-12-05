<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Linear API: issue, part 2

## Contents

- `issue-search`
- `issue-share`
- `issue-subscribe`
- `issue-title-suggestion-from-customer-request`
- `issue-unarchive`
- `issue-unshare`
- `issue-unsubscribe`
- `issue-update`
- `issue-vcs-branch-search`
- `issues`

## `lnr api issue-search [options]`

- What: \[DEPRECATED\] Search issues. This endpoint is deprecated and will be removed in the future – use \`searchIssues\` instead.
- Call: `query issueSearch`, effect: read
- Pages: cursor: send `after` (body), read the next one from `pageInfo.endCursor`; items in `nodes`; `pageInfo.hasNextPage` is false on the last page; page size in `first` (body)
- Body: `IssueSearchRequest`

| Flag | Required | What |
|---|---|---|
| `--filter <value>` | no | Filter returned issues. |
| `--query <value>` | no | \[Deprecated\] Search string to look for. |
| `--before <value>` | no | Returns results before this cursor. Pair with \`last\` to paginate backward, using a cursor returned by the same connection. Keep the filters and ordering unchanged between pages. Cannot be combined with \`first\` or \`after\`. |
| `--after <value>` | no | Returns results after this cursor. Pair with \`first\` and the previous page's \`endCursor\` to fetch the next page. Keep the filters and ordering unchanged between pages. Cannot be combined with \`last\` or \`before\`. |
| `--first <value>` | no | The maximum number of results to return, starting after \`after\` if supplied. Between 1 and 250. Defaults to 50 when neither \`first\` nor \`last\` is supplied. Cannot be combined with \`last\` or \`before\`. |
| `--last <value>` | no | The maximum number of results to return, ending before \`before\` if supplied. Between 1 and 250. Cannot be combined with \`first\` or \`after\`. |
| `--include-archived <value>` | no | Includes archived resources alongside active ones. Defaults to false, which returns only active resources. This does not include deleted resources. |
| `--order-by <value>` | no | Orders results by creation time or last meaningful update time. Defaults to \`createdAt\`. Results are newest first with \`first\` and oldest first with \`last\`; use the returned \`endCursor\` as \`before\` to continue backward. Cannot be combined with custom \`sort\` options on fields that support them. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
| `--all` | no | read every page, as the API pages it |

## `lnr api issue-share [options]`

- What: Shares an issue with a user who would not otherwise be able to access it. The viewer must have native access to the issue's full sub-issue tree and permission to share issues in the issue's team. Issues that inherit sharing from a parent issue cannot be shared directly.
- Call: `mutation issueShare`, effect: write
- Body: `IssueShareRequest`, required

| Flag | Required | What |
|---|---|---|
| `--user-id <value>` | no | The identifier of the user to share the issue with. |
| `--id <value>` | no | The identifier of the issue to share. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-subscribe [options]`

- What: Subscribes a user to issue updates. Omit both userId and userEmail to subscribe yourself, or provide one of them to choose another workspace user. Subscribing an existing subscriber leaves the subscription in place.
- Call: `mutation issueSubscribe`, effect: write
- Body: `IssueSubscribeRequest`, required

| Flag | Required | What |
|---|---|---|
| `--user-email <value>` | no | Email of an active workspace user to subscribe. Cannot be combined with userId. |
| `--user-id <value>` | no | UUID of the user to subscribe. Cannot be combined with userEmail. |
| `--id <value>` | no | The identifier of the issue to subscribe to. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-title-suggestion-from-customer-request [options]`

- What: Suggests an issue title based on a customer request message using AI summarization.
- Call: `query issueTitleSuggestionFromCustomerRequest`, effect: read
- Body: `IssueTitleSuggestionFromCustomerRequestRequest`, required

| Flag | Required | What |
|---|---|---|
| `--request <value>` | no | The customer request message to generate an issue title from. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-unarchive [options]`

- What: Restores an archived issue and its sub-issues to normal issue lists. Automatic-archive markers are cleared, and a project association is removed if the project no longer includes the issue’s team.
- Call: `mutation issueUnarchive`, effect: write
- Body: `IssueUnarchiveRequest`, required

| Flag | Required | What |
|---|---|---|
| `--id <value>` | no | The identifier of the issue to unarchive. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-unshare [options]`

- What: Stops sharing an issue with a user. The viewer must have native access to the issue's full sub-issue tree and permission to share issues in the issue's team. Issues that inherit sharing from a parent issue cannot be unshared directly.
- Call: `mutation issueUnshare`, effect: write
- Body: `IssueUnshareRequest`, required

| Flag | Required | What |
|---|---|---|
| `--user-id <value>` | no | The identifier of the user to remove from the issue share. |
| `--id <value>` | no | The identifier of the issue to stop sharing. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-unsubscribe [options]`

- What: Removes a user’s subscription to issue updates. Omit both userId and userEmail to unsubscribe yourself, or provide one of them to choose another workspace user.
- Call: `mutation issueUnsubscribe`, effect: write
- Body: `IssueUnsubscribeRequest`, required

| Flag | Required | What |
|---|---|---|
| `--user-email <value>` | no | Email of an active workspace user to unsubscribe. Cannot be combined with userId. |
| `--user-id <value>` | no | UUID of the user to unsubscribe. Cannot be combined with userEmail. |
| `--id <value>` | no | The identifier of the issue to unsubscribe from. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-update [options]`

- What: Updates an issue by UUID or human-readable identifier and returns its resulting values. Omitted fields keep their values; list inputs replace their existing lists unless an add/remove field is used. Changes can also trigger team workflow behavior, such as automatic cycle assignment.
- Call: `mutation issueUpdate`, effect: write
- Body: `IssueUpdateRequest`, required

| Flag | Required | What |
|---|---|---|
| `--input <value>` | no | A partial issue object to update the issue with. |
| `--id <value>` | no | The identifier of the issue to update. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issue-vcs-branch-search [options]`

- What: Find an accessible issue referenced by a version-control branch name. Null if no issue matches.
- Call: `query issueVcsBranchSearch`, effect: read
- Body: `IssueVcsBranchSearchRequest`, required

| Flag | Required | What |
|---|---|---|
| `--branch-name <value>` | no | The VCS branch name to search for. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api issues [options]`

- What: Lists issues you can access. Use filter to narrow the results by team, assignee, status, labels, project, or cycle, and cursor arguments to fetch subsequent pages. Archived issues are excluded unless includeArchived is true.
- Call: `query issues`, effect: read
- Pages: cursor: send `after` (body), read the next one from `pageInfo.endCursor`; items in `nodes`; `pageInfo.hasNextPage` is false on the last page; page size in `first` (body)
- Body: `IssuesRequest`

| Flag | Required | What |
|---|---|---|
| `--filter <value>` | no | Filter returned issues. |
| `--before <value>` | no | Returns results before this cursor. Pair with \`last\` to paginate backward, using a cursor returned by the same connection. Keep the filters and ordering unchanged between pages. Cannot be combined with \`first\` or \`after\`. |
| `--after <value>` | no | Returns results after this cursor. Pair with \`first\` and the previous page's \`endCursor\` to fetch the next page. Keep the filters and ordering unchanged between pages. Cannot be combined with \`last\` or \`before\`. |
| `--first <value>` | no | The maximum number of results to return, starting after \`after\` if supplied. Between 1 and 250. Defaults to 50 when neither \`first\` nor \`last\` is supplied. Cannot be combined with \`last\` or \`before\`. |
| `--last <value>` | no | The maximum number of results to return, ending before \`before\` if supplied. Between 1 and 250. Cannot be combined with \`first\` or \`after\`. |
| `--include-archived <value>` | no | Includes archived resources alongside active ones. Defaults to false, which returns only active resources. This does not include deleted resources. |
| `--order-by <value>` | no | Orders results by creation time or last meaningful update time. Defaults to \`createdAt\`. Results are newest first with \`first\` and oldest first with \`last\`; use the returned \`endCursor\` as \`before\` to continue backward. Cannot be combined with custom \`sort\` options on fields that support them. |
| `--sort <value>` | no | Sort returned issues. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
| `--all` | no | read every page, as the API pages it |
