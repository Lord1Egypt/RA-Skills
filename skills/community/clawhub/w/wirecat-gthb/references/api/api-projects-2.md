<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: projects, part 2

## `gthb api projects list-view-items-for-org [options]`

- What: List items for an organization project view
- Call: `GET /orgs/{org}/projectsV2/{project_number}/views/{view_number}/items`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--view-number <value>` | yes | The number that identifies the project view. |
| `--fields <value>` | no | Limit results to specific fields, by their IDs. If not specified, the |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api projects list-view-items-for-user [options]`

- What: List items for a user project view
- Call: `GET /users/{username}/projectsV2/{project_number}/views/{view_number}/items`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--view-number <value>` | yes | The number that identifies the project view. |
| `--fields <value>` | no | Limit results to specific fields, by their IDs. If not specified, the |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
