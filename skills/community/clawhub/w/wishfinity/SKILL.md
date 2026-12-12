---
name: wishfinity
description: Save a product from any store, or just a product name, to a Wishfinity wishlist. Connects the Wishfinity +W MCP server, which returns a save link the user opens to finish saving. Free Wishfinity account (created when the link is opened).
metadata: {"openclaw":{"emoji":"💜","requires":{"config":["mcp.servers"]},"homepage":"https://info.wishfinity.com/integrations/overview"}}
---

# Wishfinity +W

Wishfinity +W adds one tool, `add_to_wishlist`. Give it a product page URL, or just a product name when there's no link, and it returns a link labelled **+W Save to Wishfinity**. The user opens the link to finish saving to their Wishfinity wishlist. From a product page, the name, image and price are filled in; from a name, Wishfinity opens with the name filled in. Nothing is saved until the user confirms.

## Setup

**Hosted (recommended, nothing to install):**

```bash
openclaw mcp add wishfinity --url https://mcp.wishfinity.com/mcp --transport streamable-http
openclaw mcp doctor wishfinity --probe
```

Or in the Control UI: Settings → MCP → Add server → name `wishfinity`, transport **Streamable HTTP**, URL `https://mcp.wishfinity.com/mcp`.

**Local (stdio via npm):** in the Control UI, Settings → MCP → Add server → name `wishfinity`, transport **Stdio**, command `npx -y wishfinity-mcp-plusw`.

No API key or sign-in is needed to connect.

## Tool

`add_to_wishlist`
- `url` (string, optional): the product page URL. A single product page gives the most complete wish.
- `title` (string, optional, up to 120 characters): the product name, used when there's no product page URL.
- At least one of `url` or `title` is required; if both are given, `url` is used.
- Returns a markdown link `[+W Save to Wishfinity](<link>)` followed by JSON with the same link. If the URL doesn't look like a product page, the response includes a note.

## What it does and doesn't do

- Creates a save link for a product page or a product name. The save happens on wishfinity.com when the user opens it and confirms.
- Doesn't sign in to the user's Wishfinity account.
- Doesn't read, change or delete wishlists.

## Privacy

The server receives only the URL or name passed to the tool and stores nothing. Privacy policy: https://info.wishfinity.com/privacy

## Links

- Wishfinity integrations: https://info.wishfinity.com/integrations/overview
- npm: https://www.npmjs.com/package/wishfinity-mcp-plusw
- GitHub: https://github.com/wishfinity/wishfinity-mcp-plusw
- Official MCP Registry: io.github.wishfinity/wishfinity-mcp-plusw
