<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: actions, part 6

## `gthb api actions list-workflow-run-artifacts [options]`

- What: List workflow run artifacts
- Call: `GET /repos/{owner}/{repo}/actions/runs/{run_id}/artifacts`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `artifacts`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--run-id <value>` | yes | The unique identifier of the workflow run. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--name <value>` | no | The name field of an artifact. When specified, only artifacts with this name will be returned. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions list-workflow-runs [options]`

- What: List workflow runs for a workflow
- Call: `GET /repos/{owner}/{repo}/actions/workflows/{workflow_id}/runs`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `workflow_runs`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--workflow-id <value>` | yes | The ID of the workflow. You can also pass the workflow file name as a string. |
| `--actor <value>` | no | Returns someone's workflow runs. Use the login for the user who created the \`push\` associated with the check suite or workflow run. |
| `--branch <value>` | no | Returns workflow runs associated with a branch. Use the name of the branch of the \`push\`. |
| `--event <value>` | no | Returns workflow run triggered by the event you specify. For example, \`push\`, \`pull\_request\` or \`issue\`. For more information, see "\[Events that trigger workflows\](https://docs.github.com/actions/automating-your-workflow-with-github-actions/events-that-trigger-workflows)." |
| `--status <value>` | no | Returns workflow runs with the check run \`status\` or \`conclusion\` that you specify. For example, a conclusion can be \`success\` or a status can be \`in\_progress\`. Only GitHub Actions can set a status of \`waiting\`, \`pending\`, or \`requested\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--created <value>` | no | Returns workflow runs created within the given date-time range. For more information on the syntax, see "\[Understanding the search syntax\](https://docs.github.com/search-github/getting-started-with-searching-on-github/understanding-the-search-syntax#query-for-dates)." |
| `--exclude-pull-requests <value>` | no | If \`true\` pull requests are omitted from the response (empty array). |
| `--check-suite-id <value>` | no | Returns workflow runs with the \`check\_suite\_id\` that you specify. |
| `--head-sha <value>` | no | Only returns workflow runs that are associated with the specified \`head\_sha\`. |
| `--all` | no | read every page, as the API pages it |

## `gthb api actions list-workflow-runs-for-repo [options]`

- What: List workflow runs for a repository
- Call: `GET /repos/{owner}/{repo}/actions/runs`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `workflow_runs`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--actor <value>` | no | Returns someone's workflow runs. Use the login for the user who created the \`push\` associated with the check suite or workflow run. |
| `--branch <value>` | no | Returns workflow runs associated with a branch. Use the name of the branch of the \`push\`. |
| `--event <value>` | no | Returns workflow run triggered by the event you specify. For example, \`push\`, \`pull\_request\` or \`issue\`. For more information, see "\[Events that trigger workflows\](https://docs.github.com/actions/automating-your-workflow-with-github-actions/events-that-trigger-workflows)." |
| `--status <value>` | no | Returns workflow runs with the check run \`status\` or \`conclusion\` that you specify. For example, a conclusion can be \`success\` or a status can be \`in\_progress\`. Only GitHub Actions can set a status of \`waiting\`, \`pending\`, or \`requested\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--created <value>` | no | Returns workflow runs created within the given date-time range. For more information on the syntax, see "\[Understanding the search syntax\](https://docs.github.com/search-github/getting-started-with-searching-on-github/understanding-the-search-syntax#query-for-dates)." |
| `--exclude-pull-requests <value>` | no | If \`true\` pull requests are omitted from the response (empty array). |
| `--check-suite-id <value>` | no | Returns workflow runs with the \`check\_suite\_id\` that you specify. |
| `--head-sha <value>` | no | Only returns workflow runs that are associated with the specified \`head\_sha\`. |
| `--all` | no | read every page, as the API pages it |
