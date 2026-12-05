<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: users, part 1

## Contents

- `check-blocked`
- `check-following-for-user`
- `check-person-is-followed-by-authenticated`
- `get-authenticated`
- `get-by-id`
- `get-by-username`
- `get-context-for-user`
- `get-gpg-key-for-authenticated-user`
- `get-public-ssh-key-for-authenticated-user`
- `get-ssh-signing-key-for-authenticated-user`
- `list`
- `list-attestations`
- `list-blocked-by-authenticated-user`
- `list-emails-for-authenticated-user`
- `list-followed-by-authenticated-user`
- `list-followers-for-authenticated-user`
- `list-followers-for-user`
- `list-following-for-user`
- `list-gpg-keys-for-authenticated-user`
- `list-gpg-keys-for-user`
- `list-issue-fields-for-authenticated-user`
- `list-issue-types-for-authenticated-user`
- `list-public-emails-for-authenticated-user`

## `gthb api users check-blocked [options]`

- What: Check if a user is blocked by the authenticated user
- Call: `GET /user/blocks/{username}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api users check-following-for-user [options]`

- What: Check if a user follows another user
- Call: `GET /users/{username}/following/{target_user}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--target-user <value>` | yes | target\_user |

## `gthb api users check-person-is-followed-by-authenticated [options]`

- What: Check if a person is followed by the authenticated user
- Call: `GET /user/following/{username}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api users get-authenticated`

- What: Get the authenticated user
- Call: `GET /user`, effect: read

## `gthb api users get-by-id [options]`

- What: Get a user using their ID
- Call: `GET /user/{account_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--account-id <value>` | yes | account\_id parameter |

## `gthb api users get-by-username [options]`

- What: Get a user
- Call: `GET /users/{username}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api users get-context-for-user [options]`

- What: Get contextual information for a user
- Call: `GET /users/{username}/hovercard`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--subject-type <value>` | no | Identifies which additional information you'd like to receive about the person's hovercard. Can be \`organization\`, \`repository\`, \`issue\`, \`pull\_request\`. \*\*Required\*\* when using \`subject\_id\`. |
| `--subject-id <value>` | no | Uses the ID for the \`subject\_type\` you specified. \*\*Required\*\* when using \`subject\_type\`. |

## `gthb api users get-gpg-key-for-authenticated-user [options]`

- What: Get a GPG key for the authenticated user
- Call: `GET /user/gpg_keys/{gpg_key_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--gpg-key-id <value>` | yes | The unique identifier of the GPG key. |

## `gthb api users get-public-ssh-key-for-authenticated-user [options]`

- What: Get a public SSH key for the authenticated user
- Call: `GET /user/keys/{key_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--key-id <value>` | yes | The unique identifier of the key. |

## `gthb api users get-ssh-signing-key-for-authenticated-user [options]`

- What: Get an SSH signing key for the authenticated user
- Call: `GET /user/ssh_signing_keys/{ssh_signing_key_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--ssh-signing-key-id <value>` | yes | The unique identifier of the SSH signing key. |

## `gthb api users list [options]`

- What: List users
- Call: `GET /users`, effect: read

| Flag | Required | What |
|---|---|---|
| `--since <value>` | no | A user ID. Only return users with an ID greater than this ID. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api users list-attestations [options]`

- What: List attestations
- Call: `GET /users/{username}/attestations/{subject_digest}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--subject-digest <value>` | yes | Subject Digest |
| `--predicate-type <value>` | no | Optional filter for fetching attestations with a given predicate type. |

## `gthb api users list-blocked-by-authenticated-user [options]`

- What: List users blocked by the authenticated user
- Call: `GET /user/blocks`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api users list-emails-for-authenticated-user [options]`

- What: List email addresses for the authenticated user
- Call: `GET /user/emails`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api users list-followed-by-authenticated-user [options]`

- What: List the people the authenticated user follows
- Call: `GET /user/following`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api users list-followers-for-authenticated-user [options]`

- What: List followers of the authenticated user
- Call: `GET /user/followers`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api users list-followers-for-user [options]`

- What: List followers of a user
- Call: `GET /users/{username}/followers`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api users list-following-for-user [options]`

- What: List the people a user follows
- Call: `GET /users/{username}/following`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api users list-gpg-keys-for-authenticated-user [options]`

- What: List GPG keys for the authenticated user
- Call: `GET /user/gpg_keys`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api users list-gpg-keys-for-user [options]`

- What: List GPG keys for a user
- Call: `GET /users/{username}/gpg_keys`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api users list-issue-fields-for-authenticated-user`

- What: List issue fields
- Call: `GET /user/issue-fields`, effect: read

## `gthb api users list-issue-types-for-authenticated-user`

- What: List issue types
- Call: `GET /user/issue-types`, effect: read

## `gthb api users list-public-emails-for-authenticated-user [options]`

- What: List public email addresses for the authenticated user
- Call: `GET /user/public_emails`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
