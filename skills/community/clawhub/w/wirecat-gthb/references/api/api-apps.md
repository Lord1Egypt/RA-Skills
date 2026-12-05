<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: apps

## Contents

- `get-authenticated`
- `get-by-slug`
- `get-installation`
- `get-org-installation`
- `get-repo-installation`
- `get-subscription-plan-for-account`
- `get-subscription-plan-for-account-stubbed`
- `get-user-installation`
- `list-accounts-for-plan`
- `list-accounts-for-plan-stubbed`
- `list-installation-repos-for-authenticated-user`
- `list-installation-requests-for-authenticated-app`
- `list-installations`
- `list-installations-for-authenticated-user`
- `list-plans`
- `list-plans-stubbed`
- `list-repos-accessible-to-installation`
- `list-subscriptions-for-authenticated-user`
- `list-subscriptions-for-authenticated-user-stubbed`

## `gthb api apps get-authenticated`

- What: Get the authenticated app
- Call: `GET /app`, effect: read

## `gthb api apps get-by-slug [options]`

- What: Get an app
- Call: `GET /apps/{app_slug}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--app-slug <value>` | yes | app\_slug |

## `gthb api apps get-installation [options]`

- What: Get an installation for the authenticated app
- Call: `GET /app/installations/{installation_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--installation-id <value>` | yes | The unique identifier of the installation. |

## `gthb api apps get-org-installation [options]`

- What: Get an organization installation for the authenticated app
- Call: `GET /orgs/{org}/installation`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api apps get-repo-installation [options]`

- What: Get a repository installation for the authenticated app
- Call: `GET /repos/{owner}/{repo}/installation`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api apps get-subscription-plan-for-account [options]`

- What: Get a subscription plan for an account
- Call: `GET /marketplace_listing/accounts/{account_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--account-id <value>` | yes | account\_id parameter |

## `gthb api apps get-subscription-plan-for-account-stubbed [options]`

- What: Get a subscription plan for an account (stubbed)
- Call: `GET /marketplace_listing/stubbed/accounts/{account_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--account-id <value>` | yes | account\_id parameter |

## `gthb api apps get-user-installation [options]`

- What: Get a user installation for the authenticated app
- Call: `GET /users/{username}/installation`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api apps list-accounts-for-plan [options]`

- What: List accounts for a plan
- Call: `GET /marketplace_listing/plans/{plan_id}/accounts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--plan-id <value>` | yes | The unique identifier of the plan. |
| `--sort <value>` | no | The property to sort the results by. |
| `--direction <value>` | no | To return the oldest accounts first, set to \`asc\`. Ignored without the \`sort\` parameter. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api apps list-accounts-for-plan-stubbed [options]`

- What: List accounts for a plan (stubbed)
- Call: `GET /marketplace_listing/stubbed/plans/{plan_id}/accounts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--plan-id <value>` | yes | The unique identifier of the plan. |
| `--sort <value>` | no | The property to sort the results by. |
| `--direction <value>` | no | To return the oldest accounts first, set to \`asc\`. Ignored without the \`sort\` parameter. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api apps list-installation-repos-for-authenticated-user [options]`

- What: List repositories accessible to the user access token
- Call: `GET /user/installations/{installation_id}/repositories`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `repositories`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--installation-id <value>` | yes | The unique identifier of the installation. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api apps list-installation-requests-for-authenticated-app [options]`

- What: List installation requests for the authenticated app
- Call: `GET /app/installation-requests`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api apps list-installations [options]`

- What: List installations for the authenticated app
- Call: `GET /app/installations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--since <value>` | no | Only show results that were last updated after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--outdated <value>` | no | outdated |

## `gthb api apps list-installations-for-authenticated-user [options]`

- What: List app installations accessible to the user access token
- Call: `GET /user/installations`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `installations`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api apps list-plans [options]`

- What: List plans
- Call: `GET /marketplace_listing/plans`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api apps list-plans-stubbed [options]`

- What: List plans (stubbed)
- Call: `GET /marketplace_listing/stubbed/plans`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api apps list-repos-accessible-to-installation [options]`

- What: List repositories accessible to the app installation
- Call: `GET /installation/repositories`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `repositories`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api apps list-subscriptions-for-authenticated-user [options]`

- What: List subscriptions for the authenticated user
- Call: `GET /user/marketplace_purchases`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api apps list-subscriptions-for-authenticated-user-stubbed [options]`

- What: List subscriptions for the authenticated user (stubbed)
- Call: `GET /user/marketplace_purchases/stubbed`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
