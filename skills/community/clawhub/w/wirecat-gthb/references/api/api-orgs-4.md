<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: orgs, part 4

## `gthb api orgs list-pat-grant-requests [options]`

- What: List requests to access organization resources with fine-grained personal access tokens
- Call: `GET /orgs/{org}/personal-access-token-requests`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--sort <value>` | no | The property by which to sort the results. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--owner <value>` | no | A list of owner usernames to use to filter the results. |
| `--repository <value>` | no | The name of the repository to use to filter the results. |
| `--permission <value>` | no | The permission to use to filter the results. |
| `--last-used-before <value>` | no | Only show fine-grained personal access tokens used before the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--last-used-after <value>` | no | Only show fine-grained personal access tokens used after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--token-id <value>` | no | The ID of the token |

## `gthb api orgs list-pat-grants [options]`

- What: List fine-grained personal access tokens with access to organization resources
- Call: `GET /orgs/{org}/personal-access-tokens`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--sort <value>` | no | The property by which to sort the results. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--owner <value>` | no | A list of owner usernames to use to filter the results. |
| `--repository <value>` | no | The name of the repository to use to filter the results. |
| `--permission <value>` | no | The permission to use to filter the results. |
| `--last-used-before <value>` | no | Only show fine-grained personal access tokens used before the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--last-used-after <value>` | no | Only show fine-grained personal access tokens used after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--token-id <value>` | no | The ID of the token |

## `gthb api orgs list-pending-invitations [options]`

- What: List pending organization invitations
- Call: `GET /orgs/{org}/invitations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--role <value>` | no | Filter invitations by their member role. |
| `--invitation-source <value>` | no | Filter invitations by their invitation source. |

## `gthb api orgs list-public-members [options]`

- What: List public organization members
- Call: `GET /orgs/{org}/public_members`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-security-manager-teams [options]`

- What: List security manager teams
- Call: `GET /orgs/{org}/security-managers`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
