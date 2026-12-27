# GitHub Repo Manager Schema

This generated reference belongs to the adjacent `SKILL.md`. Use it for exact action names, action slugs, parameter summaries, sample parameters, and generated JSON parameter schemas.

Product slug: `github-repo-browser-read-only`

x402 availability: not enabled for this product.

## `add_comment`

Action slug: `add-comment`

Price: `5` credits

Comment on an issue or pull request. Needs Contribute.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `body` | `string` | yes | Comment in Markdown. |
| `number` | `integer` | yes | Issue or pull request number. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |

Sample parameters:

```json
{
  "body": "example body",
  "number": 1,
  "owner": "example owner",
  "repo": "example repo"
}
```

Generated JSON parameter schema:

```json
{
  "body": {
    "description": "Comment in Markdown.",
    "required": true,
    "type": "string"
  },
  "number": {
    "description": "Issue or pull request number.",
    "minimum": 1,
    "required": true,
    "type": "integer"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  }
}
```

## `commit_files`

Action slug: `commit-files`

Price: `5` credits

Write or delete files in one commit, within GitHub's limits: 100 MB per file and 2 GB in total. Send files bigger than a few MB as file_id, since inline content counts toward the 32 MB request limit. Creates the branch if it doesn't exist. Needs Contribute; committing to the default branch or a protected branch needs Full write.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `base_branch` | `string` | no | Branch to start from when branch doesn't exist. Defaults to the default branch. |
| `branch` | `string` | yes | Branch to commit to. Created from base_branch if missing. |
| `files` | `array` | yes | File changes. Each needs path and exactly one of content, content_base64, file_id, or delete: true. |
| `message` | `string` | yes | Commit message. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds (5-120). |

Sample parameters:

```json
{
  "base_branch": "example base branch",
  "branch": "example branch",
  "files": [
    {
      "content": "Draft marketing copy to check for banned phrases.",
      "content_base64": "Draft marketing copy to check for banned phrases.",
      "delete": true,
      "executable": true,
      "file_id": "example file id",
      "path": "example path"
    }
  ],
  "message": "example message",
  "owner": "example owner",
  "repo": "example repo",
  "timeout_seconds": 30
}
```

Generated JSON parameter schema:

