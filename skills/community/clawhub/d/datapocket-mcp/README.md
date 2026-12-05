# DataPocket MCP server (metadata only)

This repository holds listing metadata for the DataPocket remote MCP server. DataPocket itself is closed source; there is no server code here.

- Endpoint: `https://datapocket.vo1d.studio/api/mcp` (Streamable HTTP)
- Auth: OAuth 2.1 (dynamic client registration, PKCE) or a read-only API key as `Authorization: Bearer dpk_...`
- 17 read-only tools: list_sites, get_site, get_overview, get_timeseries, get_breakdown, get_goals, get_goal_properties, list_funnels, get_funnel, list_visitors, get_goal_journeys, get_goal_users, get_exit_links, get_bot_traffic, get_realtime, list_annotations, get_insights
- Docs: https://datapocket.vo1d.studio/reference/mcp
- Product: https://datapocket.vo1d.studio (free web analytics with revenue attribution)

## Quick setup

Claude Code:

```bash
claude mcp add --transport http datapocket https://datapocket.vo1d.studio/api/mcp \
  --header "Authorization: Bearer dpk_..."
```

Cursor (`~/.cursor/mcp.json`):

```json
{ "mcpServers": { "datapocket": { "type": "http", "url": "https://datapocket.vo1d.studio/api/mcp", "headers": { "Authorization": "Bearer dpk_..." } } } }
```

claude.ai: Settings, Connectors, Add custom connector, paste the endpoint, sign in and choose websites.

## License

Metadata in this repository: MIT (see LICENSE). The DataPocket service itself is proprietary and not covered by this license.
