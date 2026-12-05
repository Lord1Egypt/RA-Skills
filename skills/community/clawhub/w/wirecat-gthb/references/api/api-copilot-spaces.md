<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: copilot-spaces

## `gthb api copilot-spaces get-for-org [options]`

- What: Get an organization Copilot Space
- Call: `GET /orgs/{org}/copilot-spaces/{space_number}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--space-number <value>` | yes | The unique identifier of the Copilot Space. |

## `gthb api copilot-spaces get-for-user [options]`

- What: Get a Copilot Space for a user
- Call: `GET /users/{username}/copilot-spaces/{space_number}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--space-number <value>` | yes | The unique identifier of the Copilot Space. |

## `gthb api copilot-spaces list-collaborators-for-org [options]`

- What: List collaborators for an organization Copilot Space
- Call: `GET /orgs/{org}/copilot-spaces/{space_number}/collaborators`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--space-number <value>` | yes | The unique identifier of the Copilot Space. |

## `gthb api copilot-spaces list-collaborators-for-user [options]`

- What: List collaborators for a Copilot Space for a user
- Call: `GET /users/{username}/copilot-spaces/{space_number}/collaborators`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--space-number <value>` | yes | The unique identifier of the Copilot Space. |

## `gthb api copilot-spaces list-for-org [options]`

- What: List organization Copilot Spaces
- Call: `GET /orgs/{org}/copilot-spaces`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. |

## `gthb api copilot-spaces list-for-user [options]`

- What: List Copilot Spaces for a user
- Call: `GET /users/{username}/copilot-spaces`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. |
