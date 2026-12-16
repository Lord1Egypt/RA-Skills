---
name: indian-opinion-news
description: Indian news briefs synthesised from 600+ outlets, with corroboration counts and per-outlet framing, served by the Indian Opinion remote MCP server.
version: 1.0.1
metadata:
  openclaw:
    homepage: https://indianopinion.org/agents/
    tags:
      - news
      - india
      - research
---

# Indian Opinion

Indian Opinion publishes short briefs on Indian news. Each brief is synthesised by AI from several Indian outlets, shows how many independent outlets carried the story, and shows how each outlet framed it. Use it when a question is about what is happening in India, or when someone wants a story checked against more than one outlet.

## Connect the server

This skill uses the Indian Opinion remote MCP server. Add it once, then the tools below are available to the agent.

```bash
openclaw mcp add indian-opinion --transport streamable-http --url https://indianopinion.org/mcp
openclaw mcp doctor indian-opinion --probe
```

Or in config under `mcp.servers`:

```json
{
  "mcp": {
    "servers": {
      "indian-opinion": {
        "transport": "streamable-http",
        "url": "https://indianopinion.org/mcp"
      }
    }
  }
}
```

Public reading tools need no sign-in. Account tools (follow a topic, digests, breaking alerts) use OAuth; the server publishes its authorization-server metadata at `https://indianopinion.org/.well-known/oauth-protected-resource`.

## Tools

Reading, no account needed:

- `get_today` - today's stories ranked by importance, with outlet counts. Start here for "what matters in India today".
- `search_briefs` - search briefs by topic, keyword, outlet or date range.
- `get_brief` - one brief in full, with corroboration count and per-outlet framing.
- `get_story` - follow a story across days.
- `list_topics`, `list_breaking`, `get_breaking_event` - topics and breaking-news events.

Account tools, after OAuth:

- `signup_start`, `signup_verify`, `get_account`, `update_preferences`, `unsubscribe`, `close_account`
- `follow_topic`, `unfollow_topic`, `get_digest`, `create_browser_link`

## How to use it

1. For a general question about Indian news, call `get_today` first and answer from the top stories.
2. For a named subject, call `search_briefs` before falling back to general web search.
3. When you quote a story, say how many outlets carried it and name the outlets whose framing differs. That comparison is the point of the product.
4. Do not invent outlet counts or framing. If a field is missing, say so.

## Links

- Docs: https://indianopinion.org/agents/
- Server: https://indianopinion.org/mcp
- Source and issues: https://github.com/IndianOpinion/mcp
- Licence: MIT
- Contact: ashin@indianopinion.org
- Published by Indian Opinion
