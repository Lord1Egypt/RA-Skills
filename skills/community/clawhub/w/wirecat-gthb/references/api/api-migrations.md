<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: migrations

## `gthb api migrations get-commit-authors [options]`

- What: Get commit authors
- Call: `GET /repos/{owner}/{repo}/import/authors`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--since <value>` | no | A user ID. Only return users with an ID greater than this ID. |

## `gthb api migrations get-import-status [options]`

- What: Get an import status
- Call: `GET /repos/{owner}/{repo}/import`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api migrations get-large-files [options]`

- What: Get large files
- Call: `GET /repos/{owner}/{repo}/import/large_files`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api migrations get-status-for-authenticated-user [options]`

- What: Get a user migration status
- Call: `GET /user/migrations/{migration_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--migration-id <value>` | yes | The unique identifier of the migration. |
| `--exclude <value>` | no | exclude |

## `gthb api migrations get-status-for-org [options]`

- What: Get an organization migration status
- Call: `GET /orgs/{org}/migrations/{migration_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--migration-id <value>` | yes | The unique identifier of the migration. |
| `--exclude <value>` | no | Exclude attributes from the API response to improve performance |

## `gthb api migrations list-for-authenticated-user [options]`

- What: List user migrations
- Call: `GET /user/migrations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api migrations list-for-org [options]`

- What: List organization migrations
- Call: `GET /orgs/{org}/migrations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--exclude <value>` | no | Exclude attributes from the API response to improve performance |

## `gthb api migrations list-repos-for-authenticated-user [options]`

- What: List repositories for a user migration
- Call: `GET /user/migrations/{migration_id}/repositories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--migration-id <value>` | yes | The unique identifier of the migration. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api migrations list-repos-for-org [options]`

- What: List repositories in an organization migration
- Call: `GET /orgs/{org}/migrations/{migration_id}/repositories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--migration-id <value>` | yes | The unique identifier of the migration. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
