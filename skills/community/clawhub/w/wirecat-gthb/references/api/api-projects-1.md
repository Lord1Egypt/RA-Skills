<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: projects, part 1

## Contents

- `get-field-for-org`
- `get-field-for-user`
- `get-for-org`
- `get-for-user`
- `get-org-item`
- `get-user-item`
- `list-fields-for-org`
- `list-fields-for-user`
- `list-for-org`
- `list-for-user`
- `list-items-for-org`
- `list-items-for-user`

## `gthb api projects get-field-for-org [options]`

- What: Get project field for organization
- Call: `GET /orgs/{org}/projectsV2/{project_number}/fields/{field_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--field-id <value>` | yes | The unique identifier of the field. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api projects get-field-for-user [options]`

- What: Get project field for user
- Call: `GET /users/{username}/projectsV2/{project_number}/fields/{field_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--field-id <value>` | yes | The unique identifier of the field. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api projects get-for-org [options]`

- What: Get project for organization
- Call: `GET /orgs/{org}/projectsV2/{project_number}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api projects get-for-user [options]`

- What: Get project for user
- Call: `GET /users/{username}/projectsV2/{project_number}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api projects get-org-item [options]`

- What: Get an item for an organization owned project
- Call: `GET /orgs/{org}/projectsV2/{project_number}/items/{item_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--item-id <value>` | yes | The unique identifier of the project item. |
| `--fields <value>` | no | Limit results to specific fields, by their IDs. If not specified, the title field will be returned. |

## `gthb api projects get-user-item [options]`

- What: Get an item for a user owned project
- Call: `GET /users/{username}/projectsV2/{project_number}/items/{item_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--item-id <value>` | yes | The unique identifier of the project item. |
| `--fields <value>` | no | Limit results to specific fields, by their IDs. If not specified, the title field will be returned. |

## `gthb api projects list-fields-for-org [options]`

- What: List project fields for organization
- Call: `GET /orgs/{org}/projectsV2/{project_number}/fields`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api projects list-fields-for-user [options]`

- What: List project fields for user
- Call: `GET /users/{username}/projectsV2/{project_number}/fields`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api projects list-for-org [options]`

- What: List projects for organization
- Call: `GET /orgs/{org}/projectsV2`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--q <value>` | no | Limit results to projects of the specified type. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api projects list-for-user [options]`

- What: List projects for user
- Call: `GET /users/{username}/projectsV2`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--q <value>` | no | Limit results to projects of the specified type. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api projects list-items-for-org [options]`

- What: List items for an organization owned project
- Call: `GET /orgs/{org}/projectsV2/{project_number}/items`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--q <value>` | no | Search query to filter items, see \[Filtering projects\](https://docs.github.com/issues/planning-and-tracking-with-projects/customizing-views-in-your-project/filtering-projects) for more information. |
| `--fields <value>` | no | Limit results to specific fields, by their IDs. If not specified, the title field will be returned. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api projects list-items-for-user [options]`

- What: List items for a user owned project
- Call: `GET /users/{username}/projectsV2/{project_number}/items`, effect: read

| Flag | Required | What |
|---|---|---|
| `--project-number <value>` | yes | The project's number. |
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--q <value>` | no | Search query to filter items, see \[Filtering projects\](https://docs.github.com/issues/planning-and-tracking-with-projects/customizing-views-in-your-project/filtering-projects) for more information. |
| `--fields <value>` | no | Limit results to specific fields, by their IDs. If not specified, the title field will be returned. |
