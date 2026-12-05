<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: billing

## Contents

- `get-all-budgets-org`
- `get-budget-org`
- `get-github-billing-ai-credit-usage-report-org`
- `get-github-billing-ai-credit-usage-report-user`
- `get-github-billing-premium-request-usage-report-org`
- `get-github-billing-premium-request-usage-report-user`
- `get-github-billing-usage-report-org`
- `get-github-billing-usage-report-user`
- `get-github-billing-usage-summary-report-org`
- `get-github-billing-usage-summary-report-user`

## `gthb api billing get-all-budgets-org [options]`

- What: Get all budgets for an organization
- Call: `GET /organizations/{org}/settings/billing/budgets`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--page <value>` | no | The page number of the results to fetch. |
| `--per-page <value>` | no | The number of results per page (max 100). |
| `--scope <value>` | no | Filter budgets by scope type. |
| `--user <value>` | no | Filter consumed amount details for budgets by the specified user login. |

## `gthb api billing get-budget-org [options]`

- What: Get a budget by ID for an organization
- Call: `GET /organizations/{org}/settings/billing/budgets/{budget_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--budget-id <value>` | yes | The ID corresponding to the budget. |

## `gthb api billing get-github-billing-ai-credit-usage-report-org [options]`

- What: Get billing AI credit usage report for an organization
- Call: `GET /organizations/{org}/settings/billing/ai_credit/usage`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--year <value>` | no | If specified, only return results for a single year. The value of \`year\` is an integer with four digits representing a year. For example, \`2025\`. Default value is the current year. |
| `--month <value>` | no | If specified, only return results for a single month. The value of \`month\` is an integer between \`1\` and \`12\`. Default value is the current month. If no year is specified the default \`year\` is used. |
| `--day <value>` | no | If specified, only return results for a single day. The value of \`day\` is an integer between \`1\` and \`31\`. If no \`year\` or \`month\` is specified, the default \`year\` and \`month\` are used. |
| `--user <value>` | no | The user name to query usage for. The name is not case sensitive. |
| `--model <value>` | no | The model name to query usage for. The name is not case sensitive. |
| `--product <value>` | no | The product name to query usage for. The name is not case sensitive. |

## `gthb api billing get-github-billing-ai-credit-usage-report-user [options]`

- What: Get billing AI credit usage report for a user
- Call: `GET /users/{username}/settings/billing/ai_credit/usage`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--year <value>` | no | If specified, only return results for a single year. The value of \`year\` is an integer with four digits representing a year. For example, \`2025\`. Default value is the current year. |
| `--month <value>` | no | If specified, only return results for a single month. The value of \`month\` is an integer between \`1\` and \`12\`. Default value is the current month. If no year is specified the default \`year\` is used. |
| `--day <value>` | no | If specified, only return results for a single day. The value of \`day\` is an integer between \`1\` and \`31\`. If no \`year\` or \`month\` is specified, the default \`year\` and \`month\` are used. |
| `--model <value>` | no | The model name to query usage for. The name is not case sensitive. |
| `--product <value>` | no | The product name to query usage for. The name is not case sensitive. |

## `gthb api billing get-github-billing-premium-request-usage-report-org [options]`

- What: Get billing premium request usage report for an organization
- Call: `GET /organizations/{org}/settings/billing/premium_request/usage`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--year <value>` | no | If specified, only return results for a single year. The value of \`year\` is an integer with four digits representing a year. For example, \`2025\`. Default value is the current year. |
| `--month <value>` | no | If specified, only return results for a single month. The value of \`month\` is an integer between \`1\` and \`12\`. Default value is the current month. If no year is specified the default \`year\` is used. |
| `--day <value>` | no | If specified, only return results for a single day. The value of \`day\` is an integer between \`1\` and \`31\`. If no \`year\` or \`month\` is specified, the default \`year\` and \`month\` are used. |
| `--user <value>` | no | The user name to query usage for. The name is not case sensitive. |
| `--model <value>` | no | The model name to query usage for. The name is not case sensitive. |
| `--product <value>` | no | The product name to query usage for. The name is not case sensitive. |

## `gthb api billing get-github-billing-premium-request-usage-report-user [options]`

- What: Get billing premium request usage report for a user
- Call: `GET /users/{username}/settings/billing/premium_request/usage`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--year <value>` | no | If specified, only return results for a single year. The value of \`year\` is an integer with four digits representing a year. For example, \`2025\`. Default value is the current year. |
| `--month <value>` | no | If specified, only return results for a single month. The value of \`month\` is an integer between \`1\` and \`12\`. Default value is the current month. If no year is specified the default \`year\` is used. |
| `--day <value>` | no | If specified, only return results for a single day. The value of \`day\` is an integer between \`1\` and \`31\`. If no \`year\` or \`month\` is specified, the default \`year\` and \`month\` are used. |
| `--model <value>` | no | The model name to query usage for. The name is not case sensitive. |
| `--product <value>` | no | The product name to query usage for. The name is not case sensitive. |

## `gthb api billing get-github-billing-usage-report-org [options]`

- What: Get billing usage report for an organization
- Call: `GET /organizations/{org}/settings/billing/usage`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--year <value>` | no | If specified, only return results for a single year. The value of \`year\` is an integer with four digits representing a year. For example, \`2025\`. Default value is the current year. |
| `--month <value>` | no | If specified, only return results for a single month. The value of \`month\` is an integer between \`1\` and \`12\`. If no year is specified the default \`year\` is used. |
| `--day <value>` | no | If specified, only return results for a single day. The value of \`day\` is an integer between \`1\` and \`31\`. If no \`year\` or \`month\` is specified, the default \`year\` and \`month\` are used. |

## `gthb api billing get-github-billing-usage-report-user [options]`

- What: Get billing usage report for a user
- Call: `GET /users/{username}/settings/billing/usage`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--year <value>` | no | If specified, only return results for a single year. The value of \`year\` is an integer with four digits representing a year. For example, \`2025\`. Default value is the current year. |
| `--month <value>` | no | If specified, only return results for a single month. The value of \`month\` is an integer between \`1\` and \`12\`. If no year is specified the default \`year\` is used. |
| `--day <value>` | no | If specified, only return results for a single day. The value of \`day\` is an integer between \`1\` and \`31\`. If no \`year\` or \`month\` is specified, the default \`year\` and \`month\` are used. |

## `gthb api billing get-github-billing-usage-summary-report-org [options]`

- What: Get billing usage summary for an organization
- Call: `GET /organizations/{org}/settings/billing/usage/summary`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--year <value>` | no | If specified, only return results for a single year. The value of \`year\` is an integer with four digits representing a year. For example, \`2025\`. Default value is the current year. |
| `--month <value>` | no | If specified, only return results for a single month. The value of \`month\` is an integer between \`1\` and \`12\`. Default value is the current month. If no year is specified the default \`year\` is used. |
| `--day <value>` | no | If specified, only return results for a single day. The value of \`day\` is an integer between \`1\` and \`31\`. If no \`year\` or \`month\` is specified, the default \`year\` and \`month\` are used. |
| `--repository <value>` | no | The repository name to query for usage in the format owner/repository. |
| `--product <value>` | no | The product name to query usage for. The name is not case sensitive. |
| `--sku <value>` | no | The SKU to query for usage. |

## `gthb api billing get-github-billing-usage-summary-report-user [options]`

- What: Get billing usage summary for a user
- Call: `GET /users/{username}/settings/billing/usage/summary`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--year <value>` | no | If specified, only return results for a single year. The value of \`year\` is an integer with four digits representing a year. For example, \`2025\`. Default value is the current year. |
| `--month <value>` | no | If specified, only return results for a single month. The value of \`month\` is an integer between \`1\` and \`12\`. Default value is the current month. If no year is specified the default \`year\` is used. |
| `--day <value>` | no | If specified, only return results for a single day. The value of \`day\` is an integer between \`1\` and \`31\`. If no \`year\` or \`month\` is specified, the default \`year\` and \`month\` are used. |
| `--repository <value>` | no | The repository name to query for usage in the format owner/repository. |
| `--product <value>` | no | The product name to query usage for. The name is not case sensitive. |
| `--sku <value>` | no | The SKU to query for usage. |
