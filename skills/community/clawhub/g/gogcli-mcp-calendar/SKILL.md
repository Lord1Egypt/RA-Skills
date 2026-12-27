---
name: gogcli-mcp-calendar
description: Use when the user asks to manage Google Calendar events or Google Meet spaces. Triggers for scheduling, listing events, creating/updating/deleting events, responding to invitations, creating Meet spaces, ending conferences, listing meeting participants or call history.
---

# gogcli-mcp-calendar

Extended Google Calendar MCP server via [gogcli](https://github.com/openclaw/gogcli) — 48 tools: 8 auth + 7 base Calendar + 25 calendar extras + 8 Meet/Zoom tools.

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated
- Node.js 22 or later

## Setup

```json
{
  "mcpServers": {
    "gogcli-calendar": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-calendar"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Tools (48)

8 auth tools (`gog_auth_*`) and 7 base Calendar tools (`gog_calendar_events`, `gog_calendar_get`, `gog_calendar_create`, `gog_calendar_update`, `gog_calendar_delete`, `gog_calendar_respond`, `gog_calendar_run`), plus:

| Tool | What it does |
|------|-------------|
| `gog_calendar_calendars` | List your calendars |
| `gog_calendar_search` | Full-text event search |
| `gog_calendar_changed` | Recently changed events |
| `gog_calendar_freebusy` | Free/busy intervals |
| `gog_calendar_colors` | Color palette |
| `gog_calendar_labels` | A calendar's event labels |
| `gog_calendar_acl` | A calendar's sharing rules |
| `gog_calendar_move` | Move an event (asks first when guests are emailed) |
| `gog_calendar_out_of_office` | Out of Office block (asks first unless autoDecline is none) |
| `gog_calendar_unsubscribe` | Remove a calendar from your list |
| `gog_calendar_delete_calendar` | Delete an owned calendar (asks first) |
| `gog_calendar_create_calendar` | Create a secondary calendar |
| `gog_calendar_update_calendar` | Update calendar settings; a timezone change shifts existing events' offsets (`check` first) |
| `gog_calendar_subscribe` | Add an existing calendar to your list |
| `gog_calendar_conflicts` | Find overlapping events |
| `gog_calendar_team` | A Google Group's calendars (Workspace + `groups` scope) |
| `gog_calendar_users` | Directory users (needs `--services contacts`) |
| `gog_calendar_time` | Current time in a calendar's timezone |
| `gog_calendar_alias_list` | List local calendar aliases |
| `gog_calendar_alias_set` | Set a local calendar alias |
| `gog_calendar_alias_unset` | Remove a local calendar alias |
| `gog_calendar_focus_time` | Focus Time block (asks first unless autoDecline is none) |
| `gog_calendar_working_location` | Set your working location |
| `gog_calendar_propose_time` | URL to propose a new time (decline via `gog_calendar_respond`) |
| `gog_calendar_raw` | Raw event JSON, verbatim |
| `gog_zoom_auth_setup` | Store Zoom S2S credentials |
| `gog_zoom_auth_doctor` | Validate Zoom credentials |
| `gog_meet_create` | Create a Meet space |
| `gog_meet_get` | Get a Meet space by code |
| `gog_meet_update` | Update Meet space config |
| `gog_meet_end` | End the active conference |
| `gog_meet_history` | List past calls in a space |
| `gog_meet_participants` | List call participants |
