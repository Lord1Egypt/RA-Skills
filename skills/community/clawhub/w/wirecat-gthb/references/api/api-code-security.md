<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: code-security

## Contents

- `get-configuration`
- `get-configuration-for-repository`
- `get-configurations-for-enterprise`
- `get-configurations-for-org`
- `get-default-configurations`
- `get-default-configurations-for-enterprise`
- `get-repositories-for-configuration`
- `get-repositories-for-enterprise-configuration`
- `get-single-configuration-for-enterprise`

## `gthb api code-security get-configuration [options]`

- What: Get a code security configuration
- Call: `GET /orgs/{org}/code-security/configurations/{configuration_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--configuration-id <value>` | yes | The unique identifier of the code security configuration. |

## `gthb api code-security get-configuration-for-repository [options]`

- What: Get the code security configuration associated with a repository
- Call: `GET /repos/{owner}/{repo}/code-security-configuration`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api code-security get-configurations-for-enterprise [options]`

- What: Get code security configurations for an enterprise
- Call: `GET /enterprises/{enterprise}/code-security/configurations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api code-security get-configurations-for-org [options]`

- What: Get code security configurations for an organization
- Call: `GET /orgs/{org}/code-security/configurations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--target-type <value>` | no | The target type of the code security configuration |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api code-security get-default-configurations [options]`

- What: Get default code security configurations
- Call: `GET /orgs/{org}/code-security/configurations/defaults`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api code-security get-default-configurations-for-enterprise [options]`

- What: Get default code security configurations for an enterprise
- Call: `GET /enterprises/{enterprise}/code-security/configurations/defaults`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |

## `gthb api code-security get-repositories-for-configuration [options]`

- What: Get repositories associated with a code security configuration
- Call: `GET /orgs/{org}/code-security/configurations/{configuration_id}/repositories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--configuration-id <value>` | yes | The unique identifier of the code security configuration. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--status <value>` | no | A comma-separated list of statuses. If specified, only repositories with these attachment statuses will be returned. |

## `gthb api code-security get-repositories-for-enterprise-configuration [options]`

- What: Get repositories associated with an enterprise code security configuration
- Call: `GET /enterprises/{enterprise}/code-security/configurations/{configuration_id}/repositories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |
| `--configuration-id <value>` | yes | The unique identifier of the code security configuration. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--status <value>` | no | A comma-separated list of statuses. If specified, only repositories with these attachment statuses will be returned. |

## `gthb api code-security get-single-configuration-for-enterprise [options]`

- What: Retrieve a code security configuration of an enterprise
- Call: `GET /enterprises/{enterprise}/code-security/configurations/{configuration_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |
| `--configuration-id <value>` | yes | The unique identifier of the code security configuration. |
