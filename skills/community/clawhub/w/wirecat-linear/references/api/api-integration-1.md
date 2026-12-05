<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Linear API: integration, part 1

## Contents

- `airbyte-integration-connect`
- `archived-integrations`
- `integration`
- `integration-archive`
- `integration-asks-connect-channel`
- `integration-delete`
- `integration-discord`
- `integration-figma`
- `integration-front`
- `integration-git-hub-enterprise-server-connect`
- `integration-git-hub-personal`
- `integration-github-commit-create`
- `integration-github-connect`
- `integration-github-import-connect`
- `integration-github-import-refresh`

## `lnr api airbyte-integration-connect [options]`

- What: Registers an export key for Airbyte. Requires integration-creation and export permissions and a plan with data export. The key can read private-team data.
- Call: `mutation airbyteIntegrationConnect`, effect: write
- Body: `AirbyteIntegrationConnectRequest`, required

| Flag | Required | What |
|---|---|---|
| `--input <value>` | no | Airbyte integration settings. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api archived-integrations`

- What: GitHub connections archived within the last 30 days, newest first. Connections dismissed from the reconnect list are omitted.
- Call: `query archivedIntegrations`, effect: read

## `lnr api integration [options]`

- What: Retrieves an integration by UUID, including archived integrations.
- Call: `query integration`, effect: read
- Body: `IntegrationRequest`, required

| Flag | Required | What |
|---|---|---|
| `--id <value>` | no | The identifier of the integration to retrieve. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-archive [options]`

- What: Disconnects an integration that supports archiving while retaining its record for a later reconnect. You can archive your own personal connection; workspace connections generally require integration-creation permission. GitHub installation removal and Jira webhook cleanup run in the background, so a successful response can precede the completed disconnection. Services that do not support archiving must use integrationDelete instead.
- Call: `mutation integrationArchive`, effect: destructive
- Permission keys: `linear.delete`
- Body: `IntegrationArchiveRequest`, required

| Flag | Required | What |
|---|---|---|
| `--id <value>` | no | The identifier of the integration to archive. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-asks-connect-channel [options]`

- What: Connects the public or private Slack channel selected during OAuth to an existing Asks integration. The channel must be in that integration's Slack workspace and must not already be connected. Individual channel connections require full Asks access and permission to manage Asks settings. Check addBot after success and invite the bot manually when true. Direct messages work with Asks without this setup.
- Call: `mutation integrationAsksConnectChannel`, effect: write
- Body: `IntegrationAsksConnectChannelRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Slack OAuth redirect URI. |
| `--code <value>` | no | The Slack OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-delete [options]`

- What: Disconnects an integration that supports deletion and removes its connection record. You can remove your own personal connection; workspace connections require integration-creation permission, and team, project, or view connections follow the permissions for that resource. Some services finish external cleanup in the background, so success does not guarantee that cleanup has finished. Services that retain a record for reconnecting must use integrationArchive instead.
- Call: `mutation integrationDelete`, effect: destructive
- Permission keys: `linear.delete`
- Body: `IntegrationDeleteRequest`, required

| Flag | Required | What |
|---|---|---|
| `--skip-installation-deletion <value>` | no | Whether to skip deleting the installation on the external service side. |
| `--id <value>` | no | The identifier of the integration to delete. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-discord [options]`

- What: Connects a Discord server using the OAuth code and redirect URI from its authorization flow, and links the authorizing Discord user to your Linear account. A Linear workspace can have one Discord connection, and the Discord server cannot already belong to another Linear workspace's connection.
- Call: `mutation integrationDiscord`, effect: write
- Body: `IntegrationDiscordRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Discord OAuth redirect URI. |
| `--code <value>` | no | The Discord OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-figma [options]`

- What: Connects Figma using an OAuth authorization code and its redirect URI, storing the credentials needed for the workspace integration. The workspace cannot already have an active Figma connection.
- Call: `mutation integrationFigma`, effect: write
- Body: `IntegrationFigmaRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Figma OAuth redirect URI. |
| `--code <value>` | no | The Figma OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-front [options]`

