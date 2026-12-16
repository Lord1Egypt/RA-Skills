---
name: everyday
description: Read and manage your Everyday calendars from OpenClaw. List calendars, show an agenda, and add, change or delete your own events through Everyday's official MCP server.
version: 1.0.0
metadata:
  openclaw:
    emoji: "📅"
    homepage: https://every.day/connectors
---

# Everyday

Everyday (https://every.day) is a calendar app for personal, family, team, school and community schedules. This skill connects OpenClaw to Everyday's official MCP server, `https://mcp.every.day/mcp`, published by Everyday Inc.

You need an Everyday account. The connector sees only the calendars in the account you sign in with.

## Connect

Run once, then approve access in the browser window that opens:

```bash
openclaw mcp set everyday '{"url":"https://mcp.every.day/mcp","transport":"streamable-http","auth":"oauth"}'
openclaw mcp login everyday
```

Sign-in uses OAuth 2.1 with PKCE. OpenClaw registers itself with Everyday, and OpenClaw never sees your Everyday password. No API key or environment variable is needed.

To disconnect: `openclaw mcp logout everyday`.

## Tools

| Tool | What it does | Changes data? |
| --- | --- | --- |
| `list_my_calendars` | Lists your calendars and shows which one is your default. | No (read) |
| `get_calendar_agenda` | Shows the events on one calendar for a week, a month or a date range. | No (read) |
| `create_calendar_event` | Adds an event to one of your calendars. | Yes (write) |
| `update_calendar_event` | Changes the title, time, place or notes of one of your events. | Yes (write) |
| `delete_calendar_event` | Deletes one of your events after you approve the deletion in Everyday. This cannot be undone. | Yes (destructive) |

## How to use it

- Before you add, change or delete an event, show the user what you will do (calendar, title, date, time and time zone) and get a clear yes.
- A delete can return `approval_required` with a review link (`approval_url`). Show the link to the user. The event is deleted only after they approve it in Everyday; until then, don't say it's deleted.
- Call `list_my_calendars` first when the user hasn't said which calendar to use. Use the default calendar when they don't care.
- Always give times with an explicit time zone.

## Limits

- Events that come from a calendar subscription are read-only. Change them in the source calendar.
- Asking to add the same event twice creates two events. If an add fails with an unclear result, check the agenda before trying again.
- For a very long calendar history, the agenda can leave out some events. The connector says when this happens.

## Links

- Connector details: https://every.day/connectors
- Security: https://every.day/legal/security
- Privacy Policy: https://every.day/legal/privacy
- Terms of Service: https://every.day/legal/tos
- Help: support@every.day
