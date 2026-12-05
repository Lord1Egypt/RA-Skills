<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: campaigns

## `gthb api campaigns get-campaign-summary [options]`

- What: Get a campaign for an organization
- Call: `GET /orgs/{org}/campaigns/{campaign_number}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--campaign-number <value>` | yes | The campaign number. |

## `gthb api campaigns list-org-campaigns [options]`

- What: List campaigns for an organization
- Call: `GET /orgs/{org}/campaigns`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--direction <value>` | no | The direction to sort the results by. |
| `--state <value>` | no | If specified, only campaigns with this state will be returned. |
| `--sort <value>` | no | The property by which to sort the results. |
