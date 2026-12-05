<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Linear API: integration, part 3

## Contents

- `integration-microsoft-teams`
- `integration-request`
- `integration-salesforce`
- `integration-sentry-connect`
- `integration-slack`
- `integration-slack-asks`
- `integration-slack-custom-view-notifications`
- `integration-slack-customer-channel-link`
- `integration-slack-import-emojis`
- `integration-slack-or-asks-update-slack-team-name`
- `integration-slack-org-project-updates-post`
- `integration-slack-personal`
- `integration-slack-post`

## `lnr api integration-microsoft-teams [options]`

- What: Connects the Microsoft tenant identified by the OAuth grant to this Linear workspace. An archived connection to the same tenant is restored. Multiple tenants require the corresponding plan feature, and a tenant cannot be actively connected to another Linear workspace. Personal Microsoft accounts are linked separately with integrationMicrosoftPersonalConnect.
- Call: `mutation integrationMicrosoftTeams`, effect: write
- Body: `IntegrationMicrosoftTeamsRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Microsoft OAuth redirect URI. |
| `--code <value>` | no | The Microsoft OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-request [options]`

- What: Records interest in an integration that is not currently available. No authentication is required, and this does not create an integration or start an installation. Success means the request was accepted for analytics; it does not promise that the integration will be built.
- Call: `mutation integrationRequest`, effect: write
- Body: `IntegrationRequestRequest`, required

| Flag | Required | What |
|---|---|---|
| `--input <value>` | no | Integration request details. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-salesforce [options]`

- What: Connects Salesforce using an OAuth grant and verifies that the authorizing user can access the Linear managed package, including its required license. Requires the workspace's enterprise integration plan feature. Reconnecting an active connection to the same subdomain refreshes credentials while keeping settings and templates; restoring an archived connection runs setup again. Disconnect first to switch to a different Salesforce subdomain.
- Call: `mutation integrationSalesforce`, effect: write
- Body: `IntegrationSalesforceRequest`, required

| Flag | Required | What |
|---|---|---|
| `--code <value>` | no | The Salesforce OAuth code. |
| `--subdomain <value>` | no | Salesforce installation subdomain. Use the subdomain alone, containing letters, numbers, and dashes, rather than a complete URL. |
| `--redirect-uri <value>` | no | The Salesforce OAuth redirect URI. |
| `--code-verifier <value>` | no | The PKCE code verifier matching the code\_challenge sent on authorization. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-sentry-connect [options]`

- What: Connects a Sentry installation by exchanging its grant code and confirming installation with Sentry. The workspace can have one active Sentry connection. The new connection initially enables completing linked Linear issues when Sentry issues are resolved and reopening them when Sentry issues are unresolved.
- Call: `mutation integrationSentryConnect`, effect: write
- Body: `IntegrationSentryConnectRequest`, required

| Flag | Required | What |
|---|---|---|
| `--code <value>` | no | The Sentry grant code that's exchanged for OAuth tokens. |
| `--installation-id <value>` | no | The Sentry installationId to connect with. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-slack [options]`

- What: Connects a Slack workspace to the main Linear Slack app using an OAuth grant. Reconnecting an archived connection restores it with fresh credentials. Connecting multiple Slack workspaces requires the corresponding plan feature; the same Slack workspace cannot have two active connections or belong to another Linear workspace's connection.
- Call: `mutation integrationSlack`, effect: write
- Body: `IntegrationSlackRequest`, required

| Flag | Required | What |
|---|---|---|
| `--requested-scopes <value>` | no | The Slack OAuth scopes the client requested. Used to warn when Slack grants fewer scopes than requested. |
| `--should-use-v2-auth <value>` | no | \[DEPRECATED\] Whether or not v2 of Slack OAuth should be used. No longer used. |
| `--redirect-uri <value>` | no | The Slack OAuth redirect URI. |
| `--code <value>` | no | The Slack OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-slack-asks [options]`

- What: Connects a Slack workspace to the Linear Asks app for issue intake. Requires a workspace plan with Asks access. An archived connection to the same Slack workspace is restored with fresh credentials. Multiple Slack workspaces require the corresponding plan feature, and each Slack workspace can be connected to Asks in only one Linear workspace.
- Call: `mutation integrationSlackAsks`, effect: write
- Body: `IntegrationSlackAsksRequest`, required

