<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: agent-tasks

## `gthb api agent-tasks get-task-by-id [options]`

- What: Get a task by ID
- Call: `GET /agents/tasks/{task_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--task-id <value>` | yes | The unique identifier of the task. |

## `gthb api agent-tasks get-task-by-repo-and-id [options]`

- What: Get a task by repo
- Call: `GET /agents/repos/{owner}/{repo}/tasks/{task_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository. The name is not case sensitive. |
| `--task-id <value>` | yes | The unique identifier of the task. |

## `gthb api agent-tasks list-tasks [options]`

- What: List tasks
- Call: `GET /agents/tasks`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `tasks`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). |
| `--page <value>` | no | The page number of the results to fetch. |
| `--sort <value>` | no | The field to sort results by. Can be \`updated\_at\` or \`created\_at\`. |
| `--direction <value>` | no | The direction to sort results. Can be \`asc\` or \`desc\`. |
| `--state <value>` | no | Comma-separated list of task states to filter by. Can be any combination of: \`queued\`, \`in\_progress\`, \`completed\`, \`failed\`, \`idle\`, \`waiting\_for\_user\`, \`timed\_out\`, \`cancelled\`. |
| `--is-archived <value>` | no | Filter by archived status. When \`true\`, returns only archived tasks. When \`false\` or omitted, returns only non-archived tasks. Defaults to \`false\`. |
| `--since <value>` | no | Only show tasks updated at or after this time (ISO 8601 timestamp) |
| `--all` | no | read every page, as the API pages it |

## `gthb api agent-tasks list-tasks-for-repo [options]`

- What: List tasks for repository
- Call: `GET /agents/repos/{owner}/{repo}/tasks`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `tasks`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). |
| `--page <value>` | no | The page number of the results to fetch. |
| `--sort <value>` | no | The field to sort results by. Can be \`updated\_at\` or \`created\_at\`. |
| `--direction <value>` | no | The direction to sort results. Can be \`asc\` or \`desc\`. |
| `--state <value>` | no | Comma-separated list of task states to filter by. Can be any combination of: \`queued\`, \`in\_progress\`, \`completed\`, \`failed\`, \`idle\`, \`waiting\_for\_user\`, \`timed\_out\`, \`cancelled\`. |
| `--is-archived <value>` | no | Filter by archived status. When \`true\`, returns only archived tasks. When \`false\` or omitted, returns only non-archived tasks. Defaults to \`false\`. |
| `--since <value>` | no | Only show tasks updated at or after this time (ISO 8601 timestamp) |
| `--creator-id <value>` | no | Filter tasks by creator user ID. Accepts one or more user IDs. |
| `--all` | no | read every page, as the API pages it |
