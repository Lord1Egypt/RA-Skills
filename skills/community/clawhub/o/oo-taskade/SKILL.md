---
name: oo-taskade
description: "Taskade (taskade.com). Use this skill for ANY Taskade request — reading, creating, and updating data. Whenever a task involves Taskade, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Taskade"
  author: "OOMOL"
  version: "1.0.0"
  services: ["taskade"]
  icon: "https://static.oomol.com/logo/third-party/taskade.svg"
---

# Taskade

Operate **Taskade** through your OOMOL-connected account. This skill calls the `taskade` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Taskade. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "taskade" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "taskade" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `complete_task` — Mark a Taskade task as complete. A recurring task moves to its next due date instead, and recurred reports which happened. [write]
- `create_project` — Create a Taskade project in a workspace from Markdown content. [write]
- `create_task` — Create a task in a Taskade project, at the start or end of the project or next to or inside an existing task. [write]
- `get_project` — Get one Taskade project by ID.
- `list_agents` — List the AI agents in a Taskade workspace.
- `list_projects` — List the projects in a Taskade workspace. Archived projects are left out.
- `list_tasks` — List the tasks in a Taskade project.
- `list_workspaces` — List the Taskade workspaces the connected account can access.
- `prompt_agent` — Send a prompt to a Taskade AI agent and return its reply. [write]
- `update_task` — Replace the text of a Taskade task. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Taskade state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Taskade is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/taskade
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Taskade homepage: https://www.taskade.com
- API documentation: https://www.taskade.com/api/documentation/v2
