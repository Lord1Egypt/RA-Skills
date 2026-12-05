<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Linear API: integration, part 2

## Contents

- `integration-github-remove-code-access`
- `integration-gitlab-connect`
- `integration-gitlab-rotate`
- `integration-gitlab-test-connection`
- `integration-gitlab-update-rotation-settings`
- `integration-gitlab-update-token`
- `integration-gong`
- `integration-google-sheets`
- `integration-has-scopes`
- `integration-intercom`
- `integration-intercom-delete`
- `integration-intercom-settings-update`
- `integration-jira-personal`
- `integration-loom`
- `integration-microsoft-personal-connect`

## `lnr api integration-github-remove-code-access [options]`

- What: Removes repository code access from a GitHub connection. Check action in the response: Done means the change is complete, while InstallBasicApp means you need to finish installing the basic GitHub App before setup is complete.
- Call: `mutation integrationGithubRemoveCodeAccess`, effect: write
- Body: `IntegrationGithubRemoveCodeAccessRequest`, required

| Flag | Required | What |
|---|---|---|
| `--integration-id <value>` | no | The ID of the integration to remove code access from. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-gitlab-connect [options]`

- What: Connects a GitLab instance after checking its access token. Configure the GitLab webhook with the returned webhookSecret after a successful response. Only one GitLab connection is allowed per workspace. Token or connectivity failures return success=false and diagnostic error fields instead of creating a connection.
- Call: `mutation integrationGitlabConnect`, effect: write
- Body: `IntegrationGitlabConnectRequest`, required

| Flag | Required | What |
|---|---|---|
| `--access-token <value>` | no | GitLab access token for the instance being connected. Linear validates it before saving the connection and uses its reported scopes and expiry when available. |
| `--gitlab-url <value>` | no | Base URL of the GitLab instance, including its URL scheme. Linear uses this host for token validation and subsequent API requests. |
| `--validation-project-path <value>` | no | Optional path or numeric ID of a project to use for the setup health check. Set this when the GitLab tenant blocks non-project API endpoints. |
| `--readonly <value>` | no | Whether the access token is limited to a read-only scope. Used as a fallback when \`validationProjectPath\` is set and \`personal\_access\_tokens/self\` is unreachable. |
| `--expires-at <value>` | no | ISO timestamp when the access token expires. Used as a fallback when \`validationProjectPath\` is set and \`personal\_access\_tokens/self\` is unreachable. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-gitlab-rotate [options]`

- What: Rotates the GitLab token, revoking the previous token and saving its replacement.
- Call: `mutation integrationGitlabRotate`, effect: write
- Body: `IntegrationGitlabRotateRequest`, required

| Flag | Required | What |
|---|---|---|
| `--integration-id <value>` | no | UUID of the GitLab integration. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-gitlab-test-connection [options]`

- What: Tests the stored access token against a self-hosted GitLab instance, using the validation project when one is configured. A successful check clears the connection's authentication and transient failure state. On failure, inspect success and the error fields for provider or proxy diagnostics. This mutation does not support the GitLab.com OAuth connection.
- Call: `mutation integrationGitlabTestConnection`, effect: write
- Body: `IntegrationGitlabTestConnectionRequest`, required

| Flag | Required | What |
|---|---|---|
| `--integration-id <value>` | no | The ID of the GitLab integration to test. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-gitlab-update-rotation-settings [options]`

- What: Enables or disables automatic self-rotation of the GitLab token.
- Call: `mutation integrationGitlabUpdateRotationSettings`, effect: write
- Body: `IntegrationGitlabUpdateRotationSettingsRequest`, required

| Flag | Required | What |
|---|---|---|
| `--enabled <value>` | no | Whether Linear should automatically rotate the GitLab token. |
| `--integration-id <value>` | no | UUID of the GitLab integration. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-gitlab-update-token [options]`

- What: Replaces a GitLab integration's access token after validating the replacement against its existing host and validation project. The connection and webhook stay in place. Supply readonly and expiresAt when the instance cannot report that token information.
- Call: `mutation integrationGitlabUpdateToken`, effect: write
- Body: `IntegrationGitlabUpdateTokenRequest`, required

| Flag | Required | What |
|---|---|---|
| `--expires-at <value>` | no | The time at which the replacement token expires. Used when GitLab cannot return its expiry. |
| `--readonly <value>` | no | Whether the replacement token has read-only access. Required when GitLab cannot return its scopes. |
| `--access-token <value>` | no | Replacement GitLab access token. Validated before it replaces the current token. |
| `--integration-id <value>` | no | UUID of the GitLab integration. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-gong [options]`

