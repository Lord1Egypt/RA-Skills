<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: agent-automations

## Contents

- `get-automation-revision`
- `get-repo-automation`
- `list-automation-revisions`
- `list-automations`
- `list-available-repo-automation-tools`
- `list-available-repo-automation-triggers`
- `list-repo-automation-tasks`
- `list-repo-automations`

## `gthb api agent-automations get-automation-revision [options]`

- What: Get an automation revision
- Call: `GET /agents/repos/{owner}/{repo}/automations/{automation_id}/revisions/{revision_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository. The name is not case sensitive. |
| `--automation-id <value>` | yes | The unique identifier of the automation. |
| `--revision-id <value>` | yes | The unique identifier of the automation revision. |

## `gthb api agent-automations get-repo-automation [options]`

- What: Get an automation
- Call: `GET /agents/repos/{owner}/{repo}/automations/{automation_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository. The name is not case sensitive. |
| `--automation-id <value>` | yes | The unique identifier of the automation. |

## `gthb api agent-automations list-automation-revisions [options]`

- What: List revisions for an automation
- Call: `GET /agents/repos/{owner}/{repo}/automations/{automation_id}/revisions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository. The name is not case sensitive. |
| `--automation-id <value>` | yes | The unique identifier of the automation. |
| `--cursor <value>` | no | Opaque cursor identifying where to continue reading revision history, |
| `--per-page <value>` | no | The number of results per page (max 100). |

## `gthb api agent-automations list-automations [options]`

- What: List automations for user
- Call: `GET /agents/automations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--page <value>` | no | The page number of the results to fetch. |
| `--per-page <value>` | no | The number of results per page (max 100). |
| `--type <value>` | no | Filter automations by type. \`personal\` returns automations owned by their creator, \`shared\` returns automations owned by the repository. Omit to return both. |

## `gthb api agent-automations list-available-repo-automation-tools [options]`

- What: List available automation tools for a repository
- Call: `GET /agents/repos/{owner}/{repo}/automations/available-tools`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository. The name is not case sensitive. |

## `gthb api agent-automations list-available-repo-automation-triggers [options]`

- What: List available automation triggers for a repository
- Call: `GET /agents/repos/{owner}/{repo}/automations/available-triggers`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository. The name is not case sensitive. |

## `gthb api agent-automations list-repo-automation-tasks [options]`

- What: List tasks for an automation in a repository
- Call: `GET /agents/repos/{owner}/{repo}/automations/{automation_id}/tasks`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `tasks`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository. The name is not case sensitive. |
| `--automation-id <value>` | yes | The unique identifier of the automation. |
| `--per-page <value>` | no | The number of results per page (max 100). |
| `--page <value>` | no | The page number of the results to fetch. |
| `--sort <value>` | no | The field to sort results by. Can be \`updated\_at\` or \`created\_at\`. |
| `--direction <value>` | no | The direction to sort results. Can be \`asc\` or \`desc\`. |
| `--state <value>` | no | Comma-separated list of task states to filter by. Can be any combination of: \`queued\`, \`in\_progress\`, \`completed\`, \`failed\`, \`idle\`, \`waiting\_for\_user\`, \`timed\_out\`, \`cancelled\`. |
| `--is-archived <value>` | no | Filter by archived status. When \`true\`, returns only archived tasks. When \`false\` or omitted, returns only non-archived tasks. Defaults to \`false\`. |
| `--all` | no | read every page, as the API pages it |

## `gthb api agent-automations list-repo-automations [options]`

- What: List automations for a repository
- Call: `GET /agents/repos/{owner}/{repo}/automations`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `automations`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository. The name is not case sensitive. |
| `--page <value>` | no | The page number of the results to fetch. |
| `--per-page <value>` | no | The number of results per page (max 100). |
| `--type <value>` | no | Filter automations by type. \`personal\` returns automations owned by their creator, \`shared\` returns automations owned by the repository. Omit to return both. |
| `--all` | no | read every page, as the API pages it |
