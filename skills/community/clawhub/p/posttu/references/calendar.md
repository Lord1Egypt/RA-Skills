# Calendar Schedules Reference

Retrieve scheduled publishing events grouped chronologically across your workspace channels via **MCP Tools** and **HTTP REST API Endpoints**.

## Core Operations

### 1. Retrieving Structured Schedules
- **MCP Tool**: `get_schedule` (Scope: `calendar:read`)
- **REST Endpoint**: `POST /api/v1/calendar`
- **Body Parameters**:
  - `from` (string, optional): ISO-8601 start date boundary (defaults to 7 days ago).
  - `to` (string, optional): ISO-8601 end date boundary (defaults to now).
  - `channelId` (string, optional): Filter by a specific channel connection ID.
  - `limit` (number, optional): Maximum number of posts to return.
  - `cursor` (string, optional): Pagination cursor ID.

---

## Execution Templates

### Example 1: Show Next Week's Calendar
```json
{
  "name": "get_schedule",
  "arguments": {
    "from": "2026-07-04T15:56:00Z",
    "to": "2026-07-11T15:56:00Z"
  }
}
```

### Example 2: Filter Schedule by Channel
```json
{
  "name": "get_schedule",
  "arguments": {
    "from": "2026-07-01T00:00:00Z",
    "to": "2026-07-31T23:59:59Z",
    "channelId": "ch_12345",
    "limit": 50
  }
}
```

Calendar rows carry `publishing`. A retry remains `SCHEDULED` for compatibility. Report `publishing.phase`, the reason and the confirmed next attempt. Check all members of a mixed group before changing a schedule.
