<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: actions, part 2

## Contents

- `get-environment-secret`
- `get-fork-pr-contributor-approval-permissions-organization`
- `get-fork-pr-contributor-approval-permissions-repository`
- `get-github-actions-default-workflow-permissions-organization`
- `get-github-actions-default-workflow-permissions-repository`
- `get-github-actions-permissions-organization`
- `get-github-actions-permissions-repository`
- `get-hosted-runner-for-org`
- `get-hosted-runners-github-owned-images-for-org`
- `get-hosted-runners-limits-for-org`
- `get-hosted-runners-machine-specs-for-org`
- `get-hosted-runners-partner-images-for-org`
- `get-hosted-runners-platforms-for-org`
- `get-job-for-workflow-run`
- `get-org-actions-policies`
- `get-org-actions-policy`
- `get-org-public-key`
- `get-org-secret`
- `get-pending-deployments-for-run`
- `get-private-repo-fork-pr-workflows-settings-organization`
- `get-private-repo-fork-pr-workflows-settings-repository`
- `get-repo-actions-policies`
- `get-repo-actions-policy`

## `gthb api actions get-environment-secret [options]`

- What: Get an environment secret
- Call: `GET /repos/{owner}/{repo}/environments/{environment_name}/secrets/{secret_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--environment-name <value>` | yes | The name of the environment. The name must be URL encoded. For example, any slashes in the name must be replaced with \`%2F\`. |
| `--secret-name <value>` | yes | The name of the secret. |

## `gthb api actions get-fork-pr-contributor-approval-permissions-organization [options]`

- What: Get fork PR contributor approval permissions for an organization
- Call: `GET /orgs/{org}/actions/permissions/fork-pr-contributor-approval`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-fork-pr-contributor-approval-permissions-repository [options]`

- What: Get fork PR contributor approval permissions for a repository
- Call: `GET /repos/{owner}/{repo}/actions/permissions/fork-pr-contributor-approval`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-github-actions-default-workflow-permissions-organization [options]`

- What: Get default workflow permissions for an organization
- Call: `GET /orgs/{org}/actions/permissions/workflow`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-github-actions-default-workflow-permissions-repository [options]`

- What: Get default workflow permissions for a repository
- Call: `GET /repos/{owner}/{repo}/actions/permissions/workflow`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-github-actions-permissions-organization [options]`

- What: Get GitHub Actions permissions for an organization
- Call: `GET /orgs/{org}/actions/permissions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-github-actions-permissions-repository [options]`

- What: Get GitHub Actions permissions for a repository
- Call: `GET /repos/{owner}/{repo}/actions/permissions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-hosted-runner-for-org [options]`

- What: Get a GitHub-hosted runner for an organization
- Call: `GET /orgs/{org}/actions/hosted-runners/{hosted_runner_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--hosted-runner-id <value>` | yes | Unique identifier of the GitHub-hosted runner. |

## `gthb api actions get-hosted-runners-github-owned-images-for-org [options]`

- What: Get GitHub-owned images for GitHub-hosted runners in an organization
- Call: `GET /orgs/{org}/actions/hosted-runners/images/github-owned`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-hosted-runners-limits-for-org [options]`

- What: Get limits on GitHub-hosted runners for an organization
- Call: `GET /orgs/{org}/actions/hosted-runners/limits`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-hosted-runners-machine-specs-for-org [options]`

- What: Get GitHub-hosted runners machine specs for an organization
- Call: `GET /orgs/{org}/actions/hosted-runners/machine-sizes`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-hosted-runners-partner-images-for-org [options]`

- What: Get partner images for GitHub-hosted runners in an organization
- Call: `GET /orgs/{org}/actions/hosted-runners/images/partner`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-hosted-runners-platforms-for-org [options]`

- What: Get platforms for GitHub-hosted runners in an organization
- Call: `GET /orgs/{org}/actions/hosted-runners/platforms`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-job-for-workflow-run [options]`

- What: Get a job for a workflow run
- Call: `GET /repos/{owner}/{repo}/actions/jobs/{job_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--job-id <value>` | yes | The unique identifier of the job. |

## `gthb api actions get-org-actions-policies [options]`

- What: List organization Actions policies
- Call: `GET /orgs/{org}/actions/policies`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `policies`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--has-parents <value>` | no | Include policies configured at higher levels that apply to this organization |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions get-org-actions-policy [options]`

- What: Get an organization Actions policy
- Call: `GET /orgs/{org}/actions/policies/{policy_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--policy-id <value>` | yes | The ID of the policy. |

## `gthb api actions get-org-public-key [options]`

- What: Get an organization public key
- Call: `GET /orgs/{org}/actions/secrets/public-key`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-org-secret [options]`

- What: Get an organization secret
- Call: `GET /orgs/{org}/actions/secrets/{secret_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--secret-name <value>` | yes | The name of the secret. |

## `gthb api actions get-pending-deployments-for-run [options]`

- What: Get pending deployments for a workflow run
- Call: `GET /repos/{owner}/{repo}/actions/runs/{run_id}/pending_deployments`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--run-id <value>` | yes | The unique identifier of the workflow run. |

## `gthb api actions get-private-repo-fork-pr-workflows-settings-organization [options]`

- What: Get private repo fork PR workflow settings for an organization
- Call: `GET /orgs/{org}/actions/permissions/fork-pr-workflows-private-repos`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-private-repo-fork-pr-workflows-settings-repository [options]`

- What: Get private repo fork PR workflow settings for a repository
- Call: `GET /repos/{owner}/{repo}/actions/permissions/fork-pr-workflows-private-repos`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-repo-actions-policies [options]`

- What: List repository Actions policies
- Call: `GET /repos/{owner}/{repo}/actions/policies`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `policies`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--has-parents <value>` | no | Include policies configured at higher levels that apply to this repository |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions get-repo-actions-policy [options]`

- What: Get a repository Actions policy
- Call: `GET /repos/{owner}/{repo}/actions/policies/{policy_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--policy-id <value>` | yes | The ID of the policy. |
