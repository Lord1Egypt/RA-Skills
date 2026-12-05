<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: orgs, part 2

## Contents

- `custom-properties-for-repos-get-organization-values`
- `external-properties-for-repos-get-organization-app-installations`
- `external-properties-for-repos-get-organization-definitions`
- `get`
- `get-cluster-deployment-records-job`
- `get-immutable-releases-settings`
- `get-immutable-releases-settings-repositories`
- `get-membership-for-authenticated-user`
- `get-membership-for-user`
- `get-org-role`
- `get-org-ruleset-history`
- `get-org-ruleset-version`
- `list`
- `list-app-installations`
- `list-artifact-deployment-records`
- `list-artifact-storage-records`
- `list-attestation-repositories`
- `list-attestations`

## `gthb api orgs custom-properties-for-repos-get-organization-values [options]`

- What: List custom property values for organization repositories
- Call: `GET /orgs/{org}/properties/values`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--repository-query <value>` | no | Finds repositories in the organization with a query containing one or more search keywords and qualifiers. Qualifiers allow you to limit your search to specific areas of GitHub. The REST API supports the same qualifiers as the web interface for GitHub. To learn more about the format of the query, see \[Constructing a search query\](https://docs.github.com/rest/search/search#constructing-a-search-query). See "\[Searching for repositories\](https://docs.github.com/articles/searching-for-repositories/)" for a detailed list of qualifiers. |

## `gthb api orgs external-properties-for-repos-get-organization-app-installations [options]`

- What: Get registered app installations for external custom properties
- Call: `GET /orgs/{org}/properties/installations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api orgs external-properties-for-repos-get-organization-definitions [options]`

- What: Get all external custom properties for a GitHub App installation in an organization
- Call: `GET /orgs/{org}/properties/installations/schema`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api orgs get [options]`

- What: Get an organization
- Call: `GET /orgs/{org}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api orgs get-cluster-deployment-records-job [options]`

- What: Get cluster deployment records job status
- Call: `GET /orgs/{org}/artifacts/metadata/deployment-record/cluster/{cluster}/jobs/{job_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--cluster <value>` | yes | The cluster name. |
| `--job-id <value>` | yes | The ID of the job. |

## `gthb api orgs get-immutable-releases-settings [options]`

- What: Get immutable releases settings for an organization
- Call: `GET /orgs/{org}/settings/immutable-releases`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api orgs get-immutable-releases-settings-repositories [options]`

- What: List selected repositories for immutable releases enforcement
- Call: `GET /orgs/{org}/settings/immutable-releases/repositories`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `repositories`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api orgs get-membership-for-authenticated-user [options]`

- What: Get an organization membership for the authenticated user
- Call: `GET /user/memberships/orgs/{org}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api orgs get-membership-for-user [options]`

- What: Get organization membership for a user
- Call: `GET /orgs/{org}/memberships/{username}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api orgs get-org-role [options]`

- What: Get an organization role
- Call: `GET /orgs/{org}/organization-roles/{role_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--role-id <value>` | yes | The unique identifier of the role. |

## `gthb api orgs get-org-ruleset-history [options]`

- What: Get organization ruleset history
- Call: `GET /orgs/{org}/rulesets/{ruleset_id}/history`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--ruleset-id <value>` | yes | The ID of the ruleset. |

## `gthb api orgs get-org-ruleset-version [options]`

- What: Get organization ruleset version
- Call: `GET /orgs/{org}/rulesets/{ruleset_id}/history/{version_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--ruleset-id <value>` | yes | The ID of the ruleset. |
| `--version-id <value>` | yes | The ID of the version |

## `gthb api orgs list [options]`

- What: List organizations
- Call: `GET /organizations`, effect: read

| Flag | Required | What |
|---|---|---|
| `--since <value>` | no | An organization ID. Only return organizations with an ID greater than this ID. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api orgs list-app-installations [options]`

- What: List app installations for an organization
- Call: `GET /orgs/{org}/installations`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `installations`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api orgs list-artifact-deployment-records [options]`

- What: List artifact deployment records
- Call: `GET /orgs/{org}/artifacts/{subject_digest}/metadata/deployment-records`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--subject-digest <value>` | yes | The SHA256 digest of the artifact, in the form \`sha256:HEX\_DIGEST\`. |

## `gthb api orgs list-artifact-storage-records [options]`

- What: List artifact storage records
- Call: `GET /orgs/{org}/artifacts/{subject_digest}/metadata/storage-records`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--subject-digest <value>` | yes | The parameter should be set to the attestation's subject's SHA256 digest, in the form \`sha256:HEX\_DIGEST\`. |

## `gthb api orgs list-attestation-repositories [options]`

- What: List attestation repositories
- Call: `GET /orgs/{org}/attestations/repositories`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--predicate-type <value>` | no | Optional filter for fetching attestations with a given predicate type. |

## `gthb api orgs list-attestations [options]`

- What: List attestations
- Call: `GET /orgs/{org}/attestations/{subject_digest}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--before <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results before this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--after <value>` | no | A cursor, as given in the \[Link header\](https://docs.github.com/rest/guides/using-pagination-in-the-rest-api#using-link-headers). If specified, the query only searches for results after this cursor. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--subject-digest <value>` | yes | The parameter should be set to the attestation's subject's SHA256 digest, in the form \`sha256:HEX\_DIGEST\`. |
| `--predicate-type <value>` | no | Optional filter for fetching attestations with a given predicate type. |
