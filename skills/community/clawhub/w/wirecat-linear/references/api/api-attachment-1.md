<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Linear API: attachment, part 1

## Contents

- `attachment`
- `attachment-create`
- `attachment-delete`
- `attachment-issue`
- `attachment-link-discord`
- `attachment-link-front`
- `attachment-link-git-hub-issue`
- `attachment-link-git-hub-pr`
- `attachment-link-git-lab-mr`
- `attachment-link-intercom`
- `attachment-link-jira-issue`

## `lnr api attachment [options]`

- What: An attachment by UUID or URL. A URL returns one matching attachment; use attachmentsForURL to retrieve all matches.
- Call: `query attachment`, effect: read
- Body: `AttachmentRequest`, required

| Flag | Required | What |
|---|---|---|
| `--id <value>` | no | The attachment UUID or URL. A URL returns one matching attachment. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api attachment-create [options]`

- What: Creates an attachment, or updates the existing attachment with the same URL on the same issue. This is useful for links and metadata managed by your integration. Use attachmentLinkURL or a service-specific link mutation when you want Linear to fetch integration metadata and apply its supported link behavior.
- Call: `mutation attachmentCreate`, effect: write
- Body: `AttachmentCreateRequest`, required

| Flag | Required | What |
|---|---|---|
| `--input <value>` | no | The attachment object to create. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api attachment-delete [options]`

- What: Deletes the attachment record from its issue. This removes the link in Linear; it does not delete the external resource.
- Call: `mutation attachmentDelete`, effect: destructive
- Permission keys: `linear.delete`
- Body: `AttachmentDeleteRequest`, required

| Flag | Required | What |
|---|---|---|
| `--id <value>` | no | The identifier of the attachment to delete. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api attachment-issue [options]`

- What: The issue linked to an attachment. Deprecated; use attachmentsForURL and select each attachment’s issue.
- Call: `query attachmentIssue`, effect: read, deprecated
- Body: `AttachmentIssueRequest`, required

| Flag | Required | What |
|---|---|---|
| `--id <value>` | no | \`id\` of the attachment for which you'll want to get the issue for. \[Deprecated\] \`url\` as the \`id\` parameter. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api attachment-link-discord [options]`

- What: Link a Discord message to an issue. Requires a connected Discord integration.
- Call: `mutation attachmentLinkDiscord`, effect: write
- Body: `AttachmentLinkDiscordRequest`, required

| Flag | Required | What |
|---|---|---|
| `--create-as-user <value>` | no | Display name credited with creating the attachment. Available only to OAuth applications using actor=app. |
| `--display-icon-url <value>` | no | Avatar URL for createAsUser. Requires createAsUser and an OAuth application using actor=app. |
| `--title <value>` | no | The title to use for the attachment. |
| `--issue-id <value>` | no | The issue for which to link the Discord message. Can be a UUID or issue identifier (e.g., 'LIN-123'). |
| `--id <value>` | no | Optional attachment ID that may be provided through the API. |
| `--channel-id <value>` | no | The Discord channel ID for the message to link. |
| `--message-id <value>` | no | The Discord message ID for the message to link. |
| `--url <value>` | no | The Discord message URL for the message to link. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api attachment-link-front [options]`

- What: Link a Front conversation to an issue. Requires a connected Front integration.
- Call: `mutation attachmentLinkFront`, effect: write
- Body: `AttachmentLinkFrontRequest`, required

| Flag | Required | What |
|---|---|---|
| `--create-as-user <value>` | no | Display name credited with creating the attachment. Available only to OAuth applications using actor=app. |
| `--display-icon-url <value>` | no | Avatar URL for createAsUser. Requires createAsUser and an OAuth application using actor=app. |
| `--title <value>` | no | The title to use for the attachment. |
| `--conversation-id <value>` | no | The Front conversation ID to link. |
| `--issue-id <value>` | no | The issue for which to link the Front conversation. Can be a UUID or issue identifier (e.g., 'LIN-123'). |
| `--id <value>` | no | Optional attachment ID that may be provided through the API. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api attachment-link-git-hub-issue [options]`

- What: Link a GitHub issue to a Linear issue. Uses the matching GitHub integration and sync mapping when available; may fall back to a URL attachment.
- Call: `mutation attachmentLinkGitHubIssue`, effect: write
- Body: `AttachmentLinkGitHubIssueRequest`, required

