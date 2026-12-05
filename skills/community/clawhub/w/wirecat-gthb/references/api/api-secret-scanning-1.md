<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: secret-scanning, part 1

## `gthb api secret-scanning get-alert [options]`

- What: Get a secret scanning alert
- Call: `GET /repos/{owner}/{repo}/secret-scanning/alerts/{alert_number}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--alert-number <value>` | yes | The number that identifies an alert. You can find this at the end of the URL for a code scanning alert within GitHub, and in the \`number\` field in the response from the \`GET /repos/{owner}/{repo}/code-scanning/alerts\` operation. |
| `--hide-secret <value>` | no | A boolean value representing whether or not to hide literal secrets in the results. |

## `gthb api secret-scanning get-scan-history [options]`

- What: Get secret scanning scan history for a repository
- Call: `GET /repos/{owner}/{repo}/secret-scanning/scan-history`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api secret-scanning list-alerts-for-org [options]`

- What: List secret scanning alerts for an organization
- Call: `GET /orgs/{org}/secret-scanning/alerts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--state <value>` | no | Set to \`open\` or \`resolved\` to only list secret scanning alerts in a specific state. |
| `--secret-type <value>` | no | A comma-separated list of secret types to return. All default secret patterns are returned. To return generic patterns, pass the token name(s) in the parameter. See "\[Supported secret scanning patterns\](https://docs.github.com/code-security/secret-scanning/introduction/supported-secret-scanning-patterns#supported-secrets)" for a complete list of secret types. |
| `--exclude-secret-types <value>` | no | A comma-separated list of secret types to exclude from the results. All default secret patterns are returned except those matching the specified types. Cannot be combined with the \`secret\_type\` parameter. See "\[Supported secret scanning patterns\](https://docs.github.com/code-security/secret-scanning/introduction/supported-secret-scanning-patterns#supported-secrets)" for a complete list of secret types. |
| `--exclude-providers <value>` | no | A comma-separated list of provider slugs to exclude from the results. |
| `--providers <value>` | no | A comma-separated list of provider slugs to filter by. |
| `--resolution <value>` | no | A comma-separated list of resolutions. Only secret scanning alerts with one of these resolutions are listed. Valid resolutions are \`false\_positive\`, \`wont\_fix\`, \`revoked\`, \`pattern\_edited\`, \`pattern\_deleted\` or \`used\_in\_tests\`. |
| `--assignee <value>` | no | Filters alerts by assignee. Use \`\*\` to get all assigned alerts, \`none\` to get all unassigned alerts, or a GitHub username to get alerts assigned to a specific user. |
| `--sort <value>` | no | The property to sort the results by. \`created\` means when the alert was created. \`updated\` means when the alert was updated or resolved. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for events before this cursor. To receive an initial cursor on your first request, include an empty "before" query string. |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for events after this cursor.  To receive an initial cursor on your first request, include an empty "after" query string. |
| `--validity <value>` | no | A comma-separated list of validities that, when present, will return alerts that match the validities in this list. Valid options are \`active\`, \`inactive\`, and \`unknown\`. |
| `--is-publicly-leaked <value>` | no | A boolean value representing whether or not to filter alerts by the publicly-leaked tag being present. |
| `--is-multi-repo <value>` | no | A boolean value representing whether or not to filter alerts by the multi-repo tag being present. |
| `--hide-secret <value>` | no | A boolean value representing whether or not to hide literal secrets in the results. |
| `--is-bypassed <value>` | no | A boolean value (\`true\` or \`false\`) indicating whether to filter alerts by their push protection bypass status. When set to \`true\`, only alerts that were created because a push protection rule was bypassed will be returned. When set to \`false\`, only alerts that were not caused by a push protection bypass will be returned. |
| `--included-metadata <value>` | no | A comma-separated list of metadata fields to filter alerts by. Only alerts that have all of the |
| `--owner-email-hash <value>` | no | Filters alerts to only those whose attached \`owner\_email\` metadata field matches the |

## `gthb api secret-scanning list-alerts-for-repo [options]`

- What: List secret scanning alerts for a repository
- Call: `GET /repos/{owner}/{repo}/secret-scanning/alerts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--state <value>` | no | Set to \`open\` or \`resolved\` to only list secret scanning alerts in a specific state. |
| `--secret-type <value>` | no | A comma-separated list of secret types to return. All default secret patterns are returned. To return generic patterns, pass the token name(s) in the parameter. See "\[Supported secret scanning patterns\](https://docs.github.com/code-security/secret-scanning/introduction/supported-secret-scanning-patterns#supported-secrets)" for a complete list of secret types. |
| `--exclude-secret-types <value>` | no | A comma-separated list of secret types to exclude from the results. All default secret patterns are returned except those matching the specified types. Cannot be combined with the \`secret\_type\` parameter. See "\[Supported secret scanning patterns\](https://docs.github.com/code-security/secret-scanning/introduction/supported-secret-scanning-patterns#supported-secrets)" for a complete list of secret types. |
| `--exclude-providers <value>` | no | A comma-separated list of provider slugs to exclude from the results. |
| `--providers <value>` | no | A comma-separated list of provider slugs to filter by. |
| `--resolution <value>` | no | A comma-separated list of resolutions. Only secret scanning alerts with one of these resolutions are listed. Valid resolutions are \`false\_positive\`, \`wont\_fix\`, \`revoked\`, \`pattern\_edited\`, \`pattern\_deleted\` or \`used\_in\_tests\`. |
| `--assignee <value>` | no | Filters alerts by assignee. Use \`\*\` to get all assigned alerts, \`none\` to get all unassigned alerts, or a GitHub username to get alerts assigned to a specific user. |
| `--sort <value>` | no | The property to sort the results by. \`created\` means when the alert was created. \`updated\` means when the alert was updated or resolved. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for events before this cursor. To receive an initial cursor on your first request, include an empty "before" query string. |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for events after this cursor.  To receive an initial cursor on your first request, include an empty "after" query string. |
| `--validity <value>` | no | A comma-separated list of validities that, when present, will return alerts that match the validities in this list. Valid options are \`active\`, \`inactive\`, and \`unknown\`. |
| `--is-publicly-leaked <value>` | no | A boolean value representing whether or not to filter alerts by the publicly-leaked tag being present. |
| `--is-multi-repo <value>` | no | A boolean value representing whether or not to filter alerts by the multi-repo tag being present. |
| `--hide-secret <value>` | no | A boolean value representing whether or not to hide literal secrets in the results. |
| `--is-bypassed <value>` | no | A boolean value (\`true\` or \`false\`) indicating whether to filter alerts by their push protection bypass status. When set to \`true\`, only alerts that were created because a push protection rule was bypassed will be returned. When set to \`false\`, only alerts that were not caused by a push protection bypass will be returned. |
| `--included-metadata <value>` | no | A comma-separated list of metadata fields to filter alerts by. Only alerts that have all of the |
| `--owner-email-hash <value>` | no | Filters alerts to only those whose attached \`owner\_email\` metadata field matches the |

## `gthb api secret-scanning list-locations-for-alert [options]`

- What: List locations for a secret scanning alert
- Call: `GET /repos/{owner}/{repo}/secret-scanning/alerts/{alert_number}/locations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--alert-number <value>` | yes | The number that identifies an alert. You can find this at the end of the URL for a code scanning alert within GitHub, and in the \`number\` field in the response from the \`GET /repos/{owner}/{repo}/code-scanning/alerts\` operation. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
