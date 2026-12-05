<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: dependabot, part 1

## Contents

- `get-alert`
- `get-org-public-key`
- `get-org-secret`
- `get-repo-public-key`
- `get-repo-secret`
- `get-repository-runner-settings`
- `list-alerts-for-enterprise`
- `list-alerts-for-org`
- `list-alerts-for-repo`

## `gthb api dependabot get-alert [options]`

- What: Get a Dependabot alert
- Call: `GET /repos/{owner}/{repo}/dependabot/alerts/{alert_number}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--alert-number <value>` | yes | The number that identifies a Dependabot alert in its repository. |

## `gthb api dependabot get-org-public-key [options]`

- What: Get an organization public key
- Call: `GET /orgs/{org}/dependabot/secrets/public-key`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api dependabot get-org-secret [options]`

- What: Get an organization secret
- Call: `GET /orgs/{org}/dependabot/secrets/{secret_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--secret-name <value>` | yes | The name of the secret. |

## `gthb api dependabot get-repo-public-key [options]`

- What: Get a repository public key
- Call: `GET /repos/{owner}/{repo}/dependabot/secrets/public-key`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api dependabot get-repo-secret [options]`

- What: Get a repository secret
- Call: `GET /repos/{owner}/{repo}/dependabot/secrets/{secret_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--secret-name <value>` | yes | The name of the secret. |

## `gthb api dependabot get-repository-runner-settings [options]`

- What: Get repository Dependabot runner settings
- Call: `GET /repos/{owner}/{repo}/dependabot/runner-settings`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |

## `gthb api dependabot list-alerts-for-enterprise [options]`

- What: List Dependabot alerts for an enterprise
- Call: `GET /enterprises/{enterprise}/dependabot/alerts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |
| `--classification <value>` | no | A comma-separated list of vulnerability classifications. If specified, only alerts for vulnerabilities with these classifications will be returned. |
| `--state <value>` | no | A comma-separated list of states. If specified, only alerts with these states will be returned. |
| `--severity <value>` | no | A comma-separated list of severities. If specified, only alerts with these severities will be returned. |
| `--ecosystem <value>` | no | A comma-separated list of ecosystems. If specified, only alerts for these ecosystems will be returned. |
| `--package <value>` | no | A comma-separated list of package names. If specified, only alerts for these packages will be returned. |
| `--epss-percentage <value>` | no | CVE Exploit Prediction Scoring System (EPSS) percentage. Can be specified as: |
| `--has <value>` | no | Filters the list of alerts based on whether the alert has the given value. If specified, only alerts meeting this criterion will be returned. |
| `--assignee <value>` | no | Filter alerts by assignees. |
| `--scope <value>` | no | The scope of the vulnerable dependency. If specified, only alerts with this scope will be returned. |
| `--relationship <value>` | no | A comma-separated list of relationships of the vulnerable dependency to your project. If specified, only alerts with these relationships will be returned. |
| `--sort <value>` | no | The property by which to sort the results. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api dependabot list-alerts-for-org [options]`

- What: List Dependabot alerts for an organization
- Call: `GET /orgs/{org}/dependabot/alerts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--classification <value>` | no | A comma-separated list of vulnerability classifications. If specified, only alerts for vulnerabilities with these classifications will be returned. |
| `--state <value>` | no | A comma-separated list of states. If specified, only alerts with these states will be returned. |
| `--severity <value>` | no | A comma-separated list of severities. If specified, only alerts with these severities will be returned. |
| `--ecosystem <value>` | no | A comma-separated list of ecosystems. If specified, only alerts for these ecosystems will be returned. |
| `--package <value>` | no | A comma-separated list of package names. If specified, only alerts for these packages will be returned. |
| `--epss-percentage <value>` | no | CVE Exploit Prediction Scoring System (EPSS) percentage. Can be specified as: |
| `--artifact-registry-url <value>` | no | A comma-separated list of artifact registry URLs. If specified, only alerts for repositories with storage records matching these URLs will be returned. |
| `--artifact-registry <value>` | no | A comma-separated list of Artifact Registry name strings. If specified, only alerts for repositories with storage records matching these registries will be returned. |
| `--has <value>` | no | Filters the list of alerts based on whether the alert has the given value. If specified, only alerts meeting this criterion will be returned. |
| `--assignee <value>` | no | Filter alerts by assignees. |
| `--runtime-risk <value>` | no | A comma-separated list of runtime risk strings. If specified, only alerts for repositories with deployment records matching these risks will be returned. |
| `--scope <value>` | no | The scope of the vulnerable dependency. If specified, only alerts with this scope will be returned. |
| `--relationship <value>` | no | A comma-separated list of relationships of the vulnerable dependency to your project. If specified, only alerts with these relationships will be returned. |
| `--sort <value>` | no | The property by which to sort the results. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api dependabot list-alerts-for-repo [options]`

- What: List Dependabot alerts for a repository
- Call: `GET /repos/{owner}/{repo}/dependabot/alerts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--classification <value>` | no | A comma-separated list of vulnerability classifications. If specified, only alerts for vulnerabilities with these classifications will be returned. |
| `--state <value>` | no | A comma-separated list of states. If specified, only alerts with these states will be returned. |
| `--severity <value>` | no | A comma-separated list of severities. If specified, only alerts with these severities will be returned. |
| `--ecosystem <value>` | no | A comma-separated list of ecosystems. If specified, only alerts for these ecosystems will be returned. |
| `--package <value>` | no | A comma-separated list of package names. If specified, only alerts for these packages will be returned. |
| `--manifest <value>` | no | A comma-separated list of full manifest paths. If specified, only alerts for these manifests will be returned. |
| `--epss-percentage <value>` | no | CVE Exploit Prediction Scoring System (EPSS) percentage. Can be specified as: |
| `--has <value>` | no | Filters the list of alerts based on whether the alert has the given value. If specified, only alerts meeting this criterion will be returned. |
| `--assignee <value>` | no | Filter alerts by assignees. |
| `--scope <value>` | no | The scope of the vulnerable dependency. If specified, only alerts with this scope will be returned. |
| `--relationship <value>` | no | A comma-separated list of relationships of the vulnerable dependency to your project. If specified, only alerts with these relationships will be returned. |
| `--sort <value>` | no | The property by which to sort the results. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
