<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: repos, part 3

## Contents

- `get-latest-release`
- `get-org-rule-suite`
- `get-org-rule-suites`
- `get-org-ruleset`
- `get-org-rulesets`
- `get-pages`
- `get-pages-build`
- `get-pages-deployment`
- `get-pages-health-check`
- `get-participation-stats`
- `get-pull-request-review-protection`
- `get-punch-card-stats`
- `get-release`
- `get-release-asset`
- `get-release-by-tag`
- `get-repo-rule-suite`
- `get-repo-rule-suites`
- `get-repo-ruleset`

## `gthb api repos get-latest-release [options]`

- What: Get the latest release
- Call: `GET /repos/{owner}/{repo}/releases/latest`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-org-rule-suite [options]`

- What: Get an organization rule suite
- Call: `GET /orgs/{org}/rulesets/rule-suites/{rule_suite_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--rule-suite-id <value>` | yes | The unique identifier of the rule suite result. |
| `--include-metadata <value>` | no | When set to \`true\`, the response will include additional metadata for pull request and required status check rule evaluation. |

## `gthb api repos get-org-rule-suites [options]`

- What: List organization rule suites
- Call: `GET /orgs/{org}/rulesets/rule-suites`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--ref <value>` | no | The name of the ref. Cannot contain wildcard characters. Optionally prefix with \`refs/heads/\` to limit to branches or \`refs/tags/\` to limit to tags. Omit the prefix to search across all refs. When specified, only rule evaluations triggered for this ref will be returned. |
| `--repository-name <value>` | no | The name of the repository to filter on. |
| `--time-period <value>` | no | The time period to filter by. |
| `--actor-name <value>` | no | The handle for the GitHub user account to filter on. When specified, only rule evaluations triggered by this actor will be returned. |
| `--rule-suite-result <value>` | no | The rule suite results to filter on. When specified, only suites with this result will be returned. |
| `--evaluate-status <value>` | no | The evaluate status to filter on. When specified, only rule suites resulting from rulesets with the specified evaluate status will be returned. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api repos get-org-ruleset [options]`

- What: Get an organization repository ruleset
- Call: `GET /orgs/{org}/rulesets/{ruleset_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--ruleset-id <value>` | yes | The ID of the ruleset. |

## `gthb api repos get-org-rulesets [options]`

- What: Get all organization repository rulesets
- Call: `GET /orgs/{org}/rulesets`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--targets <value>` | no | A comma-separated list of rule targets to filter by. |

## `gthb api repos get-pages [options]`

- What: Get a GitHub Pages site
- Call: `GET /repos/{owner}/{repo}/pages`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-pages-build [options]`

- What: Get GitHub Pages build
- Call: `GET /repos/{owner}/{repo}/pages/builds/{build_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--build-id <value>` | yes | build\_id |

## `gthb api repos get-pages-deployment [options]`

- What: Get the status of a GitHub Pages deployment
- Call: `GET /repos/{owner}/{repo}/pages/deployments/{pages_deployment_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--pages-deployment-id <value>` | yes | The ID of the Pages deployment. You can also give the commit SHA of the deployment. |

## `gthb api repos get-pages-health-check [options]`

- What: Get a DNS health check for GitHub Pages
- Call: `GET /repos/{owner}/{repo}/pages/health`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-participation-stats [options]`

- What: Get the weekly commit count
- Call: `GET /repos/{owner}/{repo}/stats/participation`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-pull-request-review-protection [options]`

- What: Get pull request review protection
- Call: `GET /repos/{owner}/{repo}/branches/{branch}/protection/required_pull_request_reviews`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |

## `gthb api repos get-punch-card-stats [options]`

- What: Get the hourly commit count for each day
- Call: `GET /repos/{owner}/{repo}/stats/punch_card`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-release [options]`

- What: Get a release
- Call: `GET /repos/{owner}/{repo}/releases/{release_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--release-id <value>` | yes | The unique identifier of the release. |

## `gthb api repos get-release-asset [options]`

- What: Get a release asset
- Call: `GET /repos/{owner}/{repo}/releases/assets/{asset_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--asset-id <value>` | yes | The unique identifier of the asset. |

## `gthb api repos get-release-by-tag [options]`

- What: Get a release by tag name
- Call: `GET /repos/{owner}/{repo}/releases/tags/{tag}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--tag <value>` | yes | tag parameter |

## `gthb api repos get-repo-rule-suite [options]`

- What: Get a repository rule suite
- Call: `GET /repos/{owner}/{repo}/rulesets/rule-suites/{rule_suite_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--rule-suite-id <value>` | yes | The unique identifier of the rule suite result. |
| `--include-metadata <value>` | no | When set to \`true\`, the response will include additional metadata for pull request and required status check rule evaluation. |

## `gthb api repos get-repo-rule-suites [options]`

- What: List repository rule suites
- Call: `GET /repos/{owner}/{repo}/rulesets/rule-suites`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--ref <value>` | no | The name of the ref. Cannot contain wildcard characters. Optionally prefix with \`refs/heads/\` to limit to branches or \`refs/tags/\` to limit to tags. Omit the prefix to search across all refs. When specified, only rule evaluations triggered for this ref will be returned. |
| `--time-period <value>` | no | The time period to filter by. |
| `--actor-name <value>` | no | The handle for the GitHub user account to filter on. When specified, only rule evaluations triggered by this actor will be returned. |
| `--rule-suite-result <value>` | no | The rule suite results to filter on. When specified, only suites with this result will be returned. |
| `--evaluate-status <value>` | no | The evaluate status to filter on. When specified, only rule suites resulting from rulesets with the specified evaluate status will be returned. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api repos get-repo-ruleset [options]`

- What: Get a repository ruleset
- Call: `GET /repos/{owner}/{repo}/rulesets/{ruleset_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--ruleset-id <value>` | yes | The ID of the ruleset. |
| `--includes-parents <value>` | no | Include rulesets configured at higher levels that apply to this repository |
