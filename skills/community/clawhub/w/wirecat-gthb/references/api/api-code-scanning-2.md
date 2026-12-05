<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: code-scanning, part 2

## `gthb api code-scanning list-alerts-for-repo [options]`

- What: List code scanning alerts for a repository
- Call: `GET /repos/{owner}/{repo}/code-scanning/alerts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--tool-name <value>` | no | The name of a code scanning tool. Only results by this tool will be listed. You can specify the tool by using either \`tool\_name\` or \`tool\_guid\`, but not both. |
| `--tool-guid <value>` | no | The GUID of a code scanning tool. Only results by this tool will be listed. Note that some code scanning tools may not include a GUID in their analysis data. You can specify the tool by using either \`tool\_guid\` or \`tool\_name\`, but not both. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--ref <value>` | no | The Git reference for the results you want to list. The \`ref\` for a branch can be formatted either as \`refs/heads/&lt;branch name&gt;\` or simply \`&lt;branch name&gt;\`. To reference a pull request use \`refs/pull/&lt;number&gt;/merge\`. |
| `--pr <value>` | no | The number of the pull request for the results you want to list. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--sort <value>` | no | The property by which to sort the results. |
| `--state <value>` | no | If specified, only code scanning alerts with this state will be returned. |
| `--severity <value>` | no | If specified, only code scanning alerts with this severity will be returned. |
| `--assignees <value>` | no | Filter alerts by assignees. Provide a comma-separated list of user handles (e.g., \`octocat\` or \`octocat,hubot\`). |

## `gthb api code-scanning list-codeql-databases [options]`

- What: List CodeQL databases for a repository
- Call: `GET /repos/{owner}/{repo}/code-scanning/codeql/databases`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api code-scanning list-recent-analyses [options]`

- What: List code scanning analyses for a repository
- Call: `GET /repos/{owner}/{repo}/code-scanning/analyses`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--tool-name <value>` | no | The name of a code scanning tool. Only results by this tool will be listed. You can specify the tool by using either \`tool\_name\` or \`tool\_guid\`, but not both. |
| `--tool-guid <value>` | no | The GUID of a code scanning tool. Only results by this tool will be listed. Note that some code scanning tools may not include a GUID in their analysis data. You can specify the tool by using either \`tool\_guid\` or \`tool\_name\`, but not both. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--pr <value>` | no | The number of the pull request for the results you want to list. |
| `--ref <value>` | no | The Git reference for the analyses you want to list. The \`ref\` for a branch can be formatted either as \`refs/heads/&lt;branch name&gt;\` or simply \`&lt;branch name&gt;\`. To reference a pull request use \`refs/pull/&lt;number&gt;/merge\`. |
| `--sarif-id <value>` | no | Filter analyses belonging to the same SARIF upload. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--sort <value>` | no | The property by which to sort the results. |
