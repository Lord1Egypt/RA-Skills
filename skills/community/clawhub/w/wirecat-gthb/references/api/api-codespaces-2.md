<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: codespaces, part 2

## `gthb api codespaces list-repositories-for-secret-for-authenticated-user [options]`

- What: List selected repositories for a user secret
- Call: `GET /user/codespaces/secrets/{secret_name}/repositories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--secret-name <value>` | yes | The name of the secret. |

## `gthb api codespaces list-secrets-for-authenticated-user [options]`

- What: List secrets for the authenticated user
- Call: `GET /user/codespaces/secrets`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `secrets`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api codespaces list-selected-repos-for-org-secret [options]`

- What: List selected repositories for an organization secret
- Call: `GET /orgs/{org}/codespaces/secrets/{secret_name}/repositories`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `repositories`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--secret-name <value>` | yes | The name of the secret. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api codespaces pre-flight-with-repo-for-authenticated-user [options]`

- What: Get default attributes for a codespace
- Call: `GET /repos/{owner}/{repo}/codespaces/new`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--ref <value>` | no | The branch or commit to check for a default devcontainer path. If not specified, the default branch will be checked. |
| `--client-ip <value>` | no | An alternative IP for default location auto-detection, such as when proxying a request. |

## `gthb api codespaces repo-machines-for-authenticated-user [options]`

- What: List available machine types for a repository
- Call: `GET /repos/{owner}/{repo}/codespaces/machines`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--location <value>` | no | The location to check for available machines. Assigned by IP if not provided. |
| `--client-ip <value>` | no | IP for location auto-detection when proxying a request |
| `--ref <value>` | no | The branch or commit to check for prebuild availability and devcontainer restrictions. |
