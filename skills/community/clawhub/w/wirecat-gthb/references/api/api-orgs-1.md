<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: orgs, part 1

## Contents

- `api-insights-get-route-stats-by-actor`
- `api-insights-get-subject-stats`
- `api-insights-get-summary-stats`
- `api-insights-get-summary-stats-by-actor`
- `api-insights-get-summary-stats-by-user`
- `api-insights-get-time-stats`
- `api-insights-get-time-stats-by-actor`
- `api-insights-get-time-stats-by-user`
- `api-insights-get-user-stats`
- `check-blocked-user`
- `check-membership-for-user`
- `check-public-membership-for-user`
- `custom-properties-for-repos-get-organization-definition`
- `custom-properties-for-repos-get-organization-definitions`

## `gthb api orgs api-insights-get-route-stats-by-actor [options]`

- What: Get route stats by actor
- Call: `GET /orgs/{org}/insights/api/route-stats/{actor_type}/{actor_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--actor-type <value>` | yes | The type of the actor |
| `--actor-id <value>` | yes | The ID of the actor |
| `--min-timestamp <value>` | yes | The minimum timestamp to query for stats. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--max-timestamp <value>` | no | The maximum timestamp to query for stats. Defaults to the time 30 days ago. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--direction <value>` | no | The direction to sort the results by. |
| `--sort <value>` | no | The property to sort the results by. |
| `--api-route-substring <value>` | no | Providing a substring will filter results where the API route contains the substring. This is a case-insensitive search. |

## `gthb api orgs api-insights-get-subject-stats [options]`

- What: Get subject stats
- Call: `GET /orgs/{org}/insights/api/subject-stats`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--min-timestamp <value>` | yes | The minimum timestamp to query for stats. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--max-timestamp <value>` | no | The maximum timestamp to query for stats. Defaults to the time 30 days ago. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--direction <value>` | no | The direction to sort the results by. |
| `--sort <value>` | no | The property to sort the results by. |
| `--subject-name-substring <value>` | no | Providing a substring will filter results where the subject name contains the substring. This is a case-insensitive search. |

## `gthb api orgs api-insights-get-summary-stats [options]`

- What: Get summary stats
- Call: `GET /orgs/{org}/insights/api/summary-stats`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--min-timestamp <value>` | yes | The minimum timestamp to query for stats. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--max-timestamp <value>` | no | The maximum timestamp to query for stats. Defaults to the time 30 days ago. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |

## `gthb api orgs api-insights-get-summary-stats-by-actor [options]`

- What: Get summary stats by actor
- Call: `GET /orgs/{org}/insights/api/summary-stats/{actor_type}/{actor_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--min-timestamp <value>` | yes | The minimum timestamp to query for stats. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--max-timestamp <value>` | no | The maximum timestamp to query for stats. Defaults to the time 30 days ago. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--actor-type <value>` | yes | The type of the actor |
| `--actor-id <value>` | yes | The ID of the actor |

## `gthb api orgs api-insights-get-summary-stats-by-user [options]`

- What: Get summary stats by user
- Call: `GET /orgs/{org}/insights/api/summary-stats/users/{user_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--user-id <value>` | yes | The ID of the user to query for stats |
| `--min-timestamp <value>` | yes | The minimum timestamp to query for stats. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--max-timestamp <value>` | no | The maximum timestamp to query for stats. Defaults to the time 30 days ago. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |

## `gthb api orgs api-insights-get-time-stats [options]`

- What: Get time stats
- Call: `GET /orgs/{org}/insights/api/time-stats`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--min-timestamp <value>` | yes | The minimum timestamp to query for stats. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--max-timestamp <value>` | no | The maximum timestamp to query for stats. Defaults to the time 30 days ago. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--timestamp-increment <value>` | yes | The increment of time used to breakdown the query results (5m, 10m, 1h, etc.) |

## `gthb api orgs api-insights-get-time-stats-by-actor [options]`

- What: Get time stats by actor
- Call: `GET /orgs/{org}/insights/api/time-stats/{actor_type}/{actor_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--actor-type <value>` | yes | The type of the actor |
| `--actor-id <value>` | yes | The ID of the actor |
| `--min-timestamp <value>` | yes | The minimum timestamp to query for stats. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--max-timestamp <value>` | no | The maximum timestamp to query for stats. Defaults to the time 30 days ago. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--timestamp-increment <value>` | yes | The increment of time used to breakdown the query results (5m, 10m, 1h, etc.) |

## `gthb api orgs api-insights-get-time-stats-by-user [options]`

- What: Get time stats by user
- Call: `GET /orgs/{org}/insights/api/time-stats/users/{user_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--user-id <value>` | yes | The ID of the user to query for stats |
| `--min-timestamp <value>` | yes | The minimum timestamp to query for stats. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--max-timestamp <value>` | no | The maximum timestamp to query for stats. Defaults to the time 30 days ago. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--timestamp-increment <value>` | yes | The increment of time used to breakdown the query results (5m, 10m, 1h, etc.) |

## `gthb api orgs api-insights-get-user-stats [options]`

- What: Get user stats
- Call: `GET /orgs/{org}/insights/api/user-stats/{user_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--user-id <value>` | yes | The ID of the user to query for stats |
| `--min-timestamp <value>` | yes | The minimum timestamp to query for stats. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--max-timestamp <value>` | no | The maximum timestamp to query for stats. Defaults to the time 30 days ago. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--direction <value>` | no | The direction to sort the results by. |
| `--sort <value>` | no | The property to sort the results by. |
| `--actor-name-substring <value>` | no | Providing a substring will filter results where the actor name contains the substring. This is a case-insensitive search. |

## `gthb api orgs check-blocked-user [options]`

- What: Check if a user is blocked by an organization
- Call: `GET /orgs/{org}/blocks/{username}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api orgs check-membership-for-user [options]`

- What: Check organization membership for a user
- Call: `GET /orgs/{org}/members/{username}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api orgs check-public-membership-for-user [options]`

- What: Check public organization membership for a user
- Call: `GET /orgs/{org}/public_members/{username}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api orgs custom-properties-for-repos-get-organization-definition [options]`

- What: Get a custom property for an organization
- Call: `GET /orgs/{org}/properties/schema/{custom_property_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--custom-property-name <value>` | yes | The custom property name |

## `gthb api orgs custom-properties-for-repos-get-organization-definitions [options]`

- What: Get all custom properties for an organization
- Call: `GET /orgs/{org}/properties/schema`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
