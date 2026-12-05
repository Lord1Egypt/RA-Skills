<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: actions, part 4

## Contents

- `list-custom-image-versions-for-org`
- `list-custom-images-for-org`
- `list-environment-secrets`
- `list-github-hosted-runners-in-group-for-org`
- `list-hosted-runners-for-org`
- `list-jobs-for-workflow-run`
- `list-jobs-for-workflow-run-attempt`
- `list-labels-for-self-hosted-runner-for-org`
- `list-labels-for-self-hosted-runner-for-repo`
- `list-org-secrets`
- `list-repo-access-to-self-hosted-runner-group-in-org`
- `list-repo-organization-secrets`

## `gthb api actions list-custom-image-versions-for-org [options]`

- What: List image versions of a custom image for an organization
- Call: `GET /orgs/{org}/actions/hosted-runners/images/custom/{image_definition_id}/versions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--image-definition-id <value>` | yes | Image definition ID of custom image |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions list-custom-images-for-org [options]`

- What: List custom images for an organization
- Call: `GET /orgs/{org}/actions/hosted-runners/images/custom`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions list-environment-secrets [options]`

- What: List environment secrets
- Call: `GET /repos/{owner}/{repo}/environments/{environment_name}/secrets`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `secrets`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--environment-name <value>` | yes | The name of the environment. The name must be URL encoded. For example, any slashes in the name must be replaced with \`%2F\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions list-github-hosted-runners-in-group-for-org [options]`

- What: List GitHub-hosted runners in a group for an organization
- Call: `GET /orgs/{org}/actions/runner-groups/{runner_group_id}/hosted-runners`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `runners`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--runner-group-id <value>` | yes | Unique identifier of the self-hosted runner group. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions list-hosted-runners-for-org [options]`

- What: List GitHub-hosted runners for an organization
- Call: `GET /orgs/{org}/actions/hosted-runners`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `runners`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions list-jobs-for-workflow-run [options]`

- What: List jobs for a workflow run
- Call: `GET /repos/{owner}/{repo}/actions/runs/{run_id}/jobs`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `jobs`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--run-id <value>` | yes | The unique identifier of the workflow run. |
| `--filter <value>` | no | Filters jobs by their \`completed\_at\` timestamp. \`latest\` returns jobs from the most recent execution of the workflow run. \`all\` returns all jobs for a workflow run, including from old executions of the workflow run. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions list-jobs-for-workflow-run-attempt [options]`

- What: List jobs for a workflow run attempt
- Call: `GET /repos/{owner}/{repo}/actions/runs/{run_id}/attempts/{attempt_number}/jobs`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `jobs`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--run-id <value>` | yes | The unique identifier of the workflow run. |
| `--attempt-number <value>` | yes | The attempt number of the workflow run. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions list-labels-for-self-hosted-runner-for-org [options]`

- What: List labels for a self-hosted runner for an organization
- Call: `GET /orgs/{org}/actions/runners/{runner_id}/labels`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--runner-id <value>` | yes | Unique identifier of the self-hosted runner. |

## `gthb api actions list-labels-for-self-hosted-runner-for-repo [options]`

- What: List labels for a self-hosted runner for a repository
- Call: `GET /repos/{owner}/{repo}/actions/runners/{runner_id}/labels`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--runner-id <value>` | yes | Unique identifier of the self-hosted runner. |

## `gthb api actions list-org-secrets [options]`

- What: List organization secrets
- Call: `GET /orgs/{org}/actions/secrets`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `secrets`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions list-repo-access-to-self-hosted-runner-group-in-org [options]`

- What: List repository access to a self-hosted runner group in an organization
- Call: `GET /orgs/{org}/actions/runner-groups/{runner_group_id}/repositories`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `repositories`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--runner-group-id <value>` | yes | Unique identifier of the self-hosted runner group. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions list-repo-organization-secrets [options]`

- What: List repository organization secrets
- Call: `GET /repos/{owner}/{repo}/actions/organization-secrets`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `secrets`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |
