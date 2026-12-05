<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: search

## `gthb api search commits [options]`

- What: Search commits
- Call: `GET /search/commits`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `items`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--q <value>` | yes | The query contains one or more search keywords and qualifiers. Qualifiers allow you to limit your search to specific areas of GitHub. The REST API supports the same qualifiers as the web interface for GitHub. To learn more about the format of the query, see \[Constructing a search query\](https://docs.github.com/rest/search/search#constructing-a-search-query). See "\[Searching commits\](https://docs.github.com/search-github/searching-on-github/searching-commits)" for a detailed list of qualifiers. |
| `--sort <value>` | no | Sorts the results of your query by \`author-date\` or \`committer-date\`. Default: \[best match\](https://docs.github.com/rest/search/search#ranking-search-results) |
| `--order <value>` | no | Determines whether the first search result returned is the highest number of matches (\`desc\`) or lowest number of matches (\`asc\`). This parameter is ignored unless you provide \`sort\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api search issues-and-pull-requests [options]`

- What: Search issues and pull requests
- Call: `GET /search/issues`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `items`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--q <value>` | yes | The query contains one or more search keywords and qualifiers. Qualifiers allow you to limit your search to specific areas of GitHub. The REST API supports the same qualifiers as the web interface for GitHub. To learn more about the format of the query, see \[Constructing a search query\](https://docs.github.com/rest/search/search#constructing-a-search-query). See "\[Searching issues and pull requests\](https://docs.github.com/search-github/searching-on-github/searching-issues-and-pull-requests)" for a detailed list of qualifiers. |
| `--sort <value>` | no | Sorts the results of your query by the number of \`comments\`, \`reactions\`, \`reactions-+1\`, \`reactions--1\`, \`reactions-smile\`, \`reactions-thinking\_face\`, \`reactions-heart\`, \`reactions-tada\`, or \`interactions\`. You can also sort results by how recently the items were \`created\` or \`updated\`, Default: \[best match\](https://docs.github.com/rest/search/search#ranking-search-results) |
| `--order <value>` | no | Determines whether the first search result returned is the highest number of matches (\`desc\`) or lowest number of matches (\`asc\`). This parameter is ignored unless you provide \`sort\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--advanced-search <value>` | no | Set to \`true\` to use advanced search. |
| `--search-type <value>` | no | The type of search to perform on issues. When not specified, the default is lexical search. |
| `--all` | no | read every page, as the API pages it |

## `gthb api search labels [options]`

- What: Search labels
- Call: `GET /search/labels`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `items`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--repository-id <value>` | yes | The id of the repository. |
| `--q <value>` | yes | The search keywords. This endpoint does not accept qualifiers in the query. To learn more about the format of the query, see \[Constructing a search query\](https://docs.github.com/rest/search/search#constructing-a-search-query). |
| `--sort <value>` | no | Sorts the results of your query by when the label was \`created\` or \`updated\`. Default: \[best match\](https://docs.github.com/rest/search/search#ranking-search-results) |
| `--order <value>` | no | Determines whether the first search result returned is the highest number of matches (\`desc\`) or lowest number of matches (\`asc\`). This parameter is ignored unless you provide \`sort\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api search repos [options]`

- What: Search repositories
- Call: `GET /search/repositories`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `items`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--q <value>` | yes | The query contains one or more search keywords and qualifiers. Qualifiers allow you to limit your search to specific areas of GitHub. The REST API supports the same qualifiers as the web interface for GitHub. To learn more about the format of the query, see \[Constructing a search query\](https://docs.github.com/rest/search/search#constructing-a-search-query). See "\[Searching for repositories\](https://docs.github.com/articles/searching-for-repositories/)" for a detailed list of qualifiers. |
| `--sort <value>` | no | Sorts the results of your query by number of \`stars\`, \`forks\`, or \`help-wanted-issues\` or how recently the items were \`updated\`. Default: \[best match\](https://docs.github.com/rest/search/search#ranking-search-results) |
| `--order <value>` | no | Determines whether the first search result returned is the highest number of matches (\`desc\`) or lowest number of matches (\`asc\`). This parameter is ignored unless you provide \`sort\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api search topics [options]`

- What: Search topics
- Call: `GET /search/topics`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `items`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--q <value>` | yes | The query contains one or more search keywords and qualifiers. Qualifiers allow you to limit your search to specific areas of GitHub. The REST API supports the same qualifiers as the web interface for GitHub. To learn more about the format of the query, see \[Constructing a search query\](https://docs.github.com/rest/search/search#constructing-a-search-query). |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |

## `gthb api search users [options]`

- What: Search users
- Call: `GET /search/users`, effect: read
- Pages: page number: send `page` (query), one more for each page; items in `items`; the count of all in `total_count`; page size in `per_page` (query)

| Flag | Required | What |
|---|---|---|
| `--q <value>` | yes | The query contains one or more search keywords and qualifiers. Qualifiers allow you to limit your search to specific areas of GitHub. The REST API supports the same qualifiers as the web interface for GitHub. To learn more about the format of the query, see \[Constructing a search query\](https://docs.github.com/rest/search/search#constructing-a-search-query). See "\[Searching users\](https://docs.github.com/search-github/searching-on-github/searching-users)" for a detailed list of qualifiers. |
| `--sort <value>` | no | Sorts the results of your query by number of \`followers\` or \`repositories\`, or when the person \`joined\` GitHub. Default: \[best match\](https://docs.github.com/rest/search/search#ranking-search-results) |
| `--order <value>` | no | Determines whether the first search result returned is the highest number of matches (\`desc\`) or lowest number of matches (\`asc\`). This parameter is ignored unless you provide \`sort\`. |
| `--per-page <value>` | no | The number of results per page (max 100). For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--page <value>` | no | The page number of the results to fetch. For more information, see "\[Using pagination in the REST API\](https://docs.github.com/rest/using-the-rest-api/using-pagination-in-the-rest-api)." |
| `--all` | no | read every page, as the API pages it |