| Flag | Required | What |
|---|---|---|
| `--requested-scopes <value>` | no | The Slack OAuth scopes the client requested. Used to warn when Slack grants fewer scopes than requested. |
| `--redirect-uri <value>` | no | The Slack OAuth redirect URI. |
| `--code <value>` | no | The Slack OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-slack-custom-view-notifications [options]`

- What: Connects the Slack channel selected during OAuth to a custom view and creates default notification settings if needed. You must be able to edit the view, and the view cannot already have this type of Slack connection. Check the response for remaining bot or workspace setup.
- Call: `mutation integrationSlackCustomViewNotifications`, effect: write
- Body: `IntegrationSlackCustomViewNotificationsRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Slack OAuth redirect URI. |
| `--custom-view-id <value>` | no | UUID of the Linear custom view whose notifications should be sent to the selected Slack channel. |
| `--code <value>` | no | The Slack OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-slack-customer-channel-link [options]`

- What: Links a customer to a public or private Slack channel in a connected Asks workspace. Both the customer and channel must be unlinked.
- Call: `mutation integrationSlackCustomerChannelLink`, effect: write
- Body: `IntegrationSlackCustomerChannelLinkRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Slack OAuth redirect URI. |
| `--customer-id <value>` | no | The customer to link the Slack channel with |
| `--code <value>` | no | The Slack OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-slack-import-emojis [options]`

- What: Queues an import of custom emoji from Slack using the OAuth grant. Success confirms scheduling.
- Call: `mutation integrationSlackImportEmojis`, effect: write
- Body: `IntegrationSlackImportEmojisRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Slack OAuth redirect URI. |
| `--code <value>` | no | The Slack OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-slack-or-asks-update-slack-team-name [options]`

- What: Fetches the current Slack workspace name and updates the name stored on an active Slack or Asks integration. This refreshes Linear's display name; it does not rename the workspace in Slack. A valid integration token is required.
- Call: `mutation integrationSlackOrAsksUpdateSlackTeamName`, effect: write
- Body: `IntegrationSlackOrAsksUpdateSlackTeamNameRequest`, required

| Flag | Required | What |
|---|---|---|
| `--integration-id <value>` | no | The integration ID. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-slack-org-project-updates-post [options]`

- What: Connects the Slack channel selected during OAuth to receive project updates from across the workspace. Requires integration-management permission. Check addBot and the nudge fields in the response for any remaining Slack setup.
- Call: `mutation integrationSlackOrgProjectUpdatesPost`, effect: write
- Body: `IntegrationSlackOrgProjectUpdatesPostRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Slack OAuth redirect URI. |
| `--code <value>` | no | The Slack OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-slack-personal [options]`

- What: Links your Slack account for personal notifications and opens a direct message with the Linear app. The Slack workspace must already have a Slack or Asks connection. You can have one active personal Slack connection, and the same Slack account cannot be linked to another user in this Linear workspace. An archived connection owned by you can be restored.
- Call: `mutation integrationSlackPersonal`, effect: write
- Body: `IntegrationSlackPersonalRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Slack OAuth redirect URI. |
| `--code <value>` | no | The Slack OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-slack-post [options]`

- What: Connects the Slack channel selected during OAuth to a Linear team and creates its default notification settings if needed. Requires permission to manage the team, and each team can have one such connection. Direct messages are not supported. Check addBot and the nudge fields in the response for any remaining Slack setup.
- Call: `mutation integrationSlackPost`, effect: write
- Body: `IntegrationSlackPostRequest`, required

| Flag | Required | What |
|---|---|---|
| `--should-use-v2-auth <value>` | no | \[DEPRECATED\] Whether or not v2 of Slack OAuth should be used. No longer used. |
| `--redirect-uri <value>` | no | The Slack OAuth redirect URI. |
| `--team-id <value>` | no | UUID of the Linear team whose notifications should be sent to the selected Slack channel. This is not a Slack workspace or channel ID. |
| `--code <value>` | no | The Slack OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
