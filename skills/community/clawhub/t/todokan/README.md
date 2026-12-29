# Todokan Skill for OpenClaw

[Todokan](https://todokan.com) is a task app for creative, spontaneous people. You put in photos of letters, voice notes, emails and ideas. Todokan turns them into tasks with dates and reminds you.

This skill lets your OpenClaw agent read and write your Todokan tasks, boards, documents and dates.

**What you need:** a Todokan account with the plan Pro or Premium. API keys are part of these plans.

## Quick Install (ClawHub)

```bash
clawhub install todokan
```

When prompted, set:
- `TODOKAN_API_KEY` = your Todokan API key (`kb_live_...`)
- `TODOKAN_MCP_URL` = MCP endpoint (recommended: `https://todokan.com/mcp/connect`)

If your setup uses environment files, export the same variables in your OpenClaw runtime.

## Manual Setup

### 1. Create Todokan API key

1. Log in to [todokan.com](https://todokan.com)
2. Go to **Settings > API Keys**
3. Create a key and tick only the rights your agent needs
4. Copy the key. Todokan shows it once

### 2. Configure MCP server

Add a Todokan MCP server entry to your OpenClaw configuration. The skill requires:
- **Transport**: `streamable-http`
- **URL**: one of the endpoints below
- **Authentication**: Pass `TODOKAN_API_KEY` via the `Authorization: Bearer` header

The [OpenClaw MCP docs](https://docs.openclaw.ai/tools/mcp) show how to add a server and how to keep the key in OpenClaw secrets.

## Recommended Agent Loop

`get_events_since` is available on `/mcp-worker` and `/mcp`. Use it on an interval (for example every 15 minutes):
1. Persist last checkpoint timestamp (`since`)
2. Call `get_events_since`
3. Process returned events
4. Save returned `until` as next checkpoint

For cross-board discovery, use `search_across_habitats` first instead of multiple `list_tasks` calls.

## Key Tools

- `search_across_habitats`: one-call full-text search across habitats/boards/tasks
- `get_events_since`: unified feed (task events, comments, documents), on `/mcp-worker` and `/mcp`
- `list_tasks`, `get_task`, `update_task`, `add_comment`, `create_document`, `add_document_to_task`

## Endpoints

| Endpoint | Access |
|----------|--------|
| `https://todokan.com/mcp/connect` | Tasks, boards, documents, calendar, reviews. No email, no payments, no publishing |
| `https://todokan.com/mcp-worker` | Reads, and adds comments |
| `https://todokan.com/mcp` | Everything, including connected services |

## Troubleshooting

### Authorization required
- Ensure `Authorization: Bearer <key>` is set
- Verify key is not revoked

### Tools missing
- Restart OpenClaw after config changes
- Verify MCP connectivity:

```bash
curl -s https://todokan.com/mcp/connect \
  -H "Authorization: Bearer kb_live_..." \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```
