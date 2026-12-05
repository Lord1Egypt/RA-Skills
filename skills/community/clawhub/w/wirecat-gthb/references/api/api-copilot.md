<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: copilot

## Contents

- `content-exclusion-for-organization`
- `enterprise-one-day-usage-metrics`
- `enterprise-repos-one-day-report`
- `enterprise-usage-metrics`
- `enterprise-user-teams-one-day-report`
- `get-copilot-cloud-agent-configuration`
- `get-copilot-coding-agent-permissions-organization`
- `get-copilot-organization-details`
- `get-copilot-seat-details-for-user`
- `get-copilot-team-customizations`
- `get-enterprise-code-review-policy`
- `get-organization-code-review-policy`
- `get-organization-code-review-runner`
- `get-organization-code-review-settings`
- `get-repository-code-review-settings`
- `list-copilot-coding-agent-selected-repositories-for-organization`
- `list-copilot-seats`
- `organization-one-day-usage-metrics`
- `organization-repos-one-day-report`
- `organization-usage-metrics`
- `organization-user-teams-one-day-report`
- `organization-users-one-day-usage-metrics`
- `organization-users-usage-metrics`
- `users-one-day-usage-metrics`
- `users-usage-metrics`

## `gthb api copilot content-exclusion-for-organization [options]`

- What: Get Copilot content exclusion rules for an organization
- Call: `GET /orgs/{org}/copilot/content_exclusion`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api copilot enterprise-one-day-usage-metrics [options]`

- What: Get Copilot enterprise usage metrics for a specific day
- Call: `GET /enterprises/{enterprise}/copilot/metrics/reports/enterprise-1-day`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |
| `--day <value>` | yes | The day to request data for, in \`YYYY-MM-DD\` format. |

## `gthb api copilot enterprise-repos-one-day-report [options]`

- What: Get Copilot enterprise repository report for a specific day
- Call: `GET /enterprises/{enterprise}/copilot/metrics/reports/repos-1-day`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |
| `--day <value>` | yes | The day to request data for, in \`YYYY-MM-DD\` format. |

## `gthb api copilot enterprise-usage-metrics [options]`

- What: Get Copilot enterprise usage metrics
- Call: `GET /enterprises/{enterprise}/copilot/metrics/reports/enterprise-28-day/latest`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |

## `gthb api copilot enterprise-user-teams-one-day-report [options]`

- What: Get Copilot enterprise user-teams report for a specific day
- Call: `GET /enterprises/{enterprise}/copilot/metrics/reports/user-teams-1-day`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |
| `--day <value>` | yes | The day to request data for, in \`YYYY-MM-DD\` format. |

## `gthb api copilot get-copilot-cloud-agent-configuration [options]`

- What: Get Copilot cloud agent configuration for a repository
- Call: `GET /repos/{owner}/{repo}/copilot/cloud-agent/configuration`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api copilot get-copilot-coding-agent-permissions-organization [options]`

- What: Get Copilot cloud agent permissions for an organization
- Call: `GET /orgs/{org}/copilot/coding-agent/permissions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api copilot get-copilot-organization-details [options]`

- What: Get Copilot seat information and settings for an organization
- Call: `GET /orgs/{org}/copilot/billing`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api copilot get-copilot-seat-details-for-user [options]`

- What: Get Copilot seat assignment details for a user
- Call: `GET /orgs/{org}/members/{username}/copilot`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api copilot get-copilot-team-customizations [options]`

- What: Get Copilot customizations for a team
- Call: `GET /orgs/{org}/teams/{team_slug}/copilot/customizations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--team-slug <value>` | yes | The slug of the team name. |

## `gthb api copilot get-enterprise-code-review-policy [options]`

- What: Get the Copilot code review policy for an enterprise
- Call: `GET /enterprises/{enterprise}/copilot/policies/code-review`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |

## `gthb api copilot get-organization-code-review-policy [options]`

- What: Get the Copilot code review policy for an organization
- Call: `GET /orgs/{org}/copilot/policies/code-review`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api copilot get-organization-code-review-runner [options]`

- What: Get the Copilot code review runner configuration for an organization
- Call: `GET /orgs/{org}/copilot/code-review/runner`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api copilot get-organization-code-review-settings [options]`

- What: Get Copilot code review settings for an organization
- Call: `GET /orgs/{org}/copilot/code-review/settings`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api copilot get-repository-code-review-settings [options]`

- What: Get Copilot code review settings for a repository
- Call: `GET /repos/{owner}/{repo}/copilot/code-review/settings`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api copilot list-copilot-coding-agent-selected-repositories-for-organization [options]`

- What: List repositories enabled for Copilot cloud agent in an organization
- Call: `GET /orgs/{org}/copilot/coding-agent/permissions/repositories`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `repositories`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api copilot list-copilot-seats [options]`

- What: List all Copilot seat assignments for an organization
- Call: `GET /orgs/{org}/copilot/billing/seats`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `seats`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api copilot organization-one-day-usage-metrics [options]`

- What: Get Copilot organization usage metrics for a specific day
- Call: `GET /orgs/{org}/copilot/metrics/reports/organization-1-day`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--day <value>` | yes | The day to request data for, in \`YYYY-MM-DD\` format. |

## `gthb api copilot organization-repos-one-day-report [options]`

- What: Get Copilot organization repository report for a specific day
- Call: `GET /orgs/{org}/copilot/metrics/reports/repos-1-day`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--day <value>` | yes | The day to request data for, in \`YYYY-MM-DD\` format. |

## `gthb api copilot organization-usage-metrics [options]`

- What: Get Copilot organization usage metrics
- Call: `GET /orgs/{org}/copilot/metrics/reports/organization-28-day/latest`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api copilot organization-user-teams-one-day-report [options]`

- What: Get Copilot organization user-teams report for a specific day
- Call: `GET /orgs/{org}/copilot/metrics/reports/user-teams-1-day`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--day <value>` | yes | The day to request data for, in \`YYYY-MM-DD\` format. |

## `gthb api copilot organization-users-one-day-usage-metrics [options]`

- What: Get Copilot organization users usage metrics for a specific day
- Call: `GET /orgs/{org}/copilot/metrics/reports/users-1-day`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--day <value>` | yes | The day to request data for, in \`YYYY-MM-DD\` format. |

## `gthb api copilot organization-users-usage-metrics [options]`

- What: Get Copilot organization users usage metrics
- Call: `GET /orgs/{org}/copilot/metrics/reports/users-28-day/latest`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api copilot users-one-day-usage-metrics [options]`

- What: Get Copilot users usage metrics for a specific day
- Call: `GET /enterprises/{enterprise}/copilot/metrics/reports/users-1-day`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |
| `--day <value>` | yes | The day to request data for, in \`YYYY-MM-DD\` format. |

## `gthb api copilot users-usage-metrics [options]`

- What: Get Copilot users usage metrics
- Call: `GET /enterprises/{enterprise}/copilot/metrics/reports/users-28-day/latest`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |
