<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: packages, part 2

## `gthb api packages list-packages-for-organization [options]`

- What: List packages for an organization
- Call: `GET /orgs/{org}/packages`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--visibility <value>` | no | The selected visibility of the packages.  This parameter is optional and only filters an existing result set. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |

## `gthb api packages list-packages-for-user [options]`

- What: List packages for a user
- Call: `GET /users/{username}/packages`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--visibility <value>` | no | The selected visibility of the packages.  This parameter is optional and only filters an existing result set. |
| `--username <value>` | yes | The handle for the GitHub user account. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
