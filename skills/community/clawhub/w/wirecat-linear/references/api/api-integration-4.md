<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Linear API: integration, part 4

## `lnr api integration-slack-project-post [options]`

- What: Connects the Slack channel selected during OAuth to a project you can access. Choose notifications for project notifications or updates for project updates; each service can have one connection per project. The call also links the channel to the project and creates default notification settings if needed. Check the response for remaining bot or workspace setup.
- Call: `mutation integrationSlackProjectPost`, effect: write
- Body: `IntegrationSlackProjectPostRequest`, required

| Flag | Required | What |
|---|---|---|
| `--service <value>` | no | The service to enable once connected, either 'notifications' or 'updates'. |
| `--redirect-uri <value>` | no | The Slack OAuth redirect URI. |
| `--project-id <value>` | no | UUID of the Linear project whose notifications or updates should be sent to the selected Slack channel. |
| `--code <value>` | no | The Slack OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-zendesk [options]`

- What: Connects Zendesk using an OAuth grant and creates or selects the user that authors internal notes. Requires the workspace's support integration plan feature. Reconnecting the same subdomain refreshes credentials and keeps existing settings; an archived connection is restored. Disconnect the current integration before switching to a different Zendesk subdomain.
- Call: `mutation integrationZendesk`, effect: write
- Body: `IntegrationZendeskRequest`, required

| Flag | Required | What |
|---|---|---|
| `--subdomain <value>` | no | Zendesk subdomain, such as acme for acme.zendesk.com. Use letters, numbers, and dashes without a scheme or domain suffix. |
| `--code <value>` | no | The Zendesk OAuth authorization code. |
| `--scope <value>` | no | The Zendesk OAuth scopes. Required when connecting with \`code\`. |
| `--redirect-uri <value>` | no | The Zendesk OAuth redirect URI. Required when connecting with \`code\`. |
| `--bot-user-role <value>` | no | Role for the Zendesk bot user Linear creates: end-user or agent. Omit to retain the role on reconnect; new connections default to end-user. Ignored when botUserId selects an existing user. |
| `--bot-user-id <value>` | no | The Zendesk user ID to use as the author of internal notes instead of creating a bot user. Omit to keep the configured user on reconnect, or pass null to create a new bot user. |
| `--custom-api-url <value>` | no | Custom base URL for Zendesk API requests, such as a proxy in front of Zendesk. OAuth requests always use the standard subdomain URL. |
| `--access-token <value>` | no | Bearer token that authenticates API requests instead of a Zendesk OAuth token. Requires \`customApiUrl\`; no OAuth exchange is performed. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integrations [options]`

- What: Integrations accessible to the caller, with cursor-based pagination.
- Call: `query integrations`, effect: read
- Pages: cursor: send `after` (body), read the next one from `pageInfo.endCursor`; items in `nodes`; `pageInfo.hasNextPage` is false on the last page; page size in `first` (body)
- Body: `IntegrationsRequest`

| Flag | Required | What |
|---|---|---|
| `--before <value>` | no | Returns results before this cursor. Pair with \`last\` to paginate backward, using a cursor returned by the same connection. Keep the filters and ordering unchanged between pages. Cannot be combined with \`first\` or \`after\`. |
| `--after <value>` | no | Returns results after this cursor. Pair with \`first\` and the previous page's \`endCursor\` to fetch the next page. Keep the filters and ordering unchanged between pages. Cannot be combined with \`last\` or \`before\`. |
| `--first <value>` | no | The maximum number of results to return, starting after \`after\` if supplied. Between 1 and 250. Defaults to 50 when neither \`first\` nor \`last\` is supplied. Cannot be combined with \`last\` or \`before\`. |
| `--last <value>` | no | The maximum number of results to return, ending before \`before\` if supplied. Between 1 and 250. Cannot be combined with \`first\` or \`after\`. |
| `--include-archived <value>` | no | Includes archived resources alongside active ones. Defaults to false, which returns only active resources. This does not include deleted resources. |
| `--order-by <value>` | no | Orders results by creation time or last meaningful update time. Defaults to \`createdAt\`. Results are newest first with \`first\` and oldest first with \`last\`; use the returned \`endCursor\` as \`before\` to continue backward. Cannot be combined with custom \`sort\` options on fields that support them. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
| `--all` | no | read every page, as the API pages it |
