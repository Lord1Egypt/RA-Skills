<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: activity, part 1

## Contents

- `check-repo-is-starred-by-authenticated-user`
- `get-feeds`
- `get-repo-subscription`
- `get-stargazer-count-for-repo`
- `get-stargazer-history-for-repo`
- `get-thread`
- `get-thread-subscription-for-authenticated-user`
- `list-events-for-authenticated-user`
- `list-notifications-for-authenticated-user`
- `list-org-events-for-authenticated-user`
- `list-public-events`
- `list-public-events-for-repo-network`
- `list-public-events-for-user`
- `list-public-org-events`
- `list-received-events-for-user`
- `list-received-public-events-for-user`

## `gthb api activity check-repo-is-starred-by-authenticated-user [options]`

- What: Check if a repository is starred by the authenticated user
- Call: `GET /user/starred/{owner}/{repo}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api activity get-feeds`

- What: Get feeds
- Call: `GET /feeds`, effect: read

## `gthb api activity get-repo-subscription [options]`

- What: Get a repository subscription
- Call: `GET /repos/{owner}/{repo}/subscription`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api activity get-stargazer-count-for-repo [options]`

- What: Get stargazer count
- Call: `GET /repos/{owner}/{repo}/stargazers/count`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api activity get-stargazer-history-for-repo [options]`

- What: Get repository star history
- Call: `GET /repos/{owner}/{repo}/stargazers/history`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 30). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity get-thread [options]`

- What: Get a thread
- Call: `GET /notifications/threads/{thread_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--thread-id <value>` | yes | The unique identifier of the notification thread. This corresponds to the value returned in the \`id\` field when you retrieve notifications (for example with the \[\`GET /notifications\` operation\](https://docs.github.com/rest/activity/notifications#list-notifications-for-the-authenticated-user)). |

## `gthb api activity get-thread-subscription-for-authenticated-user [options]`

- What: Get a thread subscription for the authenticated user
- Call: `GET /notifications/threads/{thread_id}/subscription`, effect: read

| Flag | Required | What |
|---|---|---|
| `--thread-id <value>` | yes | The unique identifier of the notification thread. This corresponds to the value returned in the \`id\` field when you retrieve notifications (for example with the \[\`GET /notifications\` operation\](https://docs.github.com/rest/activity/notifications#list-notifications-for-the-authenticated-user)). |

## `gthb api activity list-events-for-authenticated-user [options]`

- What: List events for the authenticated user
- Call: `GET /users/{username}/events`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-notifications-for-authenticated-user [options]`

- What: List notifications for the authenticated user
- Call: `GET /notifications`, effect: read

| Flag | Required | What |
|---|---|---|
| `--all <value>` | no | If \`true\`, show notifications marked as read. |
| `--is-done <value>` | no | Whether to return only done notifications (\`true\`) or exclude them (\`false\`). When omitted, notifications are not filtered by done status. Use \`all=true&amp;is\_done=true\` for done notifications or \`all=true&amp;is\_done=false\` for both read and unread inbox notifications. If \`all\` is omitted or \`false\`, \`is\_done=true\` returns no notifications. |
| `--participating <value>` | no | If \`true\`, only shows notifications in which the user is directly participating or mentioned. |
| `--since <value>` | no | Only show results that were last updated after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--before <value>` | no | Only show notifications updated before the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 50). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-org-events-for-authenticated-user [options]`

- What: List organization events for the authenticated user
- Call: `GET /users/{username}/events/orgs/{org}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-public-events [options]`

- What: List public events
- Call: `GET /events`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-public-events-for-repo-network [options]`

- What: List public events for a network of repositories
- Call: `GET /networks/{owner}/{repo}/events`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-public-events-for-user [options]`

- What: List public events for a user
- Call: `GET /users/{username}/events/public`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-public-org-events [options]`

- What: List public organization events
- Call: `GET /orgs/{org}/events`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-received-events-for-user [options]`

- What: List events received by the authenticated user
- Call: `GET /users/{username}/received_events`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api activity list-received-public-events-for-user [options]`

- What: List public events received by a user
- Call: `GET /users/{username}/received_events/public`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
