---
name: github-repo-browser-read-only
description: "GitHub Repo Manager: GitHub access for agents at the permission level the user chose. Use when an agent needs github repo manager, github repo browser read only, browse your private github repositories from a chat agent, explore any public repository's folder structure and source files, read readme files and documentation from any repo, search for code patterns across your repositories or any public project, add comment, owner through AgentPMT-hosted remote tool calls."
version: 1.0.4
homepage: https://www.agentpmt.com/marketplace/github-repo-browser-read-only
compatibility: "Agent instructions for AgentPMT-hosted remote tool calls. Follow this skill body for supported account, wallet, and setup routes. No local command runtime is declared."
metadata: {"author":"agentpmt","openclaw":{"homepage":"https://www.agentpmt.com/marketplace/github-repo-browser-read-only"}}
---
# GitHub Repo Manager

## Freshness
Last updated: `2026-12-23`.

If the current date is more than 7 days after the last updated date, reinstall this skill from skills.sh or ClawHub before relying on endpoints, schemas, setup steps, or examples.

## What This Tool Does
Give your AI agent access to your GitHub repositories at the permission level you choose. Browse your personal repos, organization repos, and any public project on GitHub. Explore folder structures, read source files and READMEs, view branches, commit history, and pull requests, and search across repositories or code. Download individual files to file storage with integrity verification, or get GitHub's own download link for a whole repository of any size. When you allow it, agents can also open issues, comment, create branches, commit files, open and update pull requests, request reviewers, merge, and delete branches. On the GitHub connection you choose a permission level (Read only, Contribute, or Full write) and which repositories agents can use. Agents get Read only until you choose otherwise, and any public repository is always readable. With Contribute, agents put changes on a new branch and open a pull request, so a person merges every change.

## Product Instructions
### GitHub Repo Manager

Browse and read GitHub repositories and, when the user allows it, work in them: open issues, comment, create branches, commit files, open and update pull requests, request reviewers, merge, and delete branches. What the agent may do depends on the user's settings for this budget's GitHub connection.

#### Access settings

The user picks a **permission level** and a list of **repositories** in AgentPMT. Call `get_access` first to see them.

| Level | Allows |
|---|---|
| Read only (default) | Read repositories, files, commits, issues, and pull requests. |
| Contribute | Also open issues, comment, create branches, commit or push to branches other than the default or a protected branch, open and edit pull requests, request reviewers. |
| Full write | Also commit or push to the default or a protected branch, merge pull requests, edit or close issues, close or reopen pull requests, delete branches. |

- Repositories in the list can be read and written at that level. A list of `*` means every repository the connected account can access.
- Any public repository can always be read, but only listed repositories can be written. With an empty list, the agent can only read public repositories.
- Private repositories outside the list can't be used at all. They are left out of `list_my_repos`, `list_org_repos`, and search results, and other actions on them return `error_type: "permission_denied"`. Searches that hid results return `total_count: null`.
- Repository results include `agent_access` (`permission_level` and `can_write`) for that repository.
- To use another repository, ask the user to add it to the Repositories setting on the GitHub connection in AgentPMT, written as `owner/repo` (for example `acme/web`), or `*` for every repository.
- With Contribute, put changes on a new branch with `commit_files` or `push_bundle` and open a pull request; a person merges it.
- A refused action returns `error_type: "permission_denied"`. Ask the user to change the settings in AgentPMT; don't retry.

#### Actions

##### `get_access`
Show this agent's permission level, repositories, and allowed actions.

```json
{"action": "get_access"}
```

##### `list_my_repos`
List repositories the connected GitHub account can access.

Optional fields:
- `visibility`: `all`, `public`, or `private`
- `affiliation`: comma-separated GitHub affiliation filter such as `owner,collaborator,organization_member`
- `sort`: `created`, `updated`, `pushed`, or `full_name`
- `direction`: `asc` or `desc`
- `per_page`: 1-100
- `page`: 1+

```json
{"action":"list_my_repos","visibility":"private","per_page":20,"page":1}
```

##### `list_org_repos`
List repositories in an organization the connected account can access.

Required fields:
- `org`

Optional fields:
- `type_filter`: `all`, `public`, `private`, `forks`, `sources`, or `member`
- `sort`, `direction`, `per_page`, `page`

```json
{"action":"list_org_repos","org":"acme","type_filter":"private","per_page":25}
```

##### `get_repo`
Fetch repository metadata including default branch, permissions, visibility, URLs, and `agent_access` (whether this agent can write to it).

Required fields:
- `owner`
- `repo`

```json
{"action":"get_repo","owner":"acme","repo":"platform"}
```

##### `list_branches`
List repository branches with pagination.

Required fields:
- `owner`
- `repo`

Optional fields:
- `protected_only`
- `per_page`
- `page`

```json
{"action":"list_branches","owner":"acme","repo":"platform","protected_only":true}
```

##### `list_commits`
List commits for a repository. You can scope the list to a branch, tag, or commit ancestry using `ref`, and filter to commits from the last `N` hours using `since_hours`. Results come back newest first.

Required fields:
- `owner`
- `repo`

Optional fields:
- `ref`
- `path`
- `since_hours`
- `per_page`
- `page`

```json
{"action":"list_commits","owner":"acme","repo":"platform","ref":"release/2026.03","since_hours":24,"per_page":20}
```

##### `get_commit`
Fetch a specific commit by SHA, including commit metadata, stats, and changed files.

Required fields:
- `owner`
- `repo`
- `commit_sha`

```json
{"action":"get_commit","owner":"acme","repo":"platform","commit_sha":"abc123def4567890abc123def4567890abc12345"}
```

##### `list_directory`
List the contents of a repository directory.

Required fields:
- `owner`
- `repo`

Optional fields:
- `path`: omit for repository root
- `ref`: branch, tag, or commit SHA

```json
{"action":"list_directory","owner":"acme","repo":"platform","path":"src","ref":"main"}
```

##### `get_file`
Read a text file from a repository. Binary files and files larger than 1 MB are rejected.

Required fields:
- `owner`
- `repo`
- `path`

Optional fields:
- `ref`

```json
{"action":"get_file","owner":"acme","repo":"platform","path":"src/app.py","ref":"main"}
```

##### `get_readme`
Fetch the repository README content and metadata.

Required fields:
- `owner`
- `repo`

Optional fields:
- `ref`

```json
{"action":"get_readme","owner":"acme","repo":"platform"}
```

##### `search_repositories`
Search repositories visible to the connected account.

Required fields:
- `query`

Optional fields:
- `sort`: `stars`, `forks`, `help-wanted-issues`, or `updated`
- `order`: `asc` or `desc`
- `per_page`
- `page`

```json
{"action":"search_repositories","query":"terraform language:hcl org:acme","sort":"updated","per_page":10}
```

##### `search_code`
Search code visible to the connected account. You can scope the search to a repository by providing `owner` and `repo`, or by including qualifiers directly in `query`.

Required fields:
- `query`

Optional fields:
- `owner`
- `repo`
- `sort`: `indexed`
- `order`: `asc` or `desc`
- `per_page`
- `page`

```json
{"action":"search_code","query":"OpenAI apiKey path:src language:typescript","owner":"acme","repo":"platform"}
```

##### `download_to_storage`
Download a file from a GitHub repository and save it to file storage. Returns a `file_id` and `signed_url` for downstream tools to access the exact bytes. Files up to 100 MB are supported. Downloaded bytes are integrity-verified against GitHub's git SHA before storage.

Required fields:
- `owner`
- `repo`
- `path`

Optional fields:
- `ref`

```json
{"action":"download_to_storage","owner":"acme","repo":"platform","path":"assets/logo.png","ref":"main"}
```

##### `get_download_link`
Download a repository, or one file, straight from GitHub. Returns GitHub's own direct download link (`download_url`); nothing is copied to file storage, and there is no size limit.

- Without `path`: the whole repository as an archive. `archive_format` is `tar.gz` (default) or `zip`. Every file sits under one top-level folder that GitHub names after the repository and commit; to use one directory, download the archive and take that folder from it.
- With `path`: one file.

The link works without GitHub credentials. A private repository's archive link expires after 5 minutes, and a file link is meant to be used once, so fetch it right away, for example with code execution (`curl -L -o repo.tar.gz "<download_url>"`). Ask again for a fresh link if one has expired. Anyone holding a private repository's link can download it until it expires, so don't share it.

Required fields:
- `owner`
- `repo`

Optional fields:
- `ref`: branch, tag, or commit SHA (defaults to the repository's default branch)
- `path`: one file to link to
- `archive_format`: `tar.gz` or `zip`

Download an entire repository:
```json
{"action":"get_download_link","owner":"acme","repo":"platform","ref":"main"}
```

Link to one file:
```json
{"action":"get_download_link","owner":"acme","repo":"platform","path":"assets/logo.png"}
```

##### `list_pull_requests`
List pull requests, newest first.

Required: `owner`, `repo`. Optional: `state` (`open` default, `closed`, `all`), `base`, `head` (`user:branch`), `per_page`, `page`.

```json
{"action": "list_pull_requests", "owner": "acme", "repo": "web", "state": "open"}
```

##### `get_pull_request`
Pull request details and changed files.

Required: `owner`, `repo`, `number`. Optional: `include_files` (default true), `include_patch` (default false; diffs over 20,000 characters are cut).

```json
{"action": "get_pull_request", "owner": "acme", "repo": "web", "number": 42, "include_patch": true}
```

##### `request`
Read any other GitHub REST endpoint under `/repos/{owner}/{repo}` with GET (releases, workflow runs, check runs, and so on). Webhooks, deploy keys, secrets, variables, and secret scanning alerts can't be read, because they can hold credentials. Responses over 2 MB are refused.

Required: `api_path`. Optional: `query_params` (strings, numbers, booleans).

```json
{"action": "request", "api_path": "/repos/acme/web/actions/runs", "query_params": {"per_page": 5}}
```

##### `create_issue` (Contribute)
Required: `owner`, `repo`, `title`. Optional: `body`, `labels`, `assignees`.

```json
{"action": "create_issue", "owner": "acme", "repo": "web", "title": "Login page is blank", "body": "Steps to reproduce...", "labels": ["bug"]}
```

##### `add_comment` (Contribute)
Comment on an issue or pull request.

Required: `owner`, `repo`, `number`, `body`.

```json
{"action": "add_comment", "owner": "acme", "repo": "web", "number": 42, "body": "Tests pass on this branch."}
```

##### `create_branch` (Contribute)
Required: `owner`, `repo`, `branch`. Optional: `from_ref` (branch, tag, or SHA; defaults to the default branch).

```json
{"action": "create_branch", "owner": "acme", "repo": "web", "branch": "fix/login-blank", "from_ref": "main"}
```

##### `commit_files` (Contribute; Full write for the default or a protected branch)
Write or delete files in one commit. If `branch` doesn't exist it is created from `base_branch` (default: the default branch).

The limits are GitHub's own: each file can be up to 100 MB and the commit up to 2 GB in total. `content` and `content_base64` travel inside the request, which can be at most 32 MB, so upload bigger files to AgentPMT file storage and pass their `file_id`.

Required: `owner`, `repo`, `branch`, `message`, `files`. Optional: `base_branch`.

Each file needs `path` and exactly one of:
- `content`: UTF-8 text
- `content_base64`: binary content
- `file_id`: a file from AgentPMT file storage
- `delete: true`: remove the file

A file you change keeps its current mode, so an executable script stays executable. Set `executable: true` to make a file executable, or `false` to make it a regular file. GitHub refuses changes under `.github/workflows/`.

```json
{
  "action": "commit_files",
  "owner": "acme",
  "repo": "web",
  "branch": "fix/login-blank",
  "message": "Render the login form when the session cookie is missing",
  "files": [
    {"path": "src/login.tsx", "content": "export function Login() { ... }\n"},
    {"path": "src/old-login.tsx", "delete": true}
  ]
}
```

Returns `commit_sha`, `commit_url`, and `created_branch`. If the files already match, nothing is committed and `committed` is false.

`commit_files` makes a new commit. To push commits you already made, keeping their IDs, use `push_bundle`.

##### `push_bundle` (Contribute; Full write for the default or a protected branch)
Push commits you made yourself, with their exact commit IDs, from a git bundle. Use it when the commits must keep their IDs (signed commits, or commits something else refers to by ID), or for history `commit_files` can't make, such as several commits or merges.

1. Make the bundle where the commits are. `git bundle create changes.bundle origin/main..my-branch` holds only the new commits; GitHub must already have the commits they build on. `git bundle create changes.bundle my-branch` holds the whole history.
2. Upload it to AgentPMT file storage and pass its `file_id`.

Required: `owner`, `repo`, `branch` (the GitHub branch to create or update), `file_id`. Optional: `bundle_ref`, the branch in the bundle to push (e.g. `my-branch`), when the bundle has more than one.

- A `branch` that doesn't exist is created at the bundle's commit.
- An existing `branch` only moves forward: the bundle must build on its latest commit. If it doesn't, nothing changes and the error says so. Rebase onto the branch and make the bundle again, or push to a new branch.
- GitHub's limits apply: 2 GB per push and 100 MB per file. So do branch protection and the repository's push rules, and GitHub refuses commits that change `.github/workflows/`. GitHub's own reason for a refusal (such as GH001 for large files or GH013 for rule violations) is in the error.

```json
{"action": "push_bundle", "owner": "acme", "repo": "web", "branch": "feature/import", "file_id": "<file_id of changes.bundle>"}
```

Returns `commit_sha` (the bundle's own commit), `commit_url`, `created_branch`, and `previous_sha`. If the branch is already at that commit, nothing is pushed and `pushed` is false.

##### `create_pull_request` (Contribute)
Required: `owner`, `repo`, `title`, `head` (branch, or `user:branch` from a fork). Optional: `base` (defaults to the default branch), `body`, `draft`, `maintainer_can_modify`.

```json
{"action": "create_pull_request", "owner": "acme", "repo": "web", "title": "Fix blank login page", "head": "fix/login-blank", "body": "Fixes #41"}
```

##### `update_pull_request` (Contribute; Full write to change state)
Required: `owner`, `repo`, `number`, and at least one of `title`, `body`, `base`, `state` (`open`/`closed`), `maintainer_can_modify`.

```json
{"action": "update_pull_request", "owner": "acme", "repo": "web", "number": 42, "body": "Updated description"}
```

##### `request_reviewers` (Contribute)
Required: `owner`, `repo`, `number`, and `reviewers` or `team_reviewers`.

```json
{"action": "request_reviewers", "owner": "acme", "repo": "web", "number": 42, "reviewers": ["octocat"]}
```

##### `update_issue` (Full write)
Required: `owner`, `repo`, `number`, and at least one of `title`, `body`, `state` (`open`/`closed`), `state_reason` (`completed`, `not_planned`, `reopened`), `labels`, `assignees`.

```json
{"action": "update_issue", "owner": "acme", "repo": "web", "number": 41, "state": "closed", "state_reason": "completed"}
```

##### `merge_pull_request` (Full write)
Required: `owner`, `repo`, `number`. Optional: `merge_method` (`merge`, `squash`, `rebase`), `commit_title`, `commit_message`, `expected_head_sha` (merge only if the head is still this commit).

```json
{"action": "merge_pull_request", "owner": "acme", "repo": "web", "number": 42, "merge_method": "squash"}
```

##### `delete_branch` (Full write)
The default branch can't be deleted.

Required: `owner`, `repo`, `branch`.

```json
{"action": "delete_branch", "owner": "acme", "repo": "web", "branch": "fix/login-blank"}
```

#### Notes

- All actions require a connected GitHub account via the `github_token` software connection.
- Commits, pull requests, issues, and comments are made as the connected GitHub account. Branch protection rules on the repository still apply.
- Pagination metadata includes `page`, `per_page`, `next_page`, `prev_page`, `has_next_page`, and `has_prev_page` when applicable.
- `list_commits` uses GitHub's commit listing endpoint and applies the `since_hours` filter by converting it to a GitHub `since` timestamp.
- `get_file` and `get_readme` return UTF-8 decoded text content for files up to 1 MB.
- `download_to_storage` downloads raw bytes (any file type) up to 100 MB and verifies integrity via git SHA1 before uploading to file storage.
- `get_download_link` returns GitHub's own download link for a repository or a file; repositories are never copied to file storage.
- Every action accepts `timeout_seconds` (5-120, default 30) for each GitHub call it makes.

## When To Use
- Use this skill for `GitHub Repo Manager` on AgentPMT.
- Use it when an agent needs this specific tool's behavior, schema, inputs, outputs, and invocation shape.
- Search and activation keywords: github repo manager, github repo browser read only, browse your private github repositories from a chat agent, explore any public repository's folder structure and source files, read readme files and documentation from any repo, search for code patterns across your repositories or any public project, add comment, owner.
- Supported action names: `add_comment`, `commit_files`, `create_branch`, `create_issue`, `create_pull_request`, `delete_branch`, `download_to_storage`, `get_access`, `get_commit`, `get_download_link`, `get_file`, `get_pull_request`, `get_readme`, `get_repo`, `list_branches`, `list_commits`, `list_directory`, `list_my_repos`, `list_org_repos`, `list_pull_requests`, `merge_pull_request`, `push_bundle`, `request`, `request_reviewers`, `search_code`, `search_repositories`, `update_issue`, `update_pull_request`.

## Use Cases
- Browse your private GitHub repositories from a chat agent
- Explore any public repository's folder structure and source files
- Read README files and documentation from any repo
- Search for code patterns across your repositories or any public project
- Review recent commit history and see what changed in each commit
- Commit a fix to a new branch and open a pull request
- Review a pull request's changed files and diffs
- Open issues from alerts or bug reports
- Comment on issues and pull requests
- Request reviewers on a pull request
- Merge approved pull requests
- Check releases and workflow runs
- List branches and compare code across different branches
- Audit dependencies by reading package.json or requirements.txt files
- Gather code context for debugging without leaving your workflow
- Onboard to unfamiliar codebases by exploring structure and reading key files

## Related Product Skills
- File Management: ../file-management (ClawHub: `file-management`, page: https://clawhub.ai/agentpmt/file-management; skills.sh: `npx skills add AgentPMT/agent-skills --skill file-management`)

## Categories And Industries
No categories or industry tags are published for this tool.

## Actions And Schema
Complete generated action schema: `./schema.md`.
Supported action count: `28`.
x402 availability: not enabled for this product.

- `add_comment` (action slug: `add-comment`): Comment on an issue or pull request. Needs Contribute. Price: `5` credits. Parameters: `body`, `number`, `owner`, `repo`.
- `commit_files` (action slug: `commit-files`): Write or delete files in one commit, within GitHub's limits: 100 MB per file and 2 GB in total. Send files bigger than a few MB as file_id, since inline content counts toward the 32 MB request limit. Creates the branch if it doesn't exist. Needs Contribute; committing to the default branch or a protected branch needs Full write. Price: `5` credits. Parameters: `base_branch`, `branch`, `files`, `message`, `owner`, `repo`, `timeout_seconds`.
- `create_branch` (action slug: `create-branch`): Create a branch from a branch, tag, or SHA. Needs Contribute. Price: `5` credits. Parameters: `branch`, `from_ref`, `owner`, `repo`.
- `create_issue` (action slug: `create-issue`): Open an issue. Needs Contribute. Price: `5` credits. Parameters: `assignees`, `body`, `labels`, `owner`, `repo`, `title`.
- `create_pull_request` (action slug: `create-pull-request`): Open a pull request. Needs Contribute. Price: `5` credits. Parameters: `base`, `body`, `draft`, `head`, `maintainer_can_modify`, `owner`, `repo`, `title`.
- `delete_branch` (action slug: `delete-branch`): Delete a branch other than the default branch. Needs Full write. Price: `5` credits. Parameters: `branch`, `owner`, `repo`.
- `download_to_storage` (action slug: `download-to-storage`): Download a single file from a GitHub repository and save it to file storage with SHA1 integrity verification. Returns a file_id and signed_url. Supports files up to 100 MB including binary files. Price: `5` credits. Parameters: `owner`, `path`, `ref`, `repo`, `timeout_seconds`.
- `get_access` (action slug: `get-access`): Show this agent's GitHub permission level (Read only, Contribute, or Full write), allowed repositories, and the actions it may use. Call this first. Price: `0` credits. Parameters: none.
- `get_commit` (action slug: `get-commit`): Fetch a specific commit by SHA, including changed files and commit stats. Price: `5` credits. Parameters: `commit_sha`, `owner`, `repo`, `timeout_seconds`.
- `get_download_link` (action slug: `get-download-link`): Download a repository (or one file) straight from GitHub: returns GitHub's own direct download link, and nothing is copied to file storage. Without path: the whole repository as tar.gz or zip, any size. With path: one file. The link works without credentials; a private repository's link expires in 5 minutes and a file link is meant to be used once, so fetch it right away (for example with code execution). Price: `5` credits. Parameters: `archive_format`, `owner`, `path`, `ref`, `repo`, `timeout_seconds`.
- `get_file` (action slug: `get-file`): Read a text file from a repository at a branch, tag, or commit. Binary and oversized files are rejected. Price: `5` credits. Parameters: `owner`, `path`, `ref`, `repo`, `timeout_seconds`.
- `get_pull_request` (action slug: `get-pull-request`): Pull request details, review state, and changed files (optionally with diffs). Price: `5` credits. Parameters: `include_files`, `include_patch`, `number`, `owner`, `repo`.
- `get_readme` (action slug: `get-readme`): Fetch the repository README content and metadata. Price: `5` credits. Parameters: `owner`, `ref`, `repo`, `timeout_seconds`.
- `get_repo` (action slug: `get-repo`): Fetch repository metadata, default branch, permissions, URLs, and whether this agent can write to it. Price: `5` credits. Parameters: `owner`, `repo`, `timeout_seconds`.
- `list_branches` (action slug: `list-branches`): List repository branches with pagination. Price: `5` credits. Parameters: `owner`, `page`, `per_page`, `protected_only`, `repo`, `timeout_seconds`.
- `list_commits` (action slug: `list-commits`): List commits for a repository, optionally scoped to a branch and filtered to the last N hours. Results are returned newest first. Price: `5` credits. Parameters: `owner`, `page`, `path`, `per_page`, `ref`, `repo`, `since_hours`, `timeout_seconds`.
- `list_directory` (action slug: `list-directory`): List the contents of a repository directory at a branch, tag, or commit. Price: `5` credits. Parameters: `owner`, `path`, `ref`, `repo`, `timeout_seconds`.
- `list_my_repos` (action slug: `list-my-repos`): List repositories the connected GitHub account can access, with pagination and sorting. Each repository shows whether this agent can write to it. Price: `5` credits. Parameters: `affiliation`, `direction`, `page`, `per_page`, `sort`, `timeout_seconds`, `visibility`.
- `list_org_repos` (action slug: `list-org-repos`): List repositories for an organization the connected account can access. Each repository shows whether this agent can write to it. Price: `5` credits. Parameters: `direction`, `org`, `page`, `per_page`, `sort`, `timeout_seconds`, `type_filter`.
- `list_pull_requests` (action slug: `list-pull-requests`): List pull requests, newest first. Price: `5` credits. Parameters: `base`, `head`, `owner`, `page`, `per_page`, `repo`, `state`.
- `merge_pull_request` (action slug: `merge-pull-request`): Merge a pull request. Needs Full write. Price: `5` credits. Parameters: `commit_message`, `commit_title`, `expected_head_sha`, `merge_method`, `number`, `owner`, `repo`.
- `push_bundle` (action slug: `push-bundle`): Push commits you made yourself, with their exact commit IDs, from a git bundle in file storage (git bundle create changes.bundle origin/main..my-branch). Creates branch at the bundle's commit, or moves an existing branch forward; never drops commits. GitHub's limits apply: 2 GB per push, 100 MB per file. Needs Contribute; pushing to the default branch or a protected branch needs Full write. Price: `5` credits. Parameters: `branch`, `bundle_ref`, `file_id`, `owner`, `repo`.
- `request` (action slug: `request`): Read any other GitHub REST endpoint under /repos/{owner}/{repo} with GET, such as releases, workflow runs, or check runs. Webhooks, deploy keys, secrets, variables, and secret scanning alerts can't be read. Responses over 2 MB are refused. Price: `5` credits. Parameters: `api_path`, `query_params`.
- `request_reviewers` (action slug: `request-reviewers`): Request reviews on a pull request. Needs Contribute. Price: `5` credits. Parameters: `number`, `owner`, `repo`, `reviewers`, `team_reviewers`.
- `search_code` (action slug: `search-code`): Search code visible to the connected account, optionally scoped to a specific repository. Price: `5` credits. Parameters: `order`, `owner`, `page`, `per_page`, `query`, `repo`, `sort`, `timeout_seconds`.
- `search_repositories` (action slug: `search-repositories`): Search repositories visible to the connected account. Each repository shows whether this agent can write to it. Price: `5` credits. Parameters: `order`, `page`, `per_page`, `query`, `sort`, `timeout_seconds`.
- `update_issue` (action slug: `update-issue`): Edit, close, or reopen an issue. Needs Full write. Price: `5` credits. Parameters: `assignees`, `body`, `labels`, `number`, `owner`, `repo`, `state`, `state_reason`, plus 1 more.
- `update_pull_request` (action slug: `update-pull-request`): Edit a pull request's title, body, or base. Needs Contribute; closing or reopening (state) needs Full write. Price: `5` credits. Parameters: `base`, `body`, `maintainer_can_modify`, `number`, `owner`, `repo`, `state`, `title`.

## Live Schema And Examples
Use the compact schema above for ordinary calls. Before a new production integration, or whenever parameters, enum values, nested objects, outputs, or examples are unclear, fetch live details first.

- Exact schema: call `agentpmt-tool-search-and-execution` with `action: "get_schema"`, and `tool_id: "github-repo-browser-read-only"`.
- Detailed examples: call `agentpmt-tool-search-and-execution` with `action: "get_instructions"` and `tool_id: "github-repo-browser-read-only"`, or call this product with `action: "get_instructions"` when the product tool is already selected.
- Treat returned live schema and instructions as more specific than this generated summary.

MCP schema lookup through the main AgentPMT MCP server:

```json
{
  "method": "tools/call",
  "params": {
    "name": "AgentPMT-Tool-Search-and-Execution",
    "arguments": {
      "action": "get_schema",
      "tool_id": "github-repo-browser-read-only"
    }
  }
}
```

For live examples, keep the same MCP tool and use these arguments:

```json
{
  "action": "get_instructions",
  "tool_id": "github-repo-browser-read-only"
}
```

Authenticated AgentPMT REST schema lookup body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_schema",
    "tool_id": "github-repo-browser-read-only"
  }
}
```

Authenticated AgentPMT REST live examples body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_instructions",
    "tool_id": "github-repo-browser-read-only"
  }
}
```

## Call This Tool
Product slug: `github-repo-browser-read-only`

Marketplace page: https://www.agentpmt.com/marketplace/github-repo-browser-read-only

- AgentPMT account route: first use `../agentpmt-account-mcp-rest-api-setup` to connect the main MCP server or REST API for an Agent Group where this tool is enabled.
- x402 route: not enabled for this product.
- AgentPMT overview: use `../what-is-agentpmt` for marketplace, Agent Group, workflow, MCP, REST, and payment concepts.

If those setup skills are not installed beside this product skill, use the downloads below.

Core AgentPMT setup skills:
- What AgentPMT is: ../what-is-agentpmt
  - ClawHub page: https://clawhub.ai/agentpmt/what-is-agentpmt
  - OpenClaw install: `openclaw skills install what-is-agentpmt`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup
  - ClawHub page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup
  - OpenClaw install: `openclaw skills install agentpmt-account-mcp-rest-api-setup`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`

skills.sh install script:

```bash
npx skills add AgentPMT/agent-skills --skill what-is-agentpmt
npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup
```

MCP call shape after the main AgentPMT MCP server is connected:

```json
{
  "method": "tools/call",
  "params": {
    "name": "GitHub-Repo-Manager",
    "arguments": {
      "action": "add_comment",
      "body": "example body",
      "number": 1,
      "owner": "example owner",
      "repo": "example repo"
    }
  }
}
```

Use the exact tool name returned by `tools/list`; the name above is the expected readable form.

Authenticated AgentPMT REST call body:

```json
{
  "name": "github-repo-browser-read-only",
  "parameters": {
    "action": "add_comment",
    "body": "example body",
    "number": 1,
    "owner": "example owner",
    "repo": "example repo"
  }
}
```

Use the setup skill for the account connection details before making REST calls.

## Response Handling
- Treat the returned JSON as the source of truth for this tool call.
- If the response includes warnings or correction targets, apply them before retrying.
- If the response includes a `passed` or success-style boolean, use it as the workflow gate.
- If validation fails or the response shape is unclear, call `get_schema` or `get_instructions` before retrying.
- If `add_comment` fails, preserve the request parameters and retry only after fixing schema, auth, or payment errors.

## Security
- Do not place account secrets, wallet private keys, mnemonics, signatures, or payment headers in prompts or logs.
- Keep tool inputs scoped to the minimum content needed for the task.
- Use the setup skills for credential handling; this product skill only defines product-specific behavior.

## AgentPMT Reference
- What AgentPMT is: ../what-is-agentpmt (ClawHub: `what-is-agentpmt`, page: https://clawhub.ai/agentpmt/what-is-agentpmt; skills.sh: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`)
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup (ClawHub: `agentpmt-account-mcp-rest-api-setup`, page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup; skills.sh: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`)
- Marketplace product: https://www.agentpmt.com/marketplace/github-repo-browser-read-only
- AgentPMT main MCP server: https://api.agentpmt.com/mcp/
- AgentPMT REST invoke endpoint: https://api.agentpmt.com/products/purchase
