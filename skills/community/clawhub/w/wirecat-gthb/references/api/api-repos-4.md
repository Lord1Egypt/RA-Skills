<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: repos, part 4

## Contents

- `get-repo-ruleset-history`
- `get-repo-ruleset-version`
- `get-repo-rulesets`
- `get-status-checks-protection`
- `get-teams-with-access-to-protected-branch`
- `get-top-paths`
- `get-top-referrers`
- `get-users-with-access-to-protected-branch`
- `get-views`
- `list-activities`
- `list-attestations`
- `list-autolinks`
- `list-branches`
- `list-branches-for-head-commit`

## `gthb api repos get-repo-ruleset-history [options]`

- What: Get repository ruleset history
- Call: `GET /repos/{owner}/{repo}/rulesets/{ruleset_id}/history`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--ruleset-id <value>` | yes | The ID of the ruleset. |

## `gthb api repos get-repo-ruleset-version [options]`

- What: Get repository ruleset version
- Call: `GET /repos/{owner}/{repo}/rulesets/{ruleset_id}/history/{version_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--ruleset-id <value>` | yes | The ID of the ruleset. |
| `--version-id <value>` | yes | The ID of the version |

## `gthb api repos get-repo-rulesets [options]`

- What: Get all repository rulesets
- Call: `GET /repos/{owner}/{repo}/rulesets`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--includes-parents <value>` | no | Include rulesets configured at higher levels that apply to this repository |
| `--targets <value>` | no | A comma-separated list of rule targets to filter by. |

## `gthb api repos get-status-checks-protection [options]`

- What: Get status checks protection
- Call: `GET /repos/{owner}/{repo}/branches/{branch}/protection/required_status_checks`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |

## `gthb api repos get-teams-with-access-to-protected-branch [options]`

- What: Get teams with access to the protected branch
- Call: `GET /repos/{owner}/{repo}/branches/{branch}/protection/restrictions/teams`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |

## `gthb api repos get-top-paths [options]`

- What: Get top referral paths
- Call: `GET /repos/{owner}/{repo}/traffic/popular/paths`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-top-referrers [options]`

- What: Get top referral sources
- Call: `GET /repos/{owner}/{repo}/traffic/popular/referrers`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-users-with-access-to-protected-branch [options]`

- What: Get users with access to the protected branch
- Call: `GET /repos/{owner}/{repo}/branches/{branch}/protection/restrictions/users`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |

## `gthb api repos get-views [options]`

- What: Get page views
- Call: `GET /repos/{owner}/{repo}/traffic/views`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per <value>` | no | The time frame to display results for. |

## `gthb api repos list-activities [options]`

- What: List repository activities
- Call: `GET /repos/{owner}/{repo}/activity`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--ref <value>` | no | The Git reference for the activities you want to list. |
| `--actor <value>` | no | The GitHub username to use to filter by the actor who performed the activity. |
| `--time-period <value>` | no | The time period to filter by. |
| `--activity-type <value>` | no | The activity type to filter by. |

## `gthb api repos list-attestations [options]`

- What: List attestations
- Call: `GET /repos/{owner}/{repo}/attestations/{subject_digest}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--subject-digest <value>` | yes | The parameter should be set to the attestation's subject's SHA256 digest, in the form \`sha256:HEX\_DIGEST\`. |
| `--predicate-type <value>` | no | Optional filter for fetching attestations with a given predicate type. |

## `gthb api repos list-autolinks [options]`

- What: Get all autolinks of a repository
- Call: `GET /repos/{owner}/{repo}/autolinks`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos list-branches [options]`

- What: List branches
- Call: `GET /repos/{owner}/{repo}/branches`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--protected <value>` | no | Setting to \`true\` returns only branches protected by branch protections or rulesets. When set to \`false\`, only unprotected branches are returned. Omitting this parameter returns all branches. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api repos list-branches-for-head-commit [options]`

- What: List branches for HEAD commit
- Call: `GET /repos/{owner}/{repo}/commits/{commit_sha}/branches-where-head`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--commit-sha <value>` | yes | The SHA of the commit. |
