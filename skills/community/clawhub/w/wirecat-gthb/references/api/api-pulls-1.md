<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: pulls, part 1

## Contents

- `check-if-merged`
- `get`
- `get-merge-async-result`
- `get-review`
- `get-review-comment`
- `list`
- `list-comments-for-review`
- `list-commits`
- `list-files`
- `list-requested-reviewers`
- `list-review-comments`
- `list-review-comments-for-repo`
- `list-reviews`
- `pull-request-stacks-get`

## `gthb api pulls check-if-merged [options]`

- What: Check if a pull request has been merged
- Call: `GET /repos/{owner}/{repo}/pulls/{pull_number}/merge`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pull-number <value>` | yes | The number that identifies the pull request. |

## `gthb api pulls get [options]`

- What: Get a pull request
- Call: `GET /repos/{owner}/{repo}/pulls/{pull_number}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pull-number <value>` | yes | The number that identifies the pull request. |

## `gthb api pulls get-merge-async-result [options]`

- What: Get the result of an asynchronous merge
- Call: `GET /repos/{owner}/{repo}/pulls/{pull_number}/merge-async/{uuid}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pull-number <value>` | yes | The number that identifies the pull request. |
| `--uuid <value>` | yes | The UUID of the asynchronous merge request, as returned when the merge was requested. |

## `gthb api pulls get-review [options]`

- What: Get a review for a pull request
- Call: `GET /repos/{owner}/{repo}/pulls/{pull_number}/reviews/{review_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pull-number <value>` | yes | The number that identifies the pull request. |
| `--review-id <value>` | yes | The unique identifier of the review. |

## `gthb api pulls get-review-comment [options]`

- What: Get a review comment for a pull request
- Call: `GET /repos/{owner}/{repo}/pulls/comments/{comment_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--comment-id <value>` | yes | The unique identifier of the comment. |

## `gthb api pulls list [options]`

- What: List pull requests
- Call: `GET /repos/{owner}/{repo}/pulls`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--state <value>` | no | Either \`open\`, \`closed\`, or \`all\` to filter by state. |
| `--head <value>` | no | Filter pulls by head user or head organization and branch name in the format of \`user:ref-name\` or \`organization:ref-name\`. For example: \`github:new-script-format\` or \`octocat:test-branch\`. |
| `--base <value>` | no | Filter pulls by base branch name. Example: \`gh-pages\`. |
| `--sort <value>` | no | What to sort results by. \`popularity\` will sort by the number of comments. \`long-running\` will sort by date created and will limit the results to pull requests that have been open for more than a month and have had activity within the past month. |
| `--direction <value>` | no | The direction of the sort. Default: \`desc\` when sort is \`created\` or sort is not specified, otherwise \`asc\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api pulls list-comments-for-review [options]`

- What: List comments for a pull request review
- Call: `GET /repos/{owner}/{repo}/pulls/{pull_number}/reviews/{review_id}/comments`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pull-number <value>` | yes | The number that identifies the pull request. |
| `--review-id <value>` | yes | The unique identifier of the review. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api pulls list-commits [options]`

- What: List commits on a pull request
- Call: `GET /repos/{owner}/{repo}/pulls/{pull_number}/commits`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pull-number <value>` | yes | The number that identifies the pull request. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api pulls list-files [options]`

- What: List pull requests files
- Call: `GET /repos/{owner}/{repo}/pulls/{pull_number}/files`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pull-number <value>` | yes | The number that identifies the pull request. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api pulls list-requested-reviewers [options]`

- What: Get all requested reviewers for a pull request
- Call: `GET /repos/{owner}/{repo}/pulls/{pull_number}/requested_reviewers`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pull-number <value>` | yes | The number that identifies the pull request. |

## `gthb api pulls list-review-comments [options]`

- What: List review comments on a pull request
- Call: `GET /repos/{owner}/{repo}/pulls/{pull_number}/comments`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pull-number <value>` | yes | The number that identifies the pull request. |
| `--sort <value>` | no | The property to sort the results by. |
| `--direction <value>` | no | The direction to sort results. Ignored without \`sort\` parameter. |
| `--since <value>` | no | Only show results that were last updated after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api pulls list-review-comments-for-repo [options]`

- What: List review comments in a repository
- Call: `GET /repos/{owner}/{repo}/pulls/comments`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--sort <value>` | no | sort |
| `--direction <value>` | no | The direction to sort results. Ignored without \`sort\` parameter. |
| `--since <value>` | no | Only show results that were last updated after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api pulls list-reviews [options]`

- What: List reviews for a pull request
- Call: `GET /repos/{owner}/{repo}/pulls/{pull_number}/reviews`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pull-number <value>` | yes | The number that identifies the pull request. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api pulls pull-request-stacks-get [options]`

- What: Get a pull request stack
- Call: `GET /repos/{owner}/{repo}/stacks/{stack_number}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--stack-number <value>` | yes | The number that identifies the pull request stack. |
