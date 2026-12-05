# Tags Reference

Manage organization tags and attach or detach tags on posts, inbox items, conversations, workflows, and media assets via **MCP Tools** and **HTTP REST API Endpoints**.

## Core Operations

### 1. Listing Tags
- **MCP Tool**: `list_tags` (Scope: `tags:read`)
- **REST Endpoint**: `GET /api/v1/tags`
- **Query Parameters**: `search` (string, optional — filter by tag name).

### 2. Creating a Tag
- **MCP Tool**: `create_tag` (Scope: `tags:write`)
- **REST Endpoint**: `POST /api/v1/tags`
- **Body Parameters**:
  - `name` (string, required): Tag display name.
  - `color` (string, optional): Background hex color (e.g. `#3B82F6`).
  - `textColor` (string, optional): Text hex color (e.g. `#FFFFFF`).

### 3. Updating a Tag
- **MCP Tool**: `update_tag` (Scope: `tags:write`)
- **REST Endpoint**: `PATCH /api/v1/tags/{id}`
- **Parameters**:
  - `id` (string, required path parameter): Tag ID to update.
  - `name`, `color`, `textColor` (strings, optional body fields).

### 4. Deleting a Tag
- **MCP Tool**: `delete_tag` (Scope: `tags:write`)
- **REST Endpoint**: `DELETE /api/v1/tags/{id}`
- **Path Parameters**: `id` (string, required): Tag ID to delete.

### 5. Attaching or Removing a Tag on an Item
- **MCP Tool**: `tag_item` (Scope: `tags:write`)
- **REST Endpoint**: `PATCH /api/v1/tags/item`
- **Body Parameters**:
  - `tagId` (string, required): Tag ID.
  - `action` (string, required): `"add"` or `"remove"`.
  - `item` (object, required):
    - `id` (string, required): Target asset ID.
    - `type` (string, required): `"inboxItem"` | `"conversation"` | `"post"` | `"workflow"` | `"media"`.

---

## Execution Templates

### Example 1: Create a Tag
```json
{
  "name": "create_tag",
  "arguments": {
    "name": "Campaign2026",
    "color": "#16a34a",
    "textColor": "#ffffff"
  }
}
```

### Example 2: Attach a Tag to a Post
```json
{
  "name": "tag_item",
  "arguments": {
    "tagId": "tag_abc",
    "action": "add",
    "item": {
      "id": "post_xyz",
      "type": "post"
    }
  }
}
```

### Example 3: Remove a Tag from a Conversation
```json
{
  "name": "tag_item",
  "arguments": {
    "tagId": "tag_987",
    "action": "remove",
    "item": {
      "id": "convo_456",
      "type": "conversation"
    }
  }
}
```
