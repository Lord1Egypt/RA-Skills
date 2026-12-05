<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: actions, part 3

## Contents

- `get-repo-public-key`
- `get-repo-secret`
- `get-reviews-for-run`
- `get-runner-version-deprecation-for-org`
- `get-runner-version-deprecation-for-repo`
- `get-self-hosted-runner-for-org`
- `get-self-hosted-runner-for-repo`
- `get-self-hosted-runner-group-for-org`
- `get-self-hosted-runners-permissions-organization`
- `get-workflow`
- `get-workflow-access-to-repository`
- `get-workflow-run`
- `get-workflow-run-attempt`
- `get-workflow-run-usage`
- `get-workflow-usage`
- `list-artifacts-for-repo`
- `list-concurrency-groups-for-repository`
- `list-concurrency-groups-for-workflow-run`

## `gthb api actions get-repo-public-key [options]`

- What: Get a repository public key
- Call: `GET /repos/{owner}/{repo}/actions/secrets/public-key`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-repo-secret [options]`

- What: Get a repository secret
- Call: `GET /repos/{owner}/{repo}/actions/secrets/{secret_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--secret-name <value>` | yes | The name of the secret. |

## `gthb api actions get-reviews-for-run [options]`

- What: Get the review history for a workflow run
- Call: `GET /repos/{owner}/{repo}/actions/runs/{run_id}/approvals`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--run-id <value>` | yes | The unique identifier of the workflow run. |

## `gthb api actions get-runner-version-deprecation-for-org [options]`

- What: Get runner version end-of-life schedule for an organization
- Call: `GET /orgs/{org}/actions/runners/deprecations/{version}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--version-name <value>` | yes | The runner version to look up. |

## `gthb api actions get-runner-version-deprecation-for-repo [options]`

- What: Get runner version end-of-life schedule for a repository
- Call: `GET /repos/{owner}/{repo}/actions/runners/deprecations/{version}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--version-name <value>` | yes | The runner version to look up. |

## `gthb api actions get-self-hosted-runner-for-org [options]`

- What: Get a self-hosted runner for an organization
- Call: `GET /orgs/{org}/actions/runners/{runner_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--runner-id <value>` | yes | Unique identifier of the self-hosted runner. |

## `gthb api actions get-self-hosted-runner-for-repo [options]`

- What: Get a self-hosted runner for a repository
- Call: `GET /repos/{owner}/{repo}/actions/runners/{runner_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--runner-id <value>` | yes | Unique identifier of the self-hosted runner. |

## `gthb api actions get-self-hosted-runner-group-for-org [options]`

- What: Get a self-hosted runner group for an organization
- Call: `GET /orgs/{org}/actions/runner-groups/{runner_group_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--runner-group-id <value>` | yes | Unique identifier of the self-hosted runner group. |

## `gthb api actions get-self-hosted-runners-permissions-organization [options]`

- What: Get self-hosted runners settings for an organization
- Call: `GET /orgs/{org}/actions/permissions/self-hosted-runners`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-workflow [options]`

- What: Get a workflow
- Call: `GET /repos/{owner}/{repo}/actions/workflows/{workflow_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--workflow-id <value>` | yes | The ID of the workflow. You can also pass the workflow file name as a string. |

## `gthb api actions get-workflow-access-to-repository [options]`

- What: Get the level of access for workflows outside of the repository
- Call: `GET /repos/{owner}/{repo}/actions/permissions/access`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-workflow-run [options]`

- What: Get a workflow run
- Call: `GET /repos/{owner}/{repo}/actions/runs/{run_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--run-id <value>` | yes | The unique identifier of the workflow run. |
| `--exclude-pull-requests <value>` | no | If \`true\` pull requests are omitted from the response (empty array). |

## `gthb api actions get-workflow-run-attempt [options]`

- What: Get a workflow run attempt
- Call: `GET /repos/{owner}/{repo}/actions/runs/{run_id}/attempts/{attempt_number}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--run-id <value>` | yes | The unique identifier of the workflow run. |
| `--attempt-number <value>` | yes | The attempt number of the workflow run. |
| `--exclude-pull-requests <value>` | no | If \`true\` pull requests are omitted from the response (empty array). |

## `gthb api actions get-workflow-run-usage [options]`

- What: Get workflow run usage
- Call: `GET /repos/{owner}/{repo}/actions/runs/{run_id}/timing`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--run-id <value>` | yes | The unique identifier of the workflow run. |

## `gthb api actions get-workflow-usage [options]`

- What: Get workflow usage
- Call: `GET /repos/{owner}/{repo}/actions/workflows/{workflow_id}/timing`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--workflow-id <value>` | yes | The ID of the workflow. You can also pass the workflow file name as a string. |

## `gthb api actions list-artifacts-for-repo [options]`

- What: List artifacts for a repository
- Call: `GET /repos/{owner}/{repo}/actions/artifacts`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `artifacts`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--name <value>` | no | The name field of an artifact. When specified, only artifacts with this name will be returned. |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions list-concurrency-groups-for-repository [options]`

- What: List concurrency groups for a repository
- Call: `GET /repos/{owner}/{repo}/actions/concurrency_groups`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api actions list-concurrency-groups-for-workflow-run [options]`

- What: List concurrency groups for a workflow run
- Call: `GET /repos/{owner}/{repo}/actions/runs/{run_id}/concurrency_groups`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--run-id <value>` | yes | The unique identifier of the workflow run. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
