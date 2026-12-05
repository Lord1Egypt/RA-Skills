<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: repos, part 1

## Contents

- `check-automated-security-fixes`
- `check-collaborator`
- `check-immutable-releases`
- `check-private-vulnerability-reporting`
- `check-vulnerability-alerts`
- `compare-commits`
- `custom-properties-for-repos-get-repository-values`
- `get`
- `get-access-restrictions`
- `get-admin-branch-protection`
- `get-all-deployment-protection-rules`
- `get-all-environments`
- `get-all-status-check-contexts`
- `get-all-topics`
- `get-apps-with-access-to-protected-branch`
- `get-autolink`
- `get-branch`
- `get-branch-protection`

## `gthb api repos check-automated-security-fixes [options]`

- What: Check if Dependabot security updates are enabled for a repository
- Call: `GET /repos/{owner}/{repo}/automated-security-fixes`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos check-collaborator [options]`

- What: Check if a user is a repository collaborator
- Call: `GET /repos/{owner}/{repo}/collaborators/{username}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api repos check-immutable-releases [options]`

- What: Check if immutable releases are enabled for a repository
- Call: `GET /repos/{owner}/{repo}/immutable-releases`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos check-private-vulnerability-reporting [options]`

- What: Check if private vulnerability reporting is enabled for a repository
- Call: `GET /repos/{owner}/{repo}/private-vulnerability-reporting`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos check-vulnerability-alerts [options]`

- What: Check if vulnerability alerts are enabled for a repository
- Call: `GET /repos/{owner}/{repo}/vulnerability-alerts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos compare-commits [options]`

- What: Compare two commits
- Call: `GET /repos/{owner}/{repo}/compare/{basehead}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--basehead <value>` | yes | The base branch and head branch to compare. This parameter expects the format \`BASE...HEAD\`. Both must be branch names in \`repo\`. To compare with a branch that exists in a different repository in the same network as \`repo\`, the \`basehead\` parameter expects the format \`USERNAME:BASE...USERNAME:HEAD\`. |

## `gthb api repos custom-properties-for-repos-get-repository-values [options]`

- What: Get all custom property values for a repository
- Call: `GET /repos/{owner}/{repo}/properties/values`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get [options]`

- What: Get a repository
- Call: `GET /repos/{owner}/{repo}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-access-restrictions [options]`

- What: Get access restrictions
- Call: `GET /repos/{owner}/{repo}/branches/{branch}/protection/restrictions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |

## `gthb api repos get-admin-branch-protection [options]`

- What: Get admin branch protection
- Call: `GET /repos/{owner}/{repo}/branches/{branch}/protection/enforce_admins`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |

## `gthb api repos get-all-deployment-protection-rules [options]`

- What: Get all deployment protection rules for an environment
- Call: `GET /repos/{owner}/{repo}/environments/{environment_name}/deployment_protection_rules`, effect: read

| Flag | Required | What |
|---|---|---|
| `--environment-name <value>` | yes | The name of the environment. The name must be URL encoded. For example, any slashes in the name must be replaced with \`%2F\`. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |

## `gthb api repos get-all-environments [options]`

- What: List environments
- Call: `GET /repos/{owner}/{repo}/environments`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `environments`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api repos get-all-status-check-contexts [options]`

- What: Get all status check contexts
- Call: `GET /repos/{owner}/{repo}/branches/{branch}/protection/required_status_checks/contexts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |

## `gthb api repos get-all-topics [options]`

- What: Get all repository topics
- Call: `GET /repos/{owner}/{repo}/topics`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `names`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api repos get-apps-with-access-to-protected-branch [options]`

- What: Get apps with access to the protected branch
- Call: `GET /repos/{owner}/{repo}/branches/{branch}/protection/restrictions/apps`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |

## `gthb api repos get-autolink [options]`

- What: Get an autolink reference of a repository
- Call: `GET /repos/{owner}/{repo}/autolinks/{autolink_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--autolink-id <value>` | yes | The unique identifier of the autolink. |

## `gthb api repos get-branch [options]`

- What: Get a branch
- Call: `GET /repos/{owner}/{repo}/branches/{branch}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |

## `gthb api repos get-branch-protection [options]`

- What: Get branch protection
- Call: `GET /repos/{owner}/{repo}/branches/{branch}/protection`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |
