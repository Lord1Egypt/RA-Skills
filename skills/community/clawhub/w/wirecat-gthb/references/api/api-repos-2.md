<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: repos, part 2

## Contents

- `get-branch-rules`
- `get-clones`
- `get-code-frequency-stats`
- `get-collaborator-permission-level`
- `get-combined-status-for-ref`
- `get-commit`
- `get-commit-activity-stats`
- `get-commit-comment`
- `get-commit-signature-protection`
- `get-community-profile-metrics`
- `get-contributors-stats`
- `get-custom-deployment-protection-rule`
- `get-deploy-key`
- `get-deployment`
- `get-deployment-branch-policy`
- `get-deployment-status`
- `get-environment`
- `get-hash-algorithm`
- `get-latest-pages-build`

## `gthb api repos get-branch-rules [options]`

- What: Get rules for a branch
- Call: `GET /repos/{owner}/{repo}/rules/branches/{branch}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api repos get-clones [options]`

- What: Get repository clones
- Call: `GET /repos/{owner}/{repo}/traffic/clones`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--per <value>` | no | The time frame to display results for. |

## `gthb api repos get-code-frequency-stats [options]`

- What: Get the weekly commit activity
- Call: `GET /repos/{owner}/{repo}/stats/code_frequency`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-collaborator-permission-level [options]`

- What: Get repository permissions for a user
- Call: `GET /repos/{owner}/{repo}/collaborators/{username}/permission`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api repos get-combined-status-for-ref [options]`

- What: Get the combined status for a specific reference
- Call: `GET /repos/{owner}/{repo}/commits/{ref}/status`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--ref <value>` | yes | The commit reference. Can be a commit SHA, branch name (\`heads/BRANCH\_NAME\`), or tag name (\`tags/TAG\_NAME\`). For more information, see "\[Git References\](https://git-scm.com/book/en/v2/Git-Internals-Git-References)" in the Git documentation. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api repos get-commit [options]`

- What: Get a commit
- Call: `GET /repos/{owner}/{repo}/commits/{ref}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--ref <value>` | yes | The commit reference. Can be a commit SHA, branch name (\`heads/BRANCH\_NAME\`), or tag name (\`tags/TAG\_NAME\`). For more information, see "\[Git References\](https://git-scm.com/book/en/v2/Git-Internals-Git-References)" in the Git documentation. |

## `gthb api repos get-commit-activity-stats [options]`

- What: Get the last year of commit activity
- Call: `GET /repos/{owner}/{repo}/stats/commit_activity`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-commit-comment [options]`

- What: Get a commit comment
- Call: `GET /repos/{owner}/{repo}/comments/{comment_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--comment-id <value>` | yes | The unique identifier of the comment. |

## `gthb api repos get-commit-signature-protection [options]`

- What: Get commit signature protection
- Call: `GET /repos/{owner}/{repo}/branches/{branch}/protection/required_signatures`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--branch <value>` | yes | The name of the branch. Cannot contain wildcard characters. To use wildcard characters in branch names, use \[the GraphQL API\](https://docs.github.com/graphql). |

## `gthb api repos get-community-profile-metrics [options]`

- What: Get community profile metrics
- Call: `GET /repos/{owner}/{repo}/community/profile`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-contributors-stats [options]`

- What: Get all contributor commit activity
- Call: `GET /repos/{owner}/{repo}/stats/contributors`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-custom-deployment-protection-rule [options]`

- What: Get a custom deployment protection rule
- Call: `GET /repos/{owner}/{repo}/environments/{environment_name}/deployment_protection_rules/{protection_rule_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--environment-name <value>` | yes | The name of the environment. The name must be URL encoded. For example, any slashes in the name must be replaced with \`%2F\`. |
| `--protection-rule-id <value>` | yes | The unique identifier of the protection rule. |

## `gthb api repos get-deploy-key [options]`

- What: Get a deploy key
- Call: `GET /repos/{owner}/{repo}/keys/{key_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--key-id <value>` | yes | The unique identifier of the key. |

## `gthb api repos get-deployment [options]`

- What: Get a deployment
- Call: `GET /repos/{owner}/{repo}/deployments/{deployment_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--deployment-id <value>` | yes | deployment\_id parameter |

## `gthb api repos get-deployment-branch-policy [options]`

- What: Get a deployment branch policy
- Call: `GET /repos/{owner}/{repo}/environments/{environment_name}/deployment-branch-policies/{branch_policy_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--environment-name <value>` | yes | The name of the environment. The name must be URL encoded. For example, any slashes in the name must be replaced with \`%2F\`. |
| `--branch-policy-id <value>` | yes | The unique identifier of the branch policy. |

## `gthb api repos get-deployment-status [options]`

- What: Get a deployment status
- Call: `GET /repos/{owner}/{repo}/deployments/{deployment_id}/statuses/{status_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--deployment-id <value>` | yes | deployment\_id parameter |
| `--status-id <value>` | yes | status\_id |

## `gthb api repos get-environment [options]`

- What: Get an environment
- Call: `GET /repos/{owner}/{repo}/environments/{environment_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--environment-name <value>` | yes | The name of the environment. The name must be URL encoded. For example, any slashes in the name must be replaced with \`%2F\`. |

## `gthb api repos get-hash-algorithm [options]`

- What: Get the hash algorithm for a repository
- Call: `GET /repos/{owner}/{repo}/hash-algorithm`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api repos get-latest-pages-build [options]`

- What: Get latest Pages build
- Call: `GET /repos/{owner}/{repo}/pages/builds/latest`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
