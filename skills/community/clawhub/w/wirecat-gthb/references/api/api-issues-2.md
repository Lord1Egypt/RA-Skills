<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: issues, part 2

## Contents

- `list-events`
- `list-events-for-repo`
- `list-events-for-timeline`
- `list-for-authenticated-user`
- `list-for-org`
- `list-for-repo`
- `list-issue-artifacts`
- `list-issue-field-values-for-issue`
- `list-labels-for-milestone`

## `gthb api issues list-events [options]`

- What: List issue events
- Call: `GET /repos/{owner}/{repo}/issues/{issue_number}/events`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--issue-number <value>` | yes | The number that identifies the issue. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api issues list-events-for-repo [options]`

- What: List issue events for a repository
- Call: `GET /repos/{owner}/{repo}/issues/events`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api issues list-events-for-timeline [options]`

- What: List timeline events for an issue
- Call: `GET /repos/{owner}/{repo}/issues/{issue_number}/timeline`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--issue-number <value>` | yes | The number that identifies the issue. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--exclude <value>` | no | A comma-separated list of timeline event names to exclude from the response. |

## `gthb api issues list-for-authenticated-user [options]`

- What: List user account issues assigned to the authenticated user
- Call: `GET /user/issues`, effect: read

| Flag | Required | What |
|---|---|---|
| `--filter <value>` | no | Indicates which sorts of issues to return. \`assigned\` means issues assigned to you. \`created\` means issues created by you. \`mentioned\` means issues mentioning you. \`subscribed\` means issues you're subscribed to updates for. \`all\` or \`repos\` means all issues you can see, regardless of participation or creation. |
| `--state <value>` | no | Indicates the state of the issues to return. |
| `--labels <value>` | no | A list of comma separated label names. Example: \`bug,ui,@high\` |
| `--sort <value>` | no | What to sort results by. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--since <value>` | no | Only show results that were last updated after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api issues list-for-org [options]`

- What: List organization issues assigned to the authenticated user
- Call: `GET /orgs/{org}/issues`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--filter <value>` | no | Indicates which sorts of issues to return. \`assigned\` means issues assigned to you. \`created\` means issues created by you. \`mentioned\` means issues mentioning you. \`subscribed\` means issues you're subscribed to updates for. \`all\` or \`repos\` means all issues you can see, regardless of participation or creation. |
| `--state <value>` | no | Indicates the state of the issues to return. |
| `--labels <value>` | no | A list of comma separated label names. Example: \`bug,ui,@high\` |
| `--type <value>` | no | Can be the name of an issue type. |
| `--sort <value>` | no | What to sort results by. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--since <value>` | no | Only show results that were last updated after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api issues list-for-repo [options]`

- What: List repository issues
- Call: `GET /repos/{owner}/{repo}/issues`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--milestone <value>` | no | If an \`integer\` is passed, it should refer to a milestone by its \`number\` field. If the string \`\*\` is passed, issues with any milestone are accepted. If the string \`none\` is passed, issues without milestones are returned. |
| `--state <value>` | no | Indicates the state of the issues to return. |
| `--assignee <value>` | no | Can be the name of a user. Pass in \`none\` for issues with no assigned user, and \`\*\` for issues assigned to any user. |
| `--type <value>` | no | Can be the name of an issue type. If the string \`\*\` is passed, issues with any type are accepted. If the string \`none\` is passed, issues without type are returned. |
| `--creator <value>` | no | The user that created the issue. |
| `--mentioned <value>` | no | A user that's mentioned in the issue. |
| `--issue-field-values <value>` | no | A comma-separated list of issue field filters in \`field\_slug:value\` format. |
| `--labels <value>` | no | A list of comma separated label names. Example: \`bug,ui,@high\` |
| `--sort <value>` | no | What to sort results by. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--since <value>` | no | Only show results that were last updated after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api issues list-issue-artifacts [options]`

- What: List issue artifacts
- Call: `GET /repos/{owner}/{repo}/issues/{issue_number}/artifacts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--issue-number <value>` | yes | The number that identifies the issue. |
| `--type <value>` | no | The artifact type to return. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api issues list-issue-field-values-for-issue [options]`

- What: List issue field values for an issue
- Call: `GET /repos/{owner}/{repo}/issues/{issue_number}/issue-field-values`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--issue-number <value>` | yes | The number that identifies the issue. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api issues list-labels-for-milestone [options]`

- What: List labels for issues in a milestone
- Call: `GET /repos/{owner}/{repo}/milestones/{milestone_number}/labels`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--milestone-number <value>` | yes | The number that identifies the milestone. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
