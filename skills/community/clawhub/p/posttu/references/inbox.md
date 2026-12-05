# Unified Inbox & Social Listening Reference

Covers all 17 unified inbox, messaging, moderation, and social listening tools via **MCP Tools** and **HTTP REST API Endpoints**.

## Core Inbox Operations

### 1. Listing Inbox Items
- **MCP Tool**: `list_inbox` (Scope: `inbox:read`)
- **REST Endpoint**: `GET /api/v1/inbox`
- **Query Parameters**:
  - `type` (string, optional): Comma-separated types (`MENTION`, `COMMENT`, `MESSAGE`, `REVIEW`). Defaults to `MESSAGE`.
  - `limit` (number, optional), `offset` (number, optional), `sort` (`"asc"` | `"desc"`, optional).
  - `isRead` (boolean, optional), `isPinned` (boolean, optional), `isArchived` (boolean, optional).
  - `start` (ISO date string, optional), `end` (ISO date string, optional).
  - `conversationCursor` (string, optional), `commentAndMentionCursor` (string, optional).

### 2. Sending a Direct Message
- **MCP Tool**: `send_message` (Scope: `inbox:write`)
- **REST Endpoint**: `POST /api/v1/inbox/send-message`
- **Body Parameters**:
  - `platform` (string, required): e.g. `ONLYFANS`, `FANSLY`, `FANVUE`, `INSTAGRAM`, `FACEBOOK`, `TWITTER`, `BLUESKY`.
  - `channelId` (string, required): Connected channel ID.
  - `chatId` (string, required): Posttu conversation ID or platform chat ID.
  - `messageData` (object, required): Message payload (`message` / `text`, optional `price`).
  - `recipientId` (string, optional): Platform recipient ID when required.
  - `skipFollowUpCancellation` (boolean, optional, default `false`).

### 3. Sending a Mass Message (Creator Platforms)
- **MCP Tool**: `send_mass_message` (Scope: `inbox:write`)
- **REST Endpoint**: `POST /api/v1/inbox/send-mass-message`
- **Body Parameters**:
  - `selectedChannels` (array of `{ platform, channelId }`, required).
  - `messageData` (object, required): Message payload (`message` / `text`, optional `price`).

### 4. Posting a Comment or Reply
- **MCP Tool**: `send_comment` (Scope: `inbox:write`)
- **REST Endpoint**: `POST /api/v1/inbox/send-comment`
- **Body Parameters**:
  - `platform` (string, required), `channelId` (string, required), `messageData` (object, required).
  - At least one of `inboxItemId`, `externalPostId`, or `externalCommentId`.
  - `isReply` (boolean, optional).

### 5. Retrieving Message History
- **MCP Tool**: `get_message_history` (Scope: `inbox:read`)
- **REST Endpoint**: `POST /api/v1/inbox/message-history`
- **Body Parameters**: `platform` (required), `channelId` (required), `platformId` (required), `chatId` (optional), `limit` (optional).

### 6. Triaging Threads (Read, Pin, Priority, Archive)
- **Mark Read/Unread**: `mark_thread_read` → `PATCH /api/v1/inbox/mark-read` (`inboxItemId`, `type`: `"MESSAGE" | "COMMENT" | "MENTION" | "REVIEW" | "KEYWORD"`, `read?`: boolean).
- **Pin/Unpin**: `update_thread_pin` → `PATCH /api/v1/inbox/update-pin` (`inboxItemId`, `isPinned?`: boolean).
- **Set Priority**: `update_thread_priority` → `PATCH /api/v1/inbox/update-priority` (`inboxItemId`, `priority`: `"LOW" | "NORMAL" | "MEDIUM" | "HIGH" | "URGENT"`).
- **Archive/Unarchive**: `update_thread_archived` → `PATCH /api/v1/inbox/update-archived` (`inboxItemId`, `isArchived`: boolean).

### 7. Moderating & Reacting to Inbox Items
- **Delete Item**: `delete_inbox_item` → `POST /api/v1/inbox/delete-item` (`inboxItemId`, `channelId`, `platform`, optional `externalCommentId`, `externalPostId`, `deleteFromPlatform`).
- **Hide/Unhide Comment**: `hide_inbox_item` → `POST /api/v1/inbox/hide-item` (`inboxItemId`, `channelId`, `platform`, `isHiding`, optional `externalCommentId`, `externalPostId`, `syncToPlatform`).
- **Like Item**: `like_inbox_item` → `POST /api/v1/inbox/like-item` (`inboxItemId`, `channelId`, `platform`, optional `externalCommentId`, `externalPostId`).
- **Unlike Item**: `unlike_inbox_item` → `POST /api/v1/inbox/unlike-item` (`inboxItemId`, `channelId`, `platform`, optional `externalCommentId`, `externalPostId`).
- **Report Item**: `report_inbox_item` → `POST /api/v1/inbox/report-item` (`inboxItemId`, `channelId`, `platform`, optional `reason`).

## Social Listening Operations

### 8. Listing Tracked Keywords
- **MCP Tool**: `list_tracked_keywords` (Scope: `inbox:read`)
- **REST Endpoint**: `GET /api/v1/inbox/listening/keywords`
- **Query Parameters**: `status` (`"active"` | `"paused"`, optional).

### 9. Creating a Tracked Keyword Monitor
- **MCP Tool**: `create_tracked_keyword` (Scope: `inbox:write`)
- **REST Endpoint**: `POST /api/v1/inbox/listening/keywords`
- **Body Parameters**: `name` (1-60 chars, required), `query` (1-100 chars, required), `platforms` (array of strings, required), `negativeKeywords` (optional array), `color` (optional), `isActive` (optional boolean, default `true`).

### 10. Listening Analytics
- **MCP Tool**: `get_listening_analytics` (Scope: `inbox:read`)
- **REST Endpoint**: `GET /api/v1/inbox/listening/analytics`
- **Query Parameters**: `days` (number, optional, default `30`), `keywordId` (string, optional), `platform` (string, optional).

---

## Execution Templates

### Example 1: Sending a Direct Message
```json
{
  "name": "send_message",
  "arguments": {
    "platform": "ONLYFANS",
    "channelId": "ch_of1",
    "chatId": "convo_123",
    "messageData": {
      "message": "Thanks for subscribing!",
      "price": 5
    }
  }
}
```

### Example 2: Marking a Thread as Read
```json
{
  "name": "mark_thread_read",
  "arguments": {
    "inboxItemId": "clx123abc456",
    "type": "MESSAGE",
    "read": true
  }
}
```

### Example 3: Setting High Priority
```json
{
  "name": "update_thread_priority",
  "arguments": {
    "inboxItemId": "clx123abc456",
    "priority": "HIGH"
  }
}
```
