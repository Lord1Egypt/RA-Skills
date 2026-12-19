---
name: "linksosmol"
description: "Manages short links on a linksosmol server. Use when creating, finding, editing, or deleting a short link or changing how it redirects."
homepage: "https://psyb0t.github.io/linksosmol/"
user-invocable: true
---

# linksosmol

Use the linksosmol server the user runs or explicitly trusts. It creates public short URLs with immediate HTTP redirects or a timed waiting page.

## Connect

Use Streamable HTTP at the configured instance's `/v1/mcp` and send `X-API-Key` on every request. Load the key from the client's secret configuration. Keep it out of tool arguments, chat, logs, and URLs. If the user needs a server, direct them to the [Docker quickstart](https://psyb0t.github.io/linksosmol/getting-started/). Verify the connection by listing the MCP tools. Use the [REST API](https://psyb0t.github.io/linksosmol/http-api/) when an MCP client is unavailable.

## Manage links

- `create_link` takes an absolute HTTP or HTTPS `targetUrl`. Omit `code` to generate one. The default redirect is HTTP 302.
- `get_link` reads one saved `code`. `list_links` accepts `limit` and `offset`; advance the offset by the returned limit while `hasMore` is true.
- `update_link` takes the existing `code` and a new `targetUrl`, a replacement `redirect`, or both. Read the existing link first if the user wants only part of its redirect changed.
- `delete_link` permanently removes a link. Confirm the exact code with the user if they haven't already authorized that deletion.

Use `redirect.mode: "http"` with status 301, 302, 303, 307, or 308. Use `redirect.mode: "html"` with `delaySeconds` from 0 to 3600 and optional plain-text `message`. The waiting page includes the destination link. See the [tool reference](https://psyb0t.github.io/linksosmol/mcp/) for arguments and examples.

Check the result before reporting success. For created or updated links, report the returned public `path` on the instance's public origin. A deletion result must contain `deleted: true` for the intended code.
