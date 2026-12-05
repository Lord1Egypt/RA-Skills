<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: orgs, part 3

## Contents

- `list-blocked-users`
- `list-failed-invitations`
- `list-for-authenticated-user`
- `list-for-user`
- `list-invitation-teams`
- `list-issue-fields`
- `list-issue-types`
- `list-members`
- `list-memberships-for-authenticated-user`
- `list-org-role-teams`
- `list-org-role-users`
- `list-org-roles`
- `list-outside-collaborators`
- `list-pat-grant-repositories`
- `list-pat-grant-request-repositories`

## `gthb api orgs list-blocked-users [options]`

- What: List users blocked by an organization
- Call: `GET /orgs/{org}/blocks`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-failed-invitations [options]`

- What: List failed organization invitations
- Call: `GET /orgs/{org}/failed_invitations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-for-authenticated-user [options]`

- What: List organizations for the authenticated user
- Call: `GET /user/orgs`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-for-user [options]`

- What: List organizations for a user
- Call: `GET /users/{username}/orgs`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-invitation-teams [options]`

- What: List organization invitation teams
- Call: `GET /orgs/{org}/invitations/{invitation_id}/teams`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--invitation-id <value>` | yes | The unique identifier of the invitation. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-issue-fields [options]`

- What: List issue fields for an organization
- Call: `GET /orgs/{org}/issue-fields`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api orgs list-issue-types [options]`

- What: List issue types for an organization
- Call: `GET /orgs/{org}/issue-types`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api orgs list-members [options]`

- What: List organization members
- Call: `GET /orgs/{org}/members`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--filter <value>` | no | Filter members returned in the list. \`2fa\_disabled\` means that only members without \[two-factor authentication\](https://github.com/blog/1614-two-factor-authentication) enabled will be returned. \`2fa\_insecure\` means that only members with \[insecure 2FA methods\](https://docs.github.com/organizations/keeping-your-organization-secure/managing-two-factor-authentication-for-your-organization/requiring-two-factor-authentication-in-your-organization#requiring-secure-methods-of-two-factor-authentication-in-your-organization) will be returned. These options are only available for organization owners. |
| `--role <value>` | no | Filter members returned by their role. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-memberships-for-authenticated-user [options]`

- What: List organization memberships for the authenticated user
- Call: `GET /user/memberships/orgs`, effect: read

| Flag | Required | What |
|---|---|---|
| `--state <value>` | no | Indicates the state of the memberships to return. If not specified, the API returns both active and pending memberships. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-org-role-teams [options]`

- What: List teams that are assigned to an organization role
- Call: `GET /orgs/{org}/organization-roles/{role_id}/teams`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--role-id <value>` | yes | The unique identifier of the role. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-org-role-users [options]`

- What: List users that are assigned to an organization role
- Call: `GET /orgs/{org}/organization-roles/{role_id}/users`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--role-id <value>` | yes | The unique identifier of the role. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-org-roles [options]`

- What: Get all organization roles for an organization
- Call: `GET /orgs/{org}/organization-roles`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api orgs list-outside-collaborators [options]`

- What: List outside collaborators for an organization
- Call: `GET /orgs/{org}/outside_collaborators`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--filter <value>` | no | Filter the list of outside collaborators. \`2fa\_disabled\` means that only outside collaborators without \[two-factor authentication\](https://github.com/blog/1614-two-factor-authentication) enabled will be returned. \`2fa\_insecure\` means that only outside collaborators with \[insecure 2FA methods\](https://docs.github.com/organizations/keeping-your-organization-secure/managing-two-factor-authentication-for-your-organization/requiring-two-factor-authentication-in-your-organization#requiring-secure-methods-of-two-factor-authentication-in-your-organization) will be returned. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-pat-grant-repositories [options]`

- What: List repositories a fine-grained personal access token has access to
- Call: `GET /orgs/{org}/personal-access-tokens/{pat_id}/repositories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--pat-id <value>` | yes | Unique identifier of the fine-grained personal access token. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-pat-grant-request-repositories [options]`

- What: List repositories requested to be accessed by a fine-grained personal access token
- Call: `GET /orgs/{org}/personal-access-token-requests/{pat_request_id}/repositories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--pat-request-id <value>` | yes | Unique identifier of the request for access via fine-grained personal access token. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
