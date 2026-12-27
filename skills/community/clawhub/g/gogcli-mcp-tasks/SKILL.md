---
name: gogcli-mcp-tasks
description: Use when the user asks to read or manage Google Tasks — task lists, to-dos, due dates, completing, moving or clearing tasks. Requires gogcli (`gog`) installed and authorised for the `tasks` service.
---

# gogcli-mcp-tasks

Google Tasks MCP server via [gogcli](https://github.com/openclaw/gogcli) — auth + task lists and tasks (add, update, complete, move, clear).

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated: `gog auth add your@gmail.com --services tasks`
- Node.js 22 or later

## Setup

```json
{
  "mcpServers": {
    "gogcli-tasks": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-tasks"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Tools (20)

| Tool | Description |
|------|-------------|
| `gog_auth_add` | Authorize a Google account via browser-based OAuth |
| `gog_auth_health` | Live per-account token health: validity, age, and pre-expiry warnings (detects invalid_grant) |
| `gog_auth_add_url` | Begin remote/headless OAuth (step 1): return a sign-in URL to open in any browser |
| `gog_auth_add_complete` | Complete remote/headless OAuth (step 2): exchange the pasted redirect URL and store the token |
| `gog_auth_list` | List all Google accounts stored in gogcli |
| `gog_auth_status` | Show gogcli auth configuration |
| `gog_auth_services` | List Google services and OAuth scopes supported by gogcli |
| `gog_auth_run` | Run any gog auth subcommand (escape hatch) |
| `gog_tasks_lists` | List Google Task lists |
| `gog_tasks_list` | List tasks in a task list, with completion/due/updated filters |
| `gog_tasks_get` | Get a task by ID |
| `gog_tasks_add` | Add a task, optionally as a subtask or as repeated occurrences |
| `gog_tasks_done` | Mark a task as completed |
| `gog_tasks_delete` | Delete a task |
| `gog_tasks_run` | Run any gog tasks subcommand (escape hatch) |
| `gog_tasks_update` | Update a task's title, notes, due date or status |
| `gog_tasks_undo` | Mark a completed task as not completed |
| `gog_tasks_clear` | Clear completed tasks from a task list |
| `gog_tasks_lists_create` | Create a task list |
| `gog_tasks_raw` | Dump the raw Google Tasks API response for one task |