- What: Connects Gong using an OAuth authorization code and its redirect URI. Requires the workspace's Gong integration plan feature and integration-creation permission. The workspace cannot already have an active Gong connection.
- Call: `mutation integrationGong`, effect: write
- Body: `IntegrationGongRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Gong OAuth redirect URI. |
| `--code <value>` | no | The Gong OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-google-sheets [options]`

- What: Connects Google Sheets using an OAuth grant that includes both access and refresh tokens. The workspace can have one active Google Sheets connection. This call saves the connection; use refreshGoogleSheetsData to request an export refresh.
- Call: `mutation integrationGoogleSheets`, effect: write
- Body: `IntegrationGoogleSheetsRequest`, required

| Flag | Required | What |
|---|---|---|
| `--code <value>` | no | The Google OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-has-scopes [options]`

- What: Checks whether an active integration has every requested OAuth scope recorded on its connection. Use missingScopes to decide whether to request another authorization grant. This does not contact the provider or verify that the current token still works.
- Call: `query integrationHasScopes`, effect: read
- Body: `IntegrationHasScopesRequest`, required

| Flag | Required | What |
|---|---|---|
| `--scopes <value>` | no | Required scopes. |
| `--integration-id <value>` | no | The integration ID. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-intercom [options]`

- What: Connects an Intercom workspace using an OAuth code and the redirect URI used during authorization. The workspace needs access to the support integration plan feature. Reconnecting the same Intercom workspace refreshes credentials and keeps its settings; disconnect first to switch to a different Intercom workspace. An Intercom workspace cannot be connected to another Linear workspace at the same time.
- Call: `mutation integrationIntercom`, effect: write
- Body: `IntegrationIntercomRequest`, required

| Flag | Required | What |
|---|---|---|
| `--domain-url <value>` | no | The Intercom domain URL to use for the integration. Defaults to app.intercom.com if not provided. |
| `--redirect-uri <value>` | no | The Intercom OAuth redirect URI. |
| `--code <value>` | no | The Intercom OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-intercom-delete`

- What: Uninstalls the Intercom connection and removes its Linear record. It also completes local cleanup when access was already revoked in Intercom. Calling this after the Linear connection has been removed returns an error.
- Call: `mutation integrationIntercomDelete`, effect: destructive
- Permission keys: `linear.delete`

## `lnr api integration-intercom-settings-update [options]`

- What: \[DEPRECATED\] Updates settings on the Intercom integration.
- Call: `mutation integrationIntercomSettingsUpdate`, effect: write, deprecated
- Body: `IntegrationIntercomSettingsUpdateRequest`, required

| Flag | Required | What |
|---|---|---|
| `--input <value>` | no | A partial Intercom integration settings object to update the integration settings with. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-jira-personal [options]`

- What: Links your Jira account to an existing workspace Jira integration. Supply either the OAuth authorization code for Jira Cloud or a personal access token for Jira Server. When the workspace has more than one possible Jira connection, supply workspaceIntegrationId to choose which one to link.
- Call: `mutation integrationJiraPersonal`, effect: write
- Body: `IntegrationJiraPersonalRequest`

| Flag | Required | What |
|---|---|---|
| `--workspace-integration-id <value>` | no | The workspace Jira integration to connect to. Required when the connection would otherwise be ambiguous. |
| `--code <value>` | no | The Jira OAuth code, when connecting using OAuth. |
| `--access-token <value>` | no | The Jira personal access token, when connecting using a PAT. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |

## `lnr api integration-loom`

- What: Enables Loom integration for the workspace.
- Call: `mutation integrationLoom`, effect: write, deprecated

## `lnr api integration-microsoft-personal-connect [options]`

- What: Links your Microsoft account to Linear. Its tenant must already be connected through a workspace Microsoft Teams integration. Reconnecting the same account refreshes credentials when the existing personal connection has an authentication error; otherwise, disconnect the existing personal connection before linking another account.
- Call: `mutation integrationMicrosoftPersonalConnect`, effect: write
- Body: `IntegrationMicrosoftPersonalConnectRequest`, required

| Flag | Required | What |
|---|---|---|
| `--redirect-uri <value>` | no | The Microsoft OAuth redirect URI. |
| `--code <value>` | no | The Microsoft OAuth code. |
| `--body <json>` | no | the request body as JSON; - reads it from stdin |
| `--body-file <path>` | no | the request body from a JSON file; - is stdin |
