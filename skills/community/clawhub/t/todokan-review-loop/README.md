# Todokan Review Loop Skill

Autonomous review-loop workflow for Todokan boards.

This skill is optimized for recurring bot runs:
- pick tasks in `doing`
- process full comment context
- post a high-quality response comment
- move task to `done` (Review) when appropriate

## Prerequisites

- Todokan API key (`kb_live_...`), part of the Todokan plans Pro and Premium
- Todokan MCP configured in OpenClaw (`https://todokan.com/mcp/connect`)
- OpenClaw runtime with skill loading enabled

## Install

```bash
clawhub install todokan-review-loop
```

Then restart OpenClaw.

## Suggested MCP Config

```json
{
  "mcpServers": {
    "todokan": {
      "transport": "streamable-http",
      "url": "https://todokan.com/mcp/connect",
      "headers": {
        "Authorization": "Bearer kb_live_YOUR_API_KEY"
      }
    }
  }
}
```

## Scope Guidance

The review loop writes comments and changes the status of tasks. The read-only worker endpoint is not enough.

Minimum practical scopes:
- `boards:read`
- `tasks:read`
- `tasks:write`
- `comments:read`
- `comments:write`

Optional for extended context:
- `docs:read`

## Notes

- Keep the API key in [OpenClaw secrets](https://docs.openclaw.ai/gateway/secrets), not in the config file.
- Keep this as a separate skill from the general `todokan` skill.
