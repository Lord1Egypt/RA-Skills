<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: security-advisories

## Contents

- `get-global-advisory`
- `get-repository-advisory`
- `get-repository-advisory-comment`
- `list-global-advisories`
- `list-org-repository-advisories`
- `list-repository-advisories`
- `list-repository-advisory-comments`

## `gthb api security-advisories get-global-advisory [options]`

- What: Get a global security advisory
- Call: `GET /advisories/{ghsa_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--ghsa-id <value>` | yes | The GHSA (GitHub Security Advisory) identifier of the advisory. |

## `gthb api security-advisories get-repository-advisory [options]`

- What: Get a repository security advisory
- Call: `GET /repos/{owner}/{repo}/security-advisories/{ghsa_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--ghsa-id <value>` | yes | The GHSA (GitHub Security Advisory) identifier of the advisory. |

## `gthb api security-advisories get-repository-advisory-comment [options]`

- What: Get a repository advisory comment
- Call: `GET /repos/{owner}/{repo}/security-advisories/{ghsa_id}/comments/{comment_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--ghsa-id <value>` | yes | The GHSA (GitHub Security Advisory) identifier of the advisory. |
| `--comment-id <value>` | yes | The unique identifier of the comment. |

## `gthb api security-advisories list-global-advisories [options]`

- What: List global security advisories
- Call: `GET /advisories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--ghsa-id <value>` | no | If specified, only advisories with this GHSA (GitHub Security Advisory) identifier will be returned. |
| `--type <value>` | no | If specified, only advisories of this type will be returned. By default, a request with no other parameters defined will only return reviewed advisories that are not malware. |
| `--cve-id <value>` | no | If specified, only advisories with this CVE (Common Vulnerabilities and Exposures) identifier will be returned. |
| `--ecosystem <value>` | no | If specified, only advisories for these ecosystems will be returned. |
| `--severity <value>` | no | If specified, only advisories with these severities will be returned. |
| `--cwes <value>` | no | If specified, only advisories with these Common Weakness Enumerations (CWEs) will be returned. |
| `--is-withdrawn <value>` | no | Whether to only return advisories that have been withdrawn. |
| `--affects <value>` | no | If specified, only return advisories that affect any of \`package\` or \`package@version\`. A maximum of 1000 packages can be specified. |
| `--published <value>` | no | If specified, only return advisories that were published on a date or date range. |
| `--updated <value>` | no | If specified, only return advisories that were updated on a date or date range. |
| `--modified <value>` | no | If specified, only show advisories that were updated or published on a date or date range. |
| `--epss-percentage <value>` | no | If specified, only return advisories that have an EPSS percentage score that matches the provided value. |
| `--epss-percentile <value>` | no | If specified, only return advisories that have an EPSS percentile score that matches the provided value. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--direction <value>` | no | The direction to sort the results by. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--sort <value>` | no | The property to sort the results by. |

## `gthb api security-advisories list-org-repository-advisories [options]`

- What: List repository security advisories for an organization
- Call: `GET /orgs/{org}/security-advisories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--sort <value>` | no | The property to sort the results by. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of advisories to return per page. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--state <value>` | no | Filter by the state of the repository advisories. Only advisories of this state will be returned. |

## `gthb api security-advisories list-repository-advisories [options]`

- What: List repository security advisories
- Call: `GET /repos/{owner}/{repo}/security-advisories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--direction <value>` | no | The direction to sort the results by. |
| `--sort <value>` | no | The property to sort the results by. |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of advisories to return per page. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--state <value>` | no | Filter by state of the repository advisories. Only advisories of this state will be returned. |

## `gthb api security-advisories list-repository-advisory-comments [options]`

- What: List repository security advisory comments
- Call: `GET /repos/{owner}/{repo}/security-advisories/{ghsa_id}/comments`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--ghsa-id <value>` | yes | The GHSA (GitHub Security Advisory) identifier of the advisory. |
| `--since <value>` | no | Only show results that were last updated after the given time. This is a timestamp in \[ISO 8601\](https://en.wikipedia.org/wiki/ISO\_8601) format: \`YYYY-MM-DDTHH:MM:SSZ\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