| Flag | Required | What |
|---|---|---|
| `--create-as-user <value>` | no | Display name credited with creating the attachment. Available only to OAuth applications using actor=app. |
| `--display-icon-url <value>` | no | Avatar URL for createAsUser. Requires createAsUser and an OAuth application using actor=app. |
| `--title <value>` | no | The title to use for the attachment. |
| `--issue-id <value>` | no | The Linear issue for which to link the GitHub issue. Can be a UUID or issue identifier (e.g., 'LIN-123'). |
| `--id <value>` | no | Optional attachment ID that may be provided through the API. |
| `--url <value>` | no | The URL of the GitHub issue to link. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api attachment-link-git-hub-pr [options]`

- What: Link a GitHub pull request to an issue. Uses the matching GitHub integration when available; may fall back to a URL attachment.
- Call: `mutation attachmentLinkGitHubPR`, effect: write
- Body: `AttachmentLinkGitHubPRRequest`, required

| Flag | Required | What |
|---|---|---|
| `--create-as-user <value>` | no | Display name credited with creating the attachment. Available only to OAuth applications using actor=app. |
| `--display-icon-url <value>` | no | Avatar URL for createAsUser. Requires createAsUser and an OAuth application using actor=app. |
| `--title <value>` | no | The title to use for the attachment. |
| `--issue-id <value>` | no | The issue for which to link the GitHub pull request. Can be a UUID or issue identifier (e.g., 'LIN-123'). |
| `--id <value>` | no | Optional attachment ID that may be provided through the API. |
| `--url <value>` | no | The URL of the GitHub pull request to link. |
| `--link-kind <value>` | no | The kind of link between the issue and the pull request. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api attachment-link-git-lab-mr [options]`

- What: Links a GitLab merge request to an issue. Supply the merge-request URL, number, and full project path including any groups. Linear uses a matching integration when available and otherwise creates a basic URL attachment.
- Call: `mutation attachmentLinkGitLabMR`, effect: write
- Body: `AttachmentLinkGitLabMRRequest`, required

| Flag | Required | What |
|---|---|---|
| `--create-as-user <value>` | no | Display name credited with creating the attachment. Available only to OAuth applications using actor=app. |
| `--display-icon-url <value>` | no | Avatar URL for createAsUser. Requires createAsUser and an OAuth application using actor=app. |
| `--title <value>` | no | The title to use for the attachment. |
| `--issue-id <value>` | no | The issue for which to link the GitLab merge request. Can be a UUID or issue identifier (e.g., 'LIN-123'). |
| `--id <value>` | no | Optional attachment ID that may be provided through the API. |
| `--url <value>` | no | The URL of the GitLab merge request to link. |
| `--project-path-with-namespace <value>` | no | The path name to the project including any (sub)groups. E.g. linear/main/client. |
| `--number <value>` | no | The GitLab merge request number to link. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api attachment-link-intercom [options]`

- What: Link an Intercom conversation to an issue. Requires a connected Intercom integration.
- Call: `mutation attachmentLinkIntercom`, effect: write
- Body: `AttachmentLinkIntercomRequest`, required

| Flag | Required | What |
|---|---|---|
| `--create-as-user <value>` | no | Display name credited with creating the attachment. Available only to OAuth applications using actor=app. |
| `--display-icon-url <value>` | no | Avatar URL for createAsUser. Requires createAsUser and an OAuth application using actor=app. |
| `--title <value>` | no | The title to use for the attachment. |
| `--conversation-id <value>` | no | The Intercom conversation ID to link. |
| `--part-id <value>` | no | An optional Intercom conversation part ID to link to |
| `--id <value>` | no | Optional attachment ID that may be provided through the API. |
| `--issue-id <value>` | no | The issue for which to link the Intercom conversation. Can be a UUID or issue identifier (e.g., 'LIN-123'). |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api attachment-link-jira-issue [options]`

- What: Links a Jira issue to a Linear issue. The URL selects a connected Jira site; if it identifies no connected site, Linear uses the workspace’s sole Jira integration. With multiple Jira integrations, provide a URL for the intended site.
- Call: `mutation attachmentLinkJiraIssue`, effect: write
- Body: `AttachmentLinkJiraIssueRequest`, required

| Flag | Required | What |
|---|---|---|
| `--create-as-user <value>` | no | Display name credited with creating the attachment. Available only to OAuth applications using actor=app. |
| `--display-icon-url <value>` | no | Avatar URL for createAsUser. Requires createAsUser and an OAuth application using actor=app. |
| `--title <value>` | no | The title to use for the attachment. |
| `--issue-id <value>` | no | The issue for which to link the Jira issue. Can be a UUID or issue identifier (e.g., 'LIN-123'). |
| `--jira-issue-id <value>` | no | The Jira issue key or ID to link. |
| `--id <value>` | no | Optional attachment ID that may be provided through the API. |
| `--url <value>` | no | URL used to select the connected Jira site and as a fallback if the Jira issue cannot be fetched. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
