<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: packages, part 1

## Contents

- `get-all-package-versions-for-package-owned-by-authenticated-user`
- `get-all-package-versions-for-package-owned-by-org`
- `get-all-package-versions-for-package-owned-by-user`
- `get-package-for-authenticated-user`
- `get-package-for-organization`
- `get-package-for-user`
- `get-package-version-for-authenticated-user`
- `get-package-version-for-organization`
- `get-package-version-for-user`
- `list-docker-migration-conflicting-packages-for-authenticated-user`
- `list-docker-migration-conflicting-packages-for-organization`
- `list-docker-migration-conflicting-packages-for-user`
- `list-packages-for-authenticated-user`

## `gthb api packages get-all-package-versions-for-package-owned-by-authenticated-user [options]`

- What: List package versions for a package owned by the authenticated user
- Call: `GET /user/packages/{package_type}/{package_name}/versions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--package-name <value>` | yes | The name of the package. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--state <value>` | no | The state of the package, either active or deleted. |

## `gthb api packages get-all-package-versions-for-package-owned-by-org [options]`

- What: List package versions for a package owned by an organization
- Call: `GET /orgs/{org}/packages/{package_type}/{package_name}/versions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--package-name <value>` | yes | The name of the package. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--state <value>` | no | The state of the package, either active or deleted. |

## `gthb api packages get-all-package-versions-for-package-owned-by-user [options]`

- What: List package versions for a package owned by a user
- Call: `GET /users/{username}/packages/{package_type}/{package_name}/versions`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--package-name <value>` | yes | The name of the package. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api packages get-package-for-authenticated-user [options]`

- What: Get a package for the authenticated user
- Call: `GET /user/packages/{package_type}/{package_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--package-name <value>` | yes | The name of the package. |

## `gthb api packages get-package-for-organization [options]`

- What: Get a package for an organization
- Call: `GET /orgs/{org}/packages/{package_type}/{package_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--package-name <value>` | yes | The name of the package. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api packages get-package-for-user [options]`

- What: Get a package for a user
- Call: `GET /users/{username}/packages/{package_type}/{package_name}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--package-name <value>` | yes | The name of the package. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api packages get-package-version-for-authenticated-user [options]`

- What: Get a package version for the authenticated user
- Call: `GET /user/packages/{package_type}/{package_name}/versions/{package_version_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--package-name <value>` | yes | The name of the package. |
| `--package-version-id <value>` | yes | Unique identifier of the package version. |

## `gthb api packages get-package-version-for-organization [options]`

- What: Get a package version for an organization
- Call: `GET /orgs/{org}/packages/{package_type}/{package_name}/versions/{package_version_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--package-name <value>` | yes | The name of the package. |
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
| `--package-version-id <value>` | yes | Unique identifier of the package version. |

## `gthb api packages get-package-version-for-user [options]`

- What: Get a package version for a user
- Call: `GET /users/{username}/packages/{package_type}/{package_name}/versions/{package_version_id}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--package-name <value>` | yes | The name of the package. |
| `--package-version-id <value>` | yes | Unique identifier of the package version. |
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api packages list-docker-migration-conflicting-packages-for-authenticated-user`

- What: Get list of conflicting packages during Docker migration for authenticated-user
- Call: `GET /user/docker/conflicts`, effect: read

## `gthb api packages list-docker-migration-conflicting-packages-for-organization [options]`

- What: Get list of conflicting packages during Docker migration for organization
- Call: `GET /orgs/{org}/docker/conflicts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api packages list-docker-migration-conflicting-packages-for-user [options]`

- What: Get list of conflicting packages during Docker migration for user
- Call: `GET /users/{username}/docker/conflicts`, effect: read

| Flag | Required | What |
|---|---|---|
| `--username <value>` | yes | The handle for the GitHub user account. |

## `gthb api packages list-packages-for-authenticated-user [options]`

- What: List packages for the authenticated user's namespace
- Call: `GET /user/packages`, effect: read

| Flag | Required | What |
|---|---|---|
| `--package-type <value>` | yes | The type of supported package. Packages in GitHub's Gradle registry have the type \`maven\`. Docker images pushed to GitHub's Container registry (\`ghcr.io\`) have the type \`container\`. You can use the type \`docker\` to find images that were pushed to GitHub's Docker registry (\`docker.pkg.github.com\`), even if these have now been migrated to the Container registry. |
| `--visibility <value>` | no | The selected visibility of the packages.  This parameter is optional and only filters an existing result set. |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
