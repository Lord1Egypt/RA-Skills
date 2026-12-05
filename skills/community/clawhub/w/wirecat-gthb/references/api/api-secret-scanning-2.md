<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: secret-scanning, part 2

## `gthb api secret-scanning list-org-custom-patterns [options]`

- What: List organization custom patterns
- Call: `GET /orgs/{org}/secret-scanning/custom-patterns`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--state <value>` | no | Filter custom patterns by state. When absent, returns patterns in all states. |
| `--push-protection <value>` | no | Filter custom patterns by whether push protection is enabled. When absent, returns patterns regardless of push protection status. |
| `--sort <value>` | no | The property to sort the results by. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api secret-scanning list-org-pattern-configs [options]`

- What: List organization pattern configurations
- Call: `GET /orgs/{org}/secret-scanning/pattern-configurations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api secret-scanning list-repo-custom-patterns [options]`

- What: List repository custom patterns
- Call: `GET /repos/{owner}/{repo}/secret-scanning/custom-patterns`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--state <value>` | no | Filter custom patterns by state. When absent, returns patterns in all states. |
| `--push-protection <value>` | no | Filter custom patterns by whether push protection is enabled. When absent, returns patterns regardless of push protection status. |
| `--sort <value>` | no | The property to sort the results by. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
