<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: actions, part 1

## Contents

- `get-actions-cache-list`
- `get-actions-cache-retention-limit-for-enterprise`
- `get-actions-cache-retention-limit-for-organization`
- `get-actions-cache-retention-limit-for-repository`
- `get-actions-cache-storage-limit-for-enterprise`
- `get-actions-cache-storage-limit-for-organization`
- `get-actions-cache-storage-limit-for-repository`
- `get-actions-cache-usage`
- `get-actions-cache-usage-by-repo-for-org`
- `get-actions-cache-usage-for-org`
- `get-allowed-actions-organization`
- `get-allowed-actions-repository`
- `get-artifact`
- `get-artifact-and-log-retention-settings-organization`
- `get-artifact-and-log-retention-settings-repository`
- `get-concurrency-group-for-repository`
- `get-custom-image-for-org`
- `get-custom-image-version-for-org`
- `get-custom-oidc-sub-claim-for-repo`
- `get-environment-public-key`

## `gthb api actions get-actions-cache-list [options]`

- What: List GitHub Actions caches for a repository
- Call: `GET /repos/{owner}/{repo}/actions/caches`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `actions_caches`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--ref <value>` | no | The full Git reference for narrowing down the cache. The \`ref\` for a branch should be formatted as \`refs/heads/&lt;branch name&gt;\`. To reference a pull request use \`refs/pull/&lt;number&gt;/merge\`. |
| `--key <value>` | no | An explicit key or prefix for identifying the cache |
| `--sort <value>` | no | The property to sort the results by. \`created\_at\` means when the cache was created. \`last\_accessed\_at\` means when the cache was last accessed. \`size\_in\_bytes\` is the size of the cache in bytes. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions get-actions-cache-retention-limit-for-enterprise [options]`

- What: Get GitHub Actions cache retention limit for an enterprise
- Call: `GET /enterprises/{enterprise}/actions/cache/retention-limit`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |

## `gthb api actions get-actions-cache-retention-limit-for-organization [options]`

- What: Get GitHub Actions cache retention limit for an organization
- Call: `GET /organizations/{org}/actions/cache/retention-limit`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-actions-cache-retention-limit-for-repository [options]`

- What: Get GitHub Actions cache retention limit for a repository
- Call: `GET /repos/{owner}/{repo}/actions/cache/retention-limit`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-actions-cache-storage-limit-for-enterprise [options]`

- What: Get GitHub Actions cache storage limit for an enterprise
- Call: `GET /enterprises/{enterprise}/actions/cache/storage-limit`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |

## `gthb api actions get-actions-cache-storage-limit-for-organization [options]`

- What: Get GitHub Actions cache storage limit for an organization
- Call: `GET /organizations/{org}/actions/cache/storage-limit`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-actions-cache-storage-limit-for-repository [options]`

- What: Get GitHub Actions cache storage limit for a repository
- Call: `GET /repos/{owner}/{repo}/actions/cache/storage-limit`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-actions-cache-usage [options]`

- What: Get GitHub Actions cache usage for a repository
- Call: `GET /repos/{owner}/{repo}/actions/cache/usage`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-actions-cache-usage-by-repo-for-org [options]`

- What: List repositories with GitHub Actions cache usage for an organization
- Call: `GET /orgs/{org}/actions/cache/usage-by-repository`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `repository_cache_usages`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions get-actions-cache-usage-for-org [options]`

- What: Get GitHub Actions cache usage for an organization
- Call: `GET /orgs/{org}/actions/cache/usage`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-allowed-actions-organization [options]`

- What: Get allowed actions and reusable workflows for an organization
- Call: `GET /orgs/{org}/actions/permissions/selected-actions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-allowed-actions-repository [options]`

- What: Get allowed actions and reusable workflows for a repository
- Call: `GET /repos/{owner}/{repo}/actions/permissions/selected-actions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-artifact [options]`

- What: Get an artifact
- Call: `GET /repos/{owner}/{repo}/actions/artifacts/{artifact_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--artifact-id <value>` | yes | The unique identifier of the artifact. |

## `gthb api actions get-artifact-and-log-retention-settings-organization [options]`

- What: Get artifact and log retention settings for an organization
- Call: `GET /orgs/{org}/actions/permissions/artifact-and-log-retention`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api actions get-artifact-and-log-retention-settings-repository [options]`

- What: Get artifact and log retention settings for a repository
- Call: `GET /repos/{owner}/{repo}/actions/permissions/artifact-and-log-retention`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-concurrency-group-for-repository [options]`

- What: Get a concurrency group for a repository
- Call: `GET /repos/{owner}/{repo}/actions/concurrency_groups/{concurrency_group_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--concurrency-group-name <value>` | yes | The name of the concurrency group. |
| `--ahead-of-run <value>` | no | Filter to items ahead of this workflow run ID in the queue, plus the run itself. |
| `--ahead-of-job <value>` | no | Filter to items ahead of this job ID in the queue, plus the job itself. |

## `gthb api actions get-custom-image-for-org [options]`

- What: Get a custom image definition for GitHub Actions Hosted Runners
- Call: `GET /orgs/{org}/actions/hosted-runners/images/custom/{image_definition_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--image-definition-id <value>` | yes | Image definition ID of custom image |

## `gthb api actions get-custom-image-version-for-org [options]`

- What: Get an image version of a custom image for GitHub Actions Hosted Runners
- Call: `GET /orgs/{org}/actions/hosted-runners/images/custom/{image_definition_id}/versions/{version}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--image-definition-id <value>` | yes | Image definition ID of custom image |
| `--version-name <value>` | yes | Version of a custom image |

## `gthb api actions get-custom-oidc-sub-claim-for-repo [options]`

- What: Get the customization template for an OIDC subject claim for a repository
- Call: `GET /repos/{owner}/{repo}/actions/oidc/customization/sub`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api actions get-environment-public-key [options]`

- What: Get an environment public key
- Call: `GET /repos/{owner}/{repo}/environments/{environment_name}/secrets/public-key`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--environment-name <value>` | yes | The name of the environment. The name must be URL encoded. For example, any slashes in the name must be replaced with \`%2F\`. |
