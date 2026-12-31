# Direct HTTP REST & MCP Connection Guide

Use `tools/list` to discover authorized MCP operations. To upload a file, start with `POST /api/media/upload` and PUT the bytes to the signed URL without a bearer token. Then call `finalize_media` and check `get_media_status`.

## Base URLs

- **Full MCP server**: `https://posttu.com/api/v1/mcp`
- **[Simplified MCP connector](https://docs.posttu.com/mcp-simple)**: `https://posttu.com/api/v1/mcp/simple` supports a smaller set of authenticated workspace tools. Discover the granted tools with `tools/list`. Use the full server for webhooks, platform-specific tools and scrapers.
- **REST API**: `https://posttu.com/api/v1`
- **MCP Server Card**: `https://posttu.com/.well-known/mcp/server-card.json`
- **Developer Documentation**: `https://docs.posttu.com`

---

## Authentication & Headers

Every request requires a **Developer API Key** or an **OAuth 2.1 Access Token** sent in the `Authorization` header. Never pass tokens in URL query strings.

```http
Authorization: Bearer <POSTTU_API_KEY_OR_OAUTH_TOKEN>
Content-Type: application/json
```

*(For direct REST API calls, `x-api-key: <POSTTU_API_KEY>` is also accepted; MCP requests must use `Authorization: Bearer`.)*

### Rate Limits & Scrape Quotas
- **Per-Minute API Rate Limits**: Starter `10 req/min`, Growth `30 req/min`, Scale `100 req/min`. On `429 Too Many Requests`, observe `Retry-After` and apply exponential backoff.
- **Monthly Scrape Credits** (applies to `scrape_*` / `/api/v1/scrape/*` only): Starter `1,000`, Growth `3,000`, Scale `5,000`. Standard workspace and platform endpoints do not consume scrape credits.

### OAuth 2.1 Dynamic Discovery (RFC 9728 & RFC 8414)
Unauthenticated requests to `/api/v1/mcp` return `401 Unauthorized` with:
```http
WWW-Authenticate: Bearer resource_metadata="https://posttu.com/.well-known/oauth-protected-resource/api/v1/mcp"
```
Tool calls lacking a required scope return `403 Forbidden` with `WWW-Authenticate: Bearer error="insufficient_scope", scope="<required_scope>", resource_metadata="..."` for incremental consent.

---

## MCP Protocol Versions & Discovery

The MCP server supports **dual-era stateless Streamable HTTP**:
1. **`2026-07-28` (Modern Stateless Core)**: Use `server/discover` for capabilities and skills discovery; mirror `MCP-Protocol-Version`, `Mcp-Method`, and `Mcp-Name` headers on POST requests.
2. **`2025-11-25` (Streamable HTTP)**: Standard `POST /api/v1/mcp` with `initialize` → `notifications/initialized` → `tools/list` / `tools/call` / `resources/list` / `resources/read` / `ping`.

### Scoped Tool Visibility & Pagination
`tools/list` automatically filters tools to those permitted by the token's granted scopes and supports cursor pagination (`cursor` / `nextCursor`, 100 tools per page).

For [Clipper](clipper.md), select the matching endpoint in [Connect agent](https://posttu.com/dashboard/clipper?agents=simple) and grant `clipper:read` explicitly. The initial OAuth scope list and wildcard grants leave Clipper disabled. Request only the permissions needed for the task. Use `GET /api/v1/clipper/capabilities` on REST and `tools/list` on MCP. Clipper MCP responses expose success fields directly in `result.structuredContent`.

---

## REST Response & Error Format

### Successful Response (`200 OK`)
```json
{
  "success": true,
  "data": {}
}
```

### Error Response (`4xx` / `5xx`)
```json
{
  "success": false,
  "error": "Descriptive error message"
}
```

---

## Standard Dual Execution Pattern

| Mode | Invocation | Target |
| :--- | :--- | :--- |
| **MCP Tool** | Streamable HTTP JSON-RPC 2.0 (`tools/call`) | `name: "create_post"`, `arguments: { ... }` |
| **REST HTTP** | Standard HTTP Request | `POST /api/v1/posts/create`, JSON Body: `{ ... }` |

### Example cURL Request
```bash
curl -X POST "https://posttu.com/api/v1/posts/create" \
  -H "Authorization: Bearer $POSTTU_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "postDetails": {
      "base": {
        "text": "Hello world from REST API!",
        "timestamp": "2026-08-10T12:00:00Z"
      },
      "channels": ["ch_tw123"]
    },
    "isDraft": false
  }'
```