```json
{
  "base_branch": {
    "description": "Branch to start from when branch doesn't exist. Defaults to the default branch.",
    "required": false,
    "type": "string"
  },
  "branch": {
    "description": "Branch to commit to. Created from base_branch if missing.",
    "required": true,
    "type": "string"
  },
  "files": {
    "description": "File changes. Each needs path and exactly one of content, content_base64, file_id, or delete: true.",
    "items": {
      "properties": {
        "content": {
          "description": "New file content as UTF-8 text.",
          "required": false,
          "type": "string"
        },
        "content_base64": {
          "description": "New file content as base64, for binary files.",
          "required": false,
          "type": "string"
        },
        "delete": {
          "description": "Delete this file instead of writing it.",
          "required": false,
          "type": "boolean"
        },
        "executable": {
          "description": "true makes the file executable (mode 100755), false makes it a regular file. Leave it out to keep an existing file's mode.",
          "required": false,
          "type": "boolean"
        },
        "file_id": {
          "description": "AgentPMT file storage file_id to commit.",
          "required": false,
          "type": "string"
        },
        "path": {
          "description": "Repository-relative file path, e.g. src/app.py.",
          "required": true,
          "type": "string"
        }
      },
      "type": "object"
    },
    "required": true,
    "type": "array"
  },
  "message": {
    "description": "Commit message.",
    "required": true,
    "type": "string"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "timeout_seconds": {
    "default": 30,
    "description": "HTTP timeout in seconds (5-120).",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `create_branch`

Action slug: `create-branch`

Price: `5` credits

Create a branch from a branch, tag, or SHA. Needs Contribute.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `branch` | `string` | yes | New branch name, e.g. fix/login-blank. |
| `from_ref` | `string` | no | Branch, tag, or SHA to start from. Defaults to the default branch. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |

Sample parameters:

```json
{
  "branch": "example branch",
  "from_ref": "example from ref",
  "owner": "example owner",
  "repo": "example repo"
}
```

Generated JSON parameter schema:

```json
{
  "branch": {
    "description": "New branch name, e.g. fix/login-blank.",
    "required": true,
    "type": "string"
  },
  "from_ref": {
    "description": "Branch, tag, or SHA to start from. Defaults to the default branch.",
    "required": false,
    "type": "string"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  }
}
```

## `create_issue`

Action slug: `create-issue`

Price: `5` credits

Open an issue. Needs Contribute.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `assignees` | `array` | no | Usernames to assign. |
| `body` | `string` | no | Issue body in Markdown. |
| `labels` | `array` | no | Label names. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |
| `title` | `string` | yes | Issue title. |

Sample parameters:

```json
{
  "assignees": [
    "example assignee"
  ],
  "body": "example body",
  "labels": [
    "example label"
  ],
  "owner": "example owner",
  "repo": "example repo",
  "title": "example title"
}
```

Generated JSON parameter schema:

```json
{
  "assignees": {
    "description": "Usernames to assign.",
    "items": {
      "type": "string"
    },
    "required": false,
    "type": "array"
  },
  "body": {
    "description": "Issue body in Markdown.",
    "required": false,
    "type": "string"
  },
  "labels": {
    "description": "Label names.",
    "items": {
      "type": "string"
    },
    "required": false,
    "type": "array"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "title": {
    "description": "Issue title.",
    "required": true,
    "type": "string"
  }
}
```

## `create_pull_request`

Action slug: `create-pull-request`

Price: `5` credits

Open a pull request. Needs Contribute.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `base` | `string` | no | Target branch. Defaults to the default branch. |
| `body` | `string` | no | Description in Markdown. |
| `draft` | `boolean` | no | Open as a draft. |
| `head` | `string` | yes | Source branch, or user:branch for a fork. |
| `maintainer_can_modify` | `boolean` | no | Let maintainers push to the head branch. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |
| `title` | `string` | yes | Pull request title. |

Sample parameters:

```json
{
  "base": "example base",
  "body": "example body",
  "draft": true,
  "head": "example head",
  "maintainer_can_modify": true,
  "owner": "example owner",
  "repo": "example repo",
  "title": "example title"
}
```

Generated JSON parameter schema:

```json
{
  "base": {
    "description": "Target branch. Defaults to the default branch.",
    "required": false,
    "type": "string"
  },
  "body": {
    "description": "Description in Markdown.",
    "required": false,
    "type": "string"
  },
  "draft": {
    "description": "Open as a draft.",
    "required": false,
    "type": "boolean"
  },
  "head": {
    "description": "Source branch, or user:branch for a fork.",
    "required": true,
    "type": "string"
  },
  "maintainer_can_modify": {
    "description": "Let maintainers push to the head branch.",
    "required": false,
    "type": "boolean"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "title": {
    "description": "Pull request title.",
    "required": true,
    "type": "string"
  }
}
```

## `delete_branch`

Action slug: `delete-branch`

Price: `5` credits

Delete a branch other than the default branch. Needs Full write.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `branch` | `string` | yes | Branch to delete. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |

Sample parameters:

```json
{
  "branch": "example branch",
  "owner": "example owner",
  "repo": "example repo"
}
```

Generated JSON parameter schema:

```json
{
  "branch": {
    "description": "Branch to delete.",
    "required": true,
    "type": "string"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  }
}
```

## `download_to_storage`

Action slug: `download-to-storage`

Price: `5` credits

Download a single file from a GitHub repository and save it to file storage with SHA1 integrity verification. Returns a file_id and signed_url. Supports files up to 100 MB including binary files.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `owner` | `string` | yes | Repository owner. |
| `path` | `string` | yes | File path to download. |
| `ref` | `string` | no | Branch, tag, or commit SHA. Defaults to repository default branch. |
| `repo` | `string` | yes | Repository name. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "owner": "example owner",
  "path": "example path",
  "ref": "example ref",
  "repo": "example repo",
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "owner": {
    "description": "Repository owner.",
    "required": true,
    "type": "string"
  },
  "path": {
    "description": "File path to download.",
    "required": true,
    "type": "string"
  },
  "ref": {
    "description": "Branch, tag, or commit SHA. Defaults to repository default branch.",
    "required": false,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `get_access`

Action slug: `get-access`

Price: `0` credits

Show this agent's GitHub permission level (Read only, Contribute, or Full write), allowed repositories, and the actions it may use. Call this first.

Parameters:

This action does not require parameters.

Sample parameters:

```json
{}
```

Generated JSON parameter schema:

```json
{}
```

## `get_commit`

Action slug: `get-commit`

Price: `5` credits

Fetch a specific commit by SHA, including changed files and commit stats.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `commit_sha` | `string` | yes | Commit SHA to fetch. |
| `owner` | `string` | yes | Repository owner. |
| `repo` | `string` | yes | Repository name. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "commit_sha": "example commit sha",
  "owner": "example owner",
  "repo": "example repo",
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "commit_sha": {
    "description": "Commit SHA to fetch.",
    "required": true,
    "type": "string"
  },
  "owner": {
    "description": "Repository owner.",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `get_download_link`

Action slug: `get-download-link`

Price: `5` credits

Download a repository (or one file) straight from GitHub: returns GitHub's own direct download link, and nothing is copied to file storage. Without path: the whole repository as tar.gz or zip, any size. With path: one file. The link works without credentials; a private repository's link expires in 5 minutes and a file link is meant to be used once, so fetch it right away (for example with code execution).

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `archive_format` | `string` | no | Archive format for a whole-repository link. Default tar.gz. |
| `owner` | `string` | yes | Repository owner. |
| `path` | `string` | no | One file to link to. Leave it out for the whole repository. |
| `ref` | `string` | no | Branch, tag, or commit SHA. Defaults to repository default branch. |
| `repo` | `string` | yes | Repository name. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "archive_format": "tar.gz",
  "owner": "example owner",
  "path": "example path",
  "ref": "example ref",
  "repo": "example repo",
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "archive_format": {
    "description": "Archive format for a whole-repository link. Default tar.gz.",
    "enum": [
      "tar.gz",
      "zip"
    ],
    "required": false,
    "type": "string"
  },
  "owner": {
    "description": "Repository owner.",
    "required": true,
    "type": "string"
  },
  "path": {
    "description": "One file to link to. Leave it out for the whole repository.",
    "required": false,
    "type": "string"
  },
  "ref": {
    "description": "Branch, tag, or commit SHA. Defaults to repository default branch.",
    "required": false,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `get_file`

Action slug: `get-file`

Price: `5` credits

Read a text file from a repository at a branch, tag, or commit. Binary and oversized files are rejected.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `owner` | `string` | yes | Repository owner. |
| `path` | `string` | yes | File path to read. |
| `ref` | `string` | no | Branch, tag, or commit SHA. Defaults to repository default branch. |
| `repo` | `string` | yes | Repository name. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "owner": "example owner",
  "path": "example path",
  "ref": "example ref",
  "repo": "example repo",
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "owner": {
    "description": "Repository owner.",
    "required": true,
    "type": "string"
  },
  "path": {
    "description": "File path to read.",
    "required": true,
    "type": "string"
  },
  "ref": {
    "description": "Branch, tag, or commit SHA. Defaults to repository default branch.",
    "required": false,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `get_pull_request`

Action slug: `get-pull-request`

Price: `5` credits

Pull request details, review state, and changed files (optionally with diffs).

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `include_files` | `boolean` | no | Include the changed files (default true). |
| `include_patch` | `boolean` | no | Include each file's diff (default false; long diffs are cut). |
| `number` | `integer` | yes | Issue or pull request number. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |

Sample parameters:

```json
{
  "include_files": true,
  "include_patch": true,
  "number": 1,
  "owner": "example owner",
  "repo": "example repo"
}
```

Generated JSON parameter schema:

```json
{
  "include_files": {
    "description": "Include the changed files (default true).",
    "required": false,
    "type": "boolean"
  },
  "include_patch": {
    "description": "Include each file's diff (default false; long diffs are cut).",
    "required": false,
    "type": "boolean"
  },
  "number": {
    "description": "Issue or pull request number.",
    "minimum": 1,
    "required": true,
    "type": "integer"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  }
}
```

## `get_readme`

Action slug: `get-readme`

Price: `5` credits

Fetch the repository README content and metadata.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `owner` | `string` | yes | Repository owner. |
| `ref` | `string` | no | Branch, tag, or commit SHA. Defaults to repository default branch. |
| `repo` | `string` | yes | Repository name. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "owner": "example owner",
  "ref": "example ref",
  "repo": "example repo",
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "owner": {
    "description": "Repository owner.",
    "required": true,
    "type": "string"
  },
  "ref": {
    "description": "Branch, tag, or commit SHA. Defaults to repository default branch.",
    "required": false,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `get_repo`

Action slug: `get-repo`

Price: `5` credits

Fetch repository metadata, default branch, permissions, URLs, and whether this agent can write to it.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `owner` | `string` | yes | Repository owner. |
| `repo` | `string` | yes | Repository name. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "owner": "example owner",
  "repo": "example repo",
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "owner": {
    "description": "Repository owner.",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `list_branches`

Action slug: `list-branches`

Price: `5` credits

List repository branches with pagination.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `owner` | `string` | yes | Repository owner. |
| `page` | `integer` | no | Page number. |
| `per_page` | `integer` | no | Items per page. |
| `protected_only` | `boolean` | no | When true, list only protected branches. |
| `repo` | `string` | yes | Repository name. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "owner": "example owner",
  "page": 1,
  "per_page": 1,
  "protected_only": true,
  "repo": "example repo",
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "owner": {
    "description": "Repository owner.",
    "required": true,
    "type": "string"
  },
  "page": {
    "description": "Page number.",
    "maximum": 1000,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "per_page": {
    "description": "Items per page.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "protected_only": {
    "description": "When true, list only protected branches.",
    "required": false,
    "type": "boolean"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `list_commits`

Action slug: `list-commits`

Price: `5` credits

List commits for a repository, optionally scoped to a branch and filtered to the last N hours. Results are returned newest first.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `owner` | `string` | yes | Repository owner. |
| `page` | `integer` | no | Page number. |
| `path` | `string` | no | Optional file or directory path to filter commits. |
| `per_page` | `integer` | no | Items per page. |
| `ref` | `string` | no | Branch, tag, or commit SHA to scope the commit list. |
| `repo` | `string` | yes | Repository name. |
| `since_hours` | `integer` | no | Only include commits from the last N hours. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "owner": "example owner",
  "page": 1,
  "path": "example path",
  "per_page": 1,
  "ref": "example ref",
  "repo": "example repo",
  "since_hours": 1,
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "owner": {
    "description": "Repository owner.",
    "required": true,
    "type": "string"
  },
  "page": {
    "description": "Page number.",
    "maximum": 1000,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "path": {
    "description": "Optional file or directory path to filter commits.",
    "required": false,
    "type": "string"
  },
  "per_page": {
    "description": "Items per page.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "ref": {
    "description": "Branch, tag, or commit SHA to scope the commit list.",
    "required": false,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "since_hours": {
    "description": "Only include commits from the last N hours.",
    "maximum": 720,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `list_directory`

Action slug: `list-directory`

Price: `5` credits

List the contents of a repository directory at a branch, tag, or commit.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `owner` | `string` | yes | Repository owner. |
| `path` | `string` | no | Directory path. Omit or use empty string for repository root. |
| `ref` | `string` | no | Branch, tag, or commit SHA. Defaults to repository default branch. |
| `repo` | `string` | yes | Repository name. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "owner": "example owner",
  "path": "example path",
  "ref": "example ref",
  "repo": "example repo",
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "owner": {
    "description": "Repository owner.",
    "required": true,
    "type": "string"
  },
  "path": {
    "description": "Directory path. Omit or use empty string for repository root.",
    "required": false,
    "type": "string"
  },
  "ref": {
    "description": "Branch, tag, or commit SHA. Defaults to repository default branch.",
    "required": false,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `list_my_repos`

Action slug: `list-my-repos`

Price: `5` credits

List repositories the connected GitHub account can access, with pagination and sorting. Each repository shows whether this agent can write to it.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `affiliation` | `string` | no | Comma-separated affiliation filter such as owner,collaborator,organization_member. |
| `direction` | `string` | no | Sort direction. |
| `page` | `integer` | no | Page number. |
| `per_page` | `integer` | no | Items per page. |
| `sort` | `string` | no | Sort field. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |
| `visibility` | `string` | no | Repository visibility filter. |

Sample parameters:

```json
{
  "affiliation": "example affiliation",
  "direction": "asc",
  "page": 1,
  "per_page": 1,
  "sort": "created",
  "timeout_seconds": 5,
  "visibility": "all"
}
```

Generated JSON parameter schema:

```json
{
  "affiliation": {
    "description": "Comma-separated affiliation filter such as owner,collaborator,organization_member.",
    "required": false,
    "type": "string"
  },
  "direction": {
    "description": "Sort direction.",
    "enum": [
      "asc",
      "desc"
    ],
    "required": false,
    "type": "string"
  },
  "page": {
    "description": "Page number.",
    "maximum": 1000,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "per_page": {
    "description": "Items per page.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "sort": {
    "description": "Sort field.",
    "enum": [
      "created",
      "updated",
      "pushed",
      "full_name"
    ],
    "required": false,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  },
  "visibility": {
    "description": "Repository visibility filter.",
    "enum": [
      "all",
      "public",
      "private"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `list_org_repos`

Action slug: `list-org-repos`

Price: `5` credits

List repositories for an organization the connected account can access. Each repository shows whether this agent can write to it.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `direction` | `string` | no | Sort direction. |
| `org` | `string` | yes | Organization login. |
| `page` | `integer` | no | Page number. |
| `per_page` | `integer` | no | Items per page. |
| `sort` | `string` | no | Sort field. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |
| `type_filter` | `string` | no | Repository type filter. |

Sample parameters:

```json
{
  "direction": "asc",
  "org": "example org",
  "page": 1,
  "per_page": 1,
  "sort": "created",
  "timeout_seconds": 5,
  "type_filter": "all"
}
```

Generated JSON parameter schema:

```json
{
  "direction": {
    "description": "Sort direction.",
    "enum": [
      "asc",
      "desc"
    ],
    "required": false,
    "type": "string"
  },
  "org": {
    "description": "Organization login.",
    "required": true,
    "type": "string"
  },
  "page": {
    "description": "Page number.",
    "maximum": 1000,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "per_page": {
    "description": "Items per page.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "sort": {
    "description": "Sort field.",
    "enum": [
      "created",
      "updated",
      "pushed",
      "full_name"
    ],
    "required": false,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  },
  "type_filter": {
    "description": "Repository type filter.",
    "enum": [
      "all",
      "public",
      "private",
      "forks",
      "sources",
      "member"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `list_pull_requests`

Action slug: `list-pull-requests`

Price: `5` credits

List pull requests, newest first.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `base` | `string` | no | Only pull requests into this branch. |
| `head` | `string` | no | Only pull requests from this branch, as user:branch. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `page` | `integer` | no | Page number. |
| `per_page` | `integer` | no | Items per page (1-100). |
| `repo` | `string` | yes | Repository name. |
| `state` | `string` | no | open (default), closed, or all. |

Sample parameters:

```json
{
  "base": "example base",
  "head": "example head",
  "owner": "example owner",
  "page": 1,
  "per_page": 30,
  "repo": "example repo",
  "state": "open"
}
```

Generated JSON parameter schema:

```json
{
  "base": {
    "description": "Only pull requests into this branch.",
    "required": false,
    "type": "string"
  },
  "head": {
    "description": "Only pull requests from this branch, as user:branch.",
    "required": false,
    "type": "string"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "page": {
    "default": 1,
    "description": "Page number.",
    "maximum": 1000,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "per_page": {
    "default": 30,
    "description": "Items per page (1-100).",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "state": {
    "description": "open (default), closed, or all.",
    "enum": [
      "open",
      "closed",
      "all"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `merge_pull_request`

Action slug: `merge-pull-request`

Price: `5` credits

Merge a pull request. Needs Full write.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `commit_message` | `string` | no | Merge commit message. |
| `commit_title` | `string` | no | Merge commit title. |
| `expected_head_sha` | `string` | no | Merge only if the pull request head is still this SHA. |
| `merge_method` | `string` | no | merge, squash, or rebase. |
| `number` | `integer` | yes | Issue or pull request number. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |

Sample parameters:

```json
{
  "commit_message": "example commit message",
  "commit_title": "example commit title",
  "expected_head_sha": "example expected head sha",
  "merge_method": "merge",
  "number": 1,
  "owner": "example owner",
  "repo": "example repo"
}
```

Generated JSON parameter schema:

```json
{
  "commit_message": {
    "description": "Merge commit message.",
    "required": false,
    "type": "string"
  },
  "commit_title": {
    "description": "Merge commit title.",
    "required": false,
    "type": "string"
  },
  "expected_head_sha": {
    "description": "Merge only if the pull request head is still this SHA.",
    "required": false,
    "type": "string"
  },
  "merge_method": {
    "description": "merge, squash, or rebase.",
    "enum": [
      "merge",
      "squash",
      "rebase"
    ],
    "required": false,
    "type": "string"
  },
  "number": {
    "description": "Issue or pull request number.",
    "minimum": 1,
    "required": true,
    "type": "integer"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  }
}
```

## `push_bundle`

Action slug: `push-bundle`

Price: `5` credits

Push commits you made yourself, with their exact commit IDs, from a git bundle in file storage (git bundle create changes.bundle origin/main..my-branch). Creates branch at the bundle's commit, or moves an existing branch forward; never drops commits. GitHub's limits apply: 2 GB per push, 100 MB per file. Needs Contribute; pushing to the default branch or a protected branch needs Full write.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `branch` | `string` | yes | GitHub branch to create or move forward. |
| `bundle_ref` | `string` | no | The branch in the bundle to push (e.g. my-branch), when the bundle has more than one. |
| `file_id` | `string` | yes | file_id of the git bundle in AgentPMT file storage. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |

Sample parameters:

```json
{
  "branch": "example branch",
  "bundle_ref": "example bundle ref",
  "file_id": "example file id",
  "owner": "example owner",
  "repo": "example repo"
}
```

Generated JSON parameter schema:

```json
{
  "branch": {
    "description": "GitHub branch to create or move forward.",
    "required": true,
    "type": "string"
  },
  "bundle_ref": {
    "description": "The branch in the bundle to push (e.g. my-branch), when the bundle has more than one.",
    "required": false,
    "type": "string"
  },
  "file_id": {
    "description": "file_id of the git bundle in AgentPMT file storage.",
    "required": true,
    "type": "string"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  }
}
```

## `request`

Action slug: `request`

Price: `5` credits

Read any other GitHub REST endpoint under /repos/{owner}/{repo} with GET, such as releases, workflow runs, or check runs. Webhooks, deploy keys, secrets, variables, and secret scanning alerts can't be read. Responses over 2 MB are refused.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `api_path` | `string` | yes | Path starting with /repos/{owner}/{repo}, e.g. /repos/acme/web/releases. No query string. |
| `query_params` | `object` | no | Query parameters (strings, numbers, booleans), e.g. {"per_page": 5}. |

Sample parameters:

```json
{
  "api_path": "example api path",
  "query_params": {}
}
```

Generated JSON parameter schema:

```json
{
  "api_path": {
    "description": "Path starting with /repos/{owner}/{repo}, e.g. /repos/acme/web/releases. No query string.",
    "required": true,
    "type": "string"
  },
  "query_params": {
    "description": "Query parameters (strings, numbers, booleans), e.g. {\"per_page\": 5}.",
    "properties": {},
    "required": false,
    "type": "object"
  }
}
```

## `request_reviewers`

Action slug: `request-reviewers`

Price: `5` credits

Request reviews on a pull request. Needs Contribute.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `number` | `integer` | yes | Issue or pull request number. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |
| `reviewers` | `array` | no | Usernames. |
| `team_reviewers` | `array` | no | Team slugs. |

Sample parameters:

```json
{
  "number": 1,
  "owner": "example owner",
  "repo": "example repo",
  "reviewers": [
    "example reviewer"
  ],
  "team_reviewers": [
    "example team reviewer"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "number": {
    "description": "Issue or pull request number.",
    "minimum": 1,
    "required": true,
    "type": "integer"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "reviewers": {
    "description": "Usernames.",
    "items": {
      "type": "string"
    },
    "required": false,
    "type": "array"
  },
  "team_reviewers": {
    "description": "Team slugs.",
    "items": {
      "type": "string"
    },
    "required": false,
    "type": "array"
  }
}
```

## `search_code`

Action slug: `search-code`

Price: `5` credits

Search code visible to the connected account, optionally scoped to a specific repository.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `order` | `string` | no | Search order. |
| `owner` | `string` | no | Optional repository owner to scope the search. |
| `page` | `integer` | no | Page number. |
| `per_page` | `integer` | no | Items per page. |
| `query` | `string` | yes | GitHub code search query. You can include qualifiers like language:python or path:src. |
| `repo` | `string` | no | Optional repository name to scope the search; requires owner when provided. |
| `sort` | `string` | no | Search sort field when supported. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "order": "asc",
  "owner": "example owner",
  "page": 1,
  "per_page": 1,
  "query": "example search query",
  "repo": "example repo",
  "sort": "indexed",
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "order": {
    "description": "Search order.",
    "enum": [
      "asc",
      "desc"
    ],
    "required": false,
    "type": "string"
  },
  "owner": {
    "description": "Optional repository owner to scope the search.",
    "required": false,
    "type": "string"
  },
  "page": {
    "description": "Page number.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "per_page": {
    "description": "Items per page.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "query": {
    "description": "GitHub code search query. You can include qualifiers like language:python or path:src.",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Optional repository name to scope the search; requires owner when provided.",
    "required": false,
    "type": "string"
  },
  "sort": {
    "description": "Search sort field when supported.",
    "enum": [
      "indexed"
    ],
    "required": false,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `search_repositories`

Action slug: `search-repositories`

Price: `5` credits

Search repositories visible to the connected account. Each repository shows whether this agent can write to it.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `order` | `string` | no | Search order. |
| `page` | `integer` | no | Page number. |
| `per_page` | `integer` | no | Items per page. |
| `query` | `string` | yes | GitHub repository search query. |
| `sort` | `string` | no | Search sort field. |
| `timeout_seconds` | `integer` | no | HTTP timeout in seconds. |

Sample parameters:

```json
{
  "order": "asc",
  "page": 1,
  "per_page": 1,
  "query": "example search query",
  "sort": "stars",
  "timeout_seconds": 5
}
```

Generated JSON parameter schema:

```json
{
  "order": {
    "description": "Search order.",
    "enum": [
      "asc",
      "desc"
    ],
    "required": false,
    "type": "string"
  },
  "page": {
    "description": "Page number.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "per_page": {
    "description": "Items per page.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "query": {
    "description": "GitHub repository search query.",
    "required": true,
    "type": "string"
  },
  "sort": {
    "description": "Search sort field.",
    "enum": [
      "stars",
      "forks",
      "help-wanted-issues",
      "updated"
    ],
    "required": false,
    "type": "string"
  },
  "timeout_seconds": {
    "description": "HTTP timeout in seconds.",
    "maximum": 120,
    "minimum": 5,
    "required": false,
    "type": "integer"
  }
}
```

## `update_issue`

Action slug: `update-issue`

Price: `5` credits

Edit, close, or reopen an issue. Needs Full write.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `assignees` | `array` | no | Replace the assignees with these. |
| `body` | `string` | no | New body. |
| `labels` | `array` | no | Replace the labels with these. |
| `number` | `integer` | yes | Issue or pull request number. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |
| `state` | `string` | no | open or closed. |
| `state_reason` | `string` | no | Why it is closed or reopened. |
| `title` | `string` | no | New title. |

Sample parameters:

```json
{
  "assignees": [
    "example assignee"
  ],
  "body": "example body",
  "labels": [
    "example label"
  ],
  "number": 1,
  "owner": "example owner",
  "repo": "example repo",
  "state": "open",
  "state_reason": "completed"
}
```

Generated JSON parameter schema:

```json
{
  "assignees": {
    "description": "Replace the assignees with these.",
    "items": {
      "type": "string"
    },
    "required": false,
    "type": "array"
  },
  "body": {
    "description": "New body.",
    "required": false,
    "type": "string"
  },
  "labels": {
    "description": "Replace the labels with these.",
    "items": {
      "type": "string"
    },
    "required": false,
    "type": "array"
  },
  "number": {
    "description": "Issue or pull request number.",
    "minimum": 1,
    "required": true,
    "type": "integer"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "state": {
    "description": "open or closed.",
    "enum": [
      "open",
      "closed"
    ],
    "required": false,
    "type": "string"
  },
  "state_reason": {
    "description": "Why it is closed or reopened.",
    "enum": [
      "completed",
      "not_planned",
      "reopened"
    ],
    "required": false,
    "type": "string"
  },
  "title": {
    "description": "New title.",
    "required": false,
    "type": "string"
  }
}
```

## `update_pull_request`

Action slug: `update-pull-request`

Price: `5` credits

Edit a pull request's title, body, or base. Needs Contribute; closing or reopening (state) needs Full write.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `base` | `string` | no | New target branch. |
| `body` | `string` | no | New description. |
| `maintainer_can_modify` | `boolean` | no | Let maintainers push to the head branch. |
| `number` | `integer` | yes | Issue or pull request number. |
| `owner` | `string` | yes | Repository owner (user or organization). |
| `repo` | `string` | yes | Repository name. |
| `state` | `string` | no | open or closed. Needs Full write. |
| `title` | `string` | no | New title. |

Sample parameters:

```json
{
  "base": "example base",
  "body": "example body",
  "maintainer_can_modify": true,
  "number": 1,
  "owner": "example owner",
  "repo": "example repo",
  "state": "open",
  "title": "example title"
}
```

Generated JSON parameter schema:

```json
{
  "base": {
    "description": "New target branch.",
    "required": false,
    "type": "string"
  },
  "body": {
    "description": "New description.",
    "required": false,
    "type": "string"
  },
  "maintainer_can_modify": {
    "description": "Let maintainers push to the head branch.",
    "required": false,
    "type": "boolean"
  },
  "number": {
    "description": "Issue or pull request number.",
    "minimum": 1,
    "required": true,
    "type": "integer"
  },
  "owner": {
    "description": "Repository owner (user or organization).",
    "required": true,
    "type": "string"
  },
  "repo": {
    "description": "Repository name.",
    "required": true,
    "type": "string"
  },
  "state": {
    "description": "open or closed. Needs Full write.",
    "enum": [
      "open",
      "closed"
    ],
    "required": false,
    "type": "string"
  },
  "title": {
    "description": "New title.",
    "required": false,
    "type": "string"
  }
}
```
