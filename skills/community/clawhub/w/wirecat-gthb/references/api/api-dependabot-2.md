<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: dependabot, part 2

## `gthb api dependabot list-org-secrets [options]`

- What: List organization secrets
- Call: `GET /orgs/{org}/dependabot/secrets`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `secrets`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api dependabot list-repo-secrets [options]`

- What: List repository secrets
- Call: `GET /repos/{owner}/{repo}/dependabot/secrets`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `secrets`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api dependabot list-selected-repos-for-org-secret [options]`

- What: List selected repositories for an organization secret
- Call: `GET /orgs/{org}/dependabot/secrets/{secret_name}/repositories`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `repositories`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--secret-name <value>` | yes | The name of the secret. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api dependabot repository-access-for-enterprise [options]`

- What: Lists the repositories Dependabot can access in an enterprise
- Call: `GET /enterprises/{enterprise}/dependabot/repository-access`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `accessible_repositories`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |
| `--page <value>` | no | The page number of results to fetch. |
| `--per-page <value>` | no | Number of results per page. |
| `--all` | no | read every page, as the API pages it |

## `gthb api dependabot repository-access-for-org [options]`

- What: Lists the repositories Dependabot can access in an organization
- Call: `GET /orgs/{org}/dependabot/repository-access`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `accessible_repositories`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--page <value>` | no | The page number of results to fetch. |
| `--per-page <value>` | no | Number of results per page. |
| `--all` | no | read every page, as the API pages it |
