<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: activity, part 2

## Contents

- `list-repo-events`
- `list-repo-notifications-for-authenticated-user`
- `list-repos-starred-by-authenticated-user`
- `list-repos-starred-by-user`
- `list-repos-watched-by-user`
- `list-stargazers-for-repo`
- `list-watched-repos-for-authenticated-user`
- `list-watchers-for-repo`

## `gthb api activity list-repo-events [options]`

- What: List repository events
- Call: `GET /repos/{owner}/{repo}/events`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-repo-notifications-for-authenticated-user [options]`

- What: List repository notifications for the authenticated user
- Call: `GET /repos/{owner}/{repo}/notifications`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--all <value>` | no | If \`true\`, show notifications marked as read. |
| `--is-done <value>` | no | Whether to return only done notifications (\`true\`) or exclude them (\`false\`). When omitted, notifications are not filtered by done status. Use \`all=true&amp;is\_done=true\` for done notifications or \`all=true&amp;is\_done=false\` for both read and unread inbox notifications. If \`all\` is omitted or \`false\`, \`is\_done=true\` returns no notifications. |
| `--participating <value>` | no | If \`true\`, only shows notifications in which the user is directly participating or mentioned. |
| `--since <value>` | no | Only show results that were last updated after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--before <value>` | no | Only show notifications updated before the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-repos-starred-by-authenticated-user [options]`

- What: List repositories starred by the authenticated user
- Call: `GET /user/starred`, effect: read

| Flag | Required | What |
|---|---|---|
| `--sort <value>` | no | The property to sort the results by. \`created\` means when the repository was starred. \`updated\` means when the repository was last pushed to. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-repos-starred-by-user [options]`

- What: List repositories starred by a user
- Call: `GET /users/{username}/starred`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--sort <value>` | no | The property to sort the results by. \`created\` means when the repository was starred. \`updated\` means when the repository was last pushed to. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-repos-watched-by-user [options]`

- What: List repositories watched by a user
- Call: `GET /users/{username}/subscriptions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-stargazers-for-repo [options]`

- What: List stargazers
- Call: `GET /repos/{owner}/{repo}/stargazers`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-watched-repos-for-authenticated-user [options]`

- What: List repositories watched by the authenticated user
- Call: `GET /user/subscriptions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-watchers-for-repo [options]`

- What: List watchers
- Call: `GET /repos/{owner}/{repo}/subscribers`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
