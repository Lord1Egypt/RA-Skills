---
name: website-screenshot-capture-mcp
description: "MCP server for Website Screenshot Capture. Screenshot a list of URLs as PNG or JPEG, full page or window, with the final URL, status, and title per page. Runs on Apify. Use when you want an AI agent to call the Website Screenshot Capture MCP server (capture_website_screenshots) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Website Screenshot Capture MCP"
  source: "https://github.com/mambalabsdev/mcp-website-screenshot-capture"
  npm: "@mambalabsdev/mcp-website-screenshot-capture"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Website Screenshot Capture MCP

## What this does

Give page URLs. Each page opens in a Chromium browser, waits for the load state you pick, and is saved as a PNG or JPEG image. You get one row per page with the image link, the final URL after redirects, the HTTP status, the page title, and the image size. Full page captures run up to 16,000 pixels tall.

All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

## Requirements

| Requirement | Needed | Used for |
| --- | --- | --- |
| Apify account and API token (`APIFY_TOKEN`) | Required | The server runs the Mamba Labs actor on Apify, billed to your own account |
| Node.js 18 or newer | Required | Starts the MCP server with `npx` |

Missing a required item? Stop and tell the user what is missing. Keys come from the environment and are never written into a file, a prompt, or the output.

## Setup

Add the server to your MCP client config:

```json
{
  "mcpServers": {
    "mamba-website-screenshot-capture": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-website-screenshot-capture"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `capture_website_screenshots`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `urls` | array | no | Pages to capture, each starting with http:// or https://. A bare domain such as example.com gets https:// added. From Clay, put the column inside a one item list. |
| `full_page` | boolean | no | yes captures the whole scrollable page, up to 16,000 pixels tall. no (default) captures the visible window only. |
| `viewport_width` | number | no | Browser window width, 320 to 3840. Default 1280. |
| `viewport_height` | number | no | Browser window height, 240 to 2160. Default 800. With Full page on, the image is as tall as the page. |
| `format` | string | no | png (default) or jpeg. JPEG files are smaller. |
| `jpeg_quality` | number | no | 1 to 100, used for jpeg only. Default 80. |
| `wait_until` | string | no | When the page counts as loaded. load (default): the page and its images loaded. domcontentloaded: the HTML is parsed, faster. networkidle: no network traffic for 0.5 s, best for pages that load content late. |
| `delay_ms` | number | no | Extra wait after the page loads and before the capture, 0 to 20000. Default 0. |
| `scroll_to_bottom` | boolean | no | yes scrolls down the page before the capture so images that load on scroll appear, then returns to the top. Default no. |
| `hide_selectors` | array | no | Elements to hide before the capture, for example a cookie banner or a chat widget: #cookie-banner, .chat-widget. |
| `block_trackers` | boolean | no | yes (default) skips analytics, ad, and session replay scripts and video or audio files, which draw nothing you need in the image and make pages slower. no loads everything, so ads appear. |
| `timeout_seconds` | number | no | Longest wait for one page to load, 10 to 120. Default 60. A page still loading at this point is captured as it stands and marked partial. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |
| `proxy_mode` | string | no | auto (default): pages load through the Apify proxy pool. none: pages load straight from the Apify server. A reliability setting only; it does not change what you pay. |

## Example prompts

- "Take full page screenshots of these three competitor home pages."
- "Capture stripe.com at a 390 pixel mobile width as a JPEG."
- "Screenshot each landing page in this list and tell me which ones return an error."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `screenshot`, one page captured as a window sized image | $0.016 | $0.0152 | $0.0144 | $0.0136 |
| `full-page-screenshot`, one page captured top to bottom, when Full page is on | $0.023 | $0.02185 | $0.0207 | $0.01955 |
| `apify-actor-start`, per run start | $0.013 | $0.013 | $0.013 | $0.013 |

Pages that refuse the browser, pages that answer an HTTP error, unusable URLs, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-website-screenshot-capture
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-website-screenshot-capture
- Publisher: Mamba Labs (mambalabsdev)
