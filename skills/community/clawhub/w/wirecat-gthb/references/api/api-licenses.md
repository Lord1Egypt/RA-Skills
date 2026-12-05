<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: licenses

## `gthb api licenses get [options]`

- What: Get a license
- Call: `GET /licenses/{license}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--license <value>` | yes | license |

## `gthb api licenses get-all-commonly-used [options]`

- What: Get all commonly used licenses
- Call: `GET /licenses`, effect: read

| Flag | Required | What |
|---|---|---|
| `--featured <value>` | no | featured |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
