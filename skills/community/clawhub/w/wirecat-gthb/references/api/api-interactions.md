<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: interactions

## `gthb api interactions get-pull-request-bypass-list-for-repo [options]`

- What: Get pull request creation cap bypass list for a repository
- Call: `GET /repos/{owner}/{repo}/interaction-limits/pulls/bypass-list`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api interactions get-pull-request-creation-cap-for-org [options]`

- What: Get pull request creation cap for an org
- Call: `GET /orgs/{org}/interaction-limits/pulls/creation-cap`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api interactions get-pull-request-creation-cap-for-repo [options]`

- What: Get pull request creation cap for a repository
- Call: `GET /repos/{owner}/{repo}/interaction-limits/pulls/creation-cap`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api interactions get-restrictions-for-authenticated-user`

- What: Get interaction restrictions for your public repositories
- Call: `GET /user/interaction-limits`, effect: read

## `gthb api interactions get-restrictions-for-org [options]`

- What: Get interaction restrictions for an organization
- Call: `GET /orgs/{org}/interaction-limits`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api interactions get-restrictions-for-repo [options]`

- What: Get interaction restrictions for a repository
- Call: `GET /repos/{owner}/{repo}/interaction-limits`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