- What: Connects Front using an OAuth grant. Requires the workspace's support integration plan feature and no existing Front connection. New connections initially reopen linked Front conversations when a Linear issue is completed or canceled; comments do not trigger reopening by default.
- Call: `mutation integrationFront`, effect: write
- Body: `IntegrationFrontRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Front OAuth redirect URI. |
| `--code <value>` | no | The Front OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-git-hub-enterprise-server-connect [options]`

- What: Starts a GitHub Enterprise Server connection for a GitHub organization or personal account. Open setupUrl to register the app, configure it with webhookSecret, then use installUrl to install it. Call verifyGitHubEnterpriseServerInstallation to check that the app has connected. Success here means the setup record was saved, not that installation is complete. An archived connection for the same organization is reused.
- Call: `mutation integrationGitHubEnterpriseServerConnect`, effect: write
- Body: `IntegrationGitHubEnterpriseServerConnectRequest`, required

| Flag | Required | What |
|---|---|---|
| `--organization-name <value>` | no | GitHub organization login name. Use an empty string to create the app for a personal account. |
| `--github-url <value>` | no | The base URL of the GitHub Enterprise Server installation. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-git-hub-personal [options]`

- What: Links your GitHub account using an OAuth code from Linear's GitHub App authorization flow. codeAccess selects the app with repository code access and defaults to false. This is a personal account connection; connecting a workspace's GitHub App installation uses integrationGithubConnect.
- Call: `mutation integrationGitHubPersonal`, effect: write
- Body: `IntegrationGitHubPersonalRequest`, required

| Flag | Required | What |
|---|---|---|
| `--enterprise-url <value>` | no | The enterprise URL for GitHub Enterprise Cloud connections. Omit for github.com. |
| `--code-access <value>` | no | Whether to connect with code access. |
| `--code <value>` | no | The GitHub OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-github-commit-create`

- What: Creates the workspace's GitHub commit integration and returns its webhook secret. Use the secret when configuring the webhook in GitHub; creating this record alone does not configure GitHub to send events.
- Call: `mutation integrationGithubCommitCreate`, effect: write

## `lnr api integration-github-connect [options]`

- What: Connects a GitHub App installation to the workspace using its installation ID and OAuth grant. If replacing a connection would make repositories used by GitHub Issues sync inaccessible, the call stops and returns gitHub.lostRepositoryNames. Review that list, then repeat with confirmReplace set to true to accept the change. GitHub Enterprise Cloud connections require the corresponding workspace plan feature.
- Call: `mutation integrationGithubConnect`, effect: write
- Body: `IntegrationGithubConnectRequest`, required

| Flag | Required | What |
|---|---|---|
| `--confirm-replace <value>` | no | Confirm replacing an existing installation after a prior call reported lostRepositoryNames. Defaults to false. |
| `--github-host <value>` | no | GitHub Enterprise Cloud hostname, such as acme.ghe.com, without a URL scheme or path. Omit for github.com. |
| `--code-access <value>` | no | Whether to connect the GitHub App with repository code access. Defaults to false. |
| `--code <value>` | no | The GitHub grant code that's exchanged for OAuth tokens. |
| `--installation-id <value>` | no | GitHub App installation ID as a positive integer string. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-github-import-connect [options]`

- What: Connects the GitHub Import App installation authorized by the supplied OAuth code. This creates the connection used to discover repositories for import; it does not import issues by itself.
- Call: `mutation integrationGithubImportConnect`, effect: write
- Body: `IntegrationGithubImportConnectRequest`, required

| Flag | Required | What |
|---|---|---|
| `--code <value>` | no | The GitHub grant code that's exchanged for OAuth tokens. |
| `--installation-id <value>` | no | GitHub App installation ID as a positive integer string. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-github-import-refresh [options]`

- What: Queues a refresh of repositories and labels available to a GitHub import integration. Success confirms scheduling.
- Call: `mutation integrationGithubImportRefresh`, effect: write
- Body: `IntegrationGithubImportRefreshRequest`, required

| Flag | Required | What |
|---|---|---|
| `--id <value>` | no | The id of the integration to update. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
