# gogcli-mcp-calendar

> [!WARNING]
> **AI-developed project.** This codebase was built and is actively maintained by [Claude Code](https://www.anthropic.com/claude). Review all code and tool permissions before use.

Extended Google Calendar [MCP](https://modelcontextprotocol.io) server via [gogcli](https://github.com/openclaw/gogcli). Includes auth tools, the base Calendar tools, calendar management (create, update, subscribe, aliases, conflicts, team views, focus time, working location) and Google Meet space management.

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated
- Node.js 22+

```bash
brew install gogcli
gog auth add your@gmail.com --services calendar,meet
```

## Installation

```bash
npm install -g gogcli-mcp-calendar
```

### Claude Desktop

```json
{
  "mcpServers": {
    "gogcli-calendar": {
      "command": "gogcli-mcp-calendar",
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

### Claude Code

```bash
claude mcp add gogcli-calendar -- gogcli-mcp-calendar
```

## Tools (47)

8 auth tools (`gog_auth_*`), plus:

### Base Calendar (7)

| Tool | Description |
|------|-------------|
| `gog_calendar_events` | List events in a time window |
| `gog_calendar_get` | Get one event |
| `gog_calendar_create` | Create an event |
| `gog_calendar_update` | Update an event |
| `gog_calendar_delete` | Delete an event |
| `gog_calendar_respond` | Respond to an invitation (accept, decline, tentative) |
| `gog_calendar_run` | Escape hatch for unmapped `gog calendar` subcommands |

### Calendar extras (24)

| Tool | Description |
|------|-------------|
| `gog_calendar_calendars` | List the calendars in your calendar list |
| `gog_calendar_search` | Full-text event search |
| `gog_calendar_changed` | Most recently changed events |
| `gog_calendar_freebusy` | Free/busy intervals |
| `gog_calendar_colors` | Calendar and event color palette |
| `gog_calendar_acl` | A calendar's sharing rules |
| `gog_calendar_move` | Move an event to another calendar (asks first when guests are emailed) |
| `gog_calendar_out_of_office` | Out of Office block (asks first unless autoDecline is none) |
| `gog_calendar_unsubscribe` | Remove a calendar from your list |
| `gog_calendar_delete_calendar` | Permanently delete an owned secondary calendar (asks first) |
| `gog_calendar_create_calendar` | Create a secondary calendar |
| `gog_calendar_update_calendar` | Update a calendar's name, description, location or timezone (`check` reports timezone divergence read-only) |
| `gog_calendar_subscribe` | Add an existing calendar to your list |
| `gog_calendar_conflicts` | Find overlapping events across calendars |
| `gog_calendar_team` | A Google Group's members' events or busy blocks (Workspace; needs the `groups` scope) |
| `gog_calendar_users` | Directory users whose calendars you can query (needs the directory scope from `--services contacts`) |
| `gog_calendar_time` | Current time in a calendar's timezone |
| `gog_calendar_alias_list` | List local calendar aliases |
| `gog_calendar_alias_set` | Set a local calendar alias |
| `gog_calendar_alias_unset` | Remove a local calendar alias |
| `gog_calendar_focus_time` | Focus Time block (asks first unless autoDecline is none) |
| `gog_calendar_working_location` | Set your working location for a date range |
| `gog_calendar_propose_time` | Build the URL to propose a new time (declining goes through `gog_calendar_respond`) |
| `gog_calendar_raw` | Raw Calendar API event JSON, verbatim |

### Meet and Zoom (8)

| Tool | Description |
|------|-------------|
| `gog_zoom_auth_setup` | Store Zoom S2S OAuth credentials for `--with-zoom` events |
| `gog_zoom_auth_doctor` | Validate stored Zoom credentials |
| `gog_meet_create` | Create a Google Meet space |
| `gog_meet_get` | Get a Meet space by meeting code |
| `gog_meet_update` | Update Meet space configuration (access type) |
| `gog_meet_end` | End the active conference in a Meet space |
| `gog_meet_history` | List past calls in a Meet space |
| `gog_meet_participants` | List participants from a Meet call |

## License

MIT
