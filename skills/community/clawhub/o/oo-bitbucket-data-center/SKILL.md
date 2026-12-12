---
name: oo-bitbucket-data-center
description: "Bitbucket Data Center (atlassian.com). Use this skill for ANY Bitbucket Data Center request — reading, creating, updating, and deleting data. Whenever a task involves Bitbucket Data Center, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Bitbucket Data Center"
  author: "OOMOL"
  version: "1.0.0"
  services: ["bitbucket_data_center"]
  icon: "https://static.oomol.com/logo/third-party/bitbucket_data_center.svg"
---

# Bitbucket Data Center

Operate **Bitbucket Data Center** through your OOMOL-connected account. This skill calls the `bitbucket_data_center` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Bitbucket Data Center. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "bitbucket_data_center" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "bitbucket_data_center" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `add_insight_annotations` — Add findings to a Code Insights report, shown on changed lines in pull requests. Publish the report first. Bitbucket does not remove duplicates. [write]
- `check_pull_request_merge` — Check whether an open pull request can be merged, and which conflicts or merge checks block it.
- `compare_refs` — Compare two refs: list the commits or the changed files that are in one but not the other. Useful for release notes.
- `create_branch` — Create a branch. [write]
- `create_pull_request` — Open a pull request into a repository from one of its branches or from a fork. [write]
- `create_pull_request_comment` — Comment on a pull request, a file, or a line, or reply to a comment. Set severity to BLOCKER to create a task. [write]
- `decline_pull_request` — Decline a pull request, closing it without merging. [destructive]
- `get_build_summary` — Count a commit's successful, failed, in-progress, cancelled, and unknown builds.
- `get_commit` — Get a commit by its ID.
- `get_file_content` — Read one file from a repository, up to 1 MiB.
- `get_pull_request` — Get a pull request, including the version and latest commit that updating, approving, and merging need.
- `get_pull_request_diff` — Get a pull request's diff as text, up to 1 MiB. For a larger pull request, pass path to read one file at a time.
- `get_repository` — Get a repository.
- `list_branches` — List or search the branches in a repository.
- `list_commits` — List commits in a repository, optionally between two refs or for one path.
- `list_files` — List file paths under a directory, including all its subdirectories.
- `list_my_pull_requests` — List pull requests across all repositories that the connected account wrote, reviews, or takes part in.
- `list_projects` — List the Bitbucket projects the connected account can view.
- `list_pull_request_activities` — List everything that happened on a pull request: comments, tasks, reviews, new commits, and merges.
- `list_pull_request_changes` — List the files changed in a pull request. Bitbucket returns one page only.
- `list_pull_request_jira_issues` — List the Jira issues mentioned in a pull request's commits.
- `list_pull_requests` — List pull requests into or out of a repository.
- `merge_pull_request` — Merge a pull request. Atlassian documents that HTTP access tokens cannot merge, so this may need a connection that uses a username and password. [destructive]
- `publish_insight_report` — Publish a Code Insights report on a commit, such as a security scan or coverage result, so it shows on its pull requests. Replaces an earlier report with the same key. [write]
- `search_repositories` — Search repositories across all projects by name, project, permission, visibility, or archive state.
- `search_users` — Find users by username, name, or email address. Give a repository to return only users who can read it, such as possible reviewers.
- `set_build_status` — Report a build result on a commit, so it shows on the commit and its pull requests. [write]
- `set_pull_request_review_status` — Approve a pull request, request changes, or withdraw a review as the connected account. The pull request's author cannot do this. [write]
- `update_pull_request` — Change a pull request's title, description, reviewers, target branch, or draft state. [write]
- `update_pull_request_comment` — Edit a pull request comment, resolve or reopen a task, or turn a comment into a task and back. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Bitbucket Data Center state — confirm the exact payload and effect with the user before running.**
- **Actions tagged `[destructive]` remove or overwrite data — always confirm the target and get explicit approval first.**

## First-time setup

These are **one-time** steps — do not repeat them on every call. Run a step only when a command fails for the matching reason.

- **`oo: command not found`** — install the oo CLI (other platforms: <https://cli.oomol.com/install-guide.md>):

  ```bash
  curl -fsSL https://cli.oomol.com/install.sh | bash    # macOS / Linux
  ```

  ```powershell
  irm https://cli.oomol.com/install.ps1 | iex           # Windows PowerShell
  ```

- **Not signed in / authentication error** — sign in to your OOMOL account once:

  ```bash
  oo auth login
  ```

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Bitbucket Data Center is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/bitbucket_data_center
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Bitbucket Data Center homepage: https://www.atlassian.com/software/bitbucket/enterprise
- API documentation: https://developer.atlassian.com/server/bitbucket/rest/v1005/intro/
