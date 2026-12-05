<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: hosted-compute

## `gthb api hosted-compute get-network-configuration-for-org [options]`

- What: Get a hosted compute network configuration for an organization
- Call: `GET /orgs/{org}/settings/network-configurations/{network_configuration_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--network-configuration-id <value>` | yes | Unique identifier of the hosted compute network configuration. |

## `gthb api hosted-compute get-network-settings-for-org [options]`

- What: Get a hosted compute network settings resource for an organization
- Call: `GET /orgs/{org}/settings/network-settings/{network_settings_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--network-settings-id <value>` | yes | Unique identifier of the hosted compute network settings. |

## `gthb api hosted-compute list-network-configurations-for-org [options]`

- What: List hosted compute network configurations for an organization
- Call: `GET /orgs/{org}/settings/network-configurations`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `network_configurations`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |
