<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: teams

## Contents

- `check-permissions-for-repo-in-org`
- `check-permissions-for-repo-legacy`
- `get-by-name`
- `get-legacy`
- `get-member-legacy`
- `get-membership-for-user-in-org`
- `get-membership-for-user-legacy`
- `list`
- `list-child-in-org`
- `list-child-legacy`
- `list-for-authenticated-user`
- `list-members-in-org`
- `list-members-legacy`
- `list-pending-invitations-in-org`
- `list-pending-invitations-legacy`
- `list-repos-in-org`
- `list-repos-legacy`

## `gthb api teams check-permissions-for-repo-in-org [options]`

- What: Check team permissions for a repository
- Call: `GET /orgs/{org}/teams/{team_slug}/repos/{owner}/{repo}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--team-slug <value>` | yes | The slug of the team name. |
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api teams check-permissions-for-repo-legacy [options]`

- What: Check team permissions for a repository (Legacy)
- Call: `GET /teams/{team_id}/repos/{owner}/{repo}`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | The unique identifier of the team. |
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api teams get-by-name [options]`

- What: Get a team by name
- Call: `GET /orgs/{org}/teams/{team_slug}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--team-slug <value>` | yes | The slug of the team name. |

## `gthb api teams get-legacy [options]`

- What: Get a team (Legacy)
- Call: `GET /teams/{team_id}`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | The unique identifier of the team. |

## `gthb api teams get-member-legacy [options]`

- What: Get team member (Legacy)
- Call: `GET /teams/{team_id}/members/{username}`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | The unique identifier of the team. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api teams get-membership-for-user-in-org [options]`

- What: Get team membership for a user
- Call: `GET /orgs/{org}/teams/{team_slug}/memberships/{username}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--team-slug <value>` | yes | The slug of the team name. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api teams get-membership-for-user-legacy [options]`

- What: Get team membership for a user (Legacy)
- Call: `GET /teams/{team_id}/memberships/{username}`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | The unique identifier of the team. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api teams list [options]`

- What: List teams
- Call: `GET /orgs/{org}/teams`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--team-type <value>` | no | Filter team results by their type. For more information, see "\[What kind of team should I use?\](https://docs.github.com/admin/concepts/enterprise-fundamentals/teams-in-an-enterprise#what-kind-of-team-should-i-use)" |

## `gthb api teams list-child-in-org [options]`

- What: List child teams
- Call: `GET /orgs/{org}/teams/{team_slug}/teams`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--team-slug <value>` | yes | The slug of the team name. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api teams list-child-legacy [options]`

- What: List child teams (Legacy)
- Call: `GET /teams/{team_id}/teams`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | The unique identifier of the team. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api teams list-for-authenticated-user [options]`

- What: List teams for the authenticated user
- Call: `GET /user/teams`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api teams list-members-in-org [options]`

- What: List team members
- Call: `GET /orgs/{org}/teams/{team_slug}/members`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--team-slug <value>` | yes | The slug of the team name. |
| `--role <value>` | no | Filters members returned by their role in the team. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api teams list-members-legacy [options]`

- What: List team members (Legacy)
- Call: `GET /teams/{team_id}/members`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | The unique identifier of the team. |
| `--role <value>` | no | Filters members returned by their role in the team. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api teams list-pending-invitations-in-org [options]`

- What: List pending team invitations
- Call: `GET /orgs/{org}/teams/{team_slug}/invitations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--team-slug <value>` | yes | The slug of the team name. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api teams list-pending-invitations-legacy [options]`

- What: List pending team invitations (Legacy)
- Call: `GET /teams/{team_id}/invitations`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | The unique identifier of the team. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api teams list-repos-in-org [options]`

- What: List team repositories
- Call: `GET /orgs/{org}/teams/{team_slug}/repos`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--team-slug <value>` | yes | The slug of the team name. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api teams list-repos-legacy [options]`

- What: List team repositories (Legacy)
- Call: `GET /teams/{team_id}/repos`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--team-id <value>` | yes | The unique identifier of the team. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
