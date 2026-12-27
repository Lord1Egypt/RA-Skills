---
name: musescore
description: Search MuseScore sheet music and read score metadata via MCP. Triggers on phrases like "find sheet music for", "search MuseScore for", "is there a free arrangement of", "what's the license on this MuseScore score", "how many pages is", or any request involving MuseScore scores, arrangements, or sheet-music metadata. Requires musescore-mcp installed and the ContextMint Bridge browser extension active with a signed-in musescore.com tab (see Setup).
---

# musescore-mcp

MCP server for MuseScore — search sheet music and read score metadata. Routes
through your signed-in musescore.com tab via the ContextMint Bridge extension,
so Cloudflare sees a real browser session instead of a Node process.

- **Source:** [github.com/chrischall/musescore-mcp](https://github.com/chrischall/musescore-mcp) (private)

> ⚠️ MuseScore has no public consumer API (the old one was shut down). This
> server reads the same server-rendered data the musescore.com web app
> hydrates from, dispatched through your own signed-in browser tab via the
> ContextMint Bridge extension. Use at your own discretion.

<!-- fleet:setup -->
## Setup

### Hosted (claude.ai connector)

Add `https://mcp.nullnet.app/c/<account>/musescore/mcp` as a custom connector in claude.ai (Settings → Connectors), with your mcp-host account name for `<account>`. Nothing runs on your machine, but your browser does: the hosted server reaches MuseScore through your signed-in tab, so the ContextMint Bridge steps below still apply.

### Local (Claude Code, Claude Desktop, any MCP client)

Claude Desktop: install the `.mcpb` from the [releases](https://github.com/chrischall/musescore-mcp/releases).

Anywhere else, add it to `.mcp.json` in your project (or `~/.claude.json`):

```json
{
  "mcpServers": {
    "musescore": {
      "command": "npx",
      "args": ["-y", "@chrischall/musescore-mcp"]
    }
  }
}
```

| Variable | Required | What |
| --- | --- | --- |
| `MUSESCORE_WS_PORT` | no | Override the fetchproxy WebSocket port (default 37149). |
| `MUSESCORE_OUTPUT_DIR` | no | Directory every file-writing tool is confined to (default ~/Downloads): an output_path/output_dir outside it is refused, a relative path is resolved against it, and musescore_svg_to_pdf only reads svg_paths from inside it. |

### Browser bridge (ContextMint Bridge)

MuseScore is reached through your own signed-in browser tab, so it needs the **ContextMint Bridge** extension (the renamed fetchproxy extension, same maintainer):

- **Install:** the Chrome Web Store and App Store listings (both as ContextMint Bridge) are not public yet. Until they are, install a build from [nullnet-app/contextmint-bridge releases](https://github.com/nullnet-app/contextmint-bridge/releases): for Chrome, verify the zip with `shasum -a 256 -c contextmint-bridge-chrome-<version>.zip.sha256` and load it unpacked (`chrome://extensions` → Developer mode → Load unpacked); for Safari, follow the bridge repo's README.
- **Sign in** to MuseScore in that browser and leave a tab open.
- **Pair once:** the first call prints an 8-digit pair code (`NNNN-NNNN`); check it matches the extension popup and approve. The approval persists.
- **Two browsers with the extension?** The other one prints a fresh pair code on every call while the call still succeeds. Do not approve those codes.
<!-- /fleet:setup -->

Sign into **musescore.com** in the browser the bridge is paired with, and clear
its Cloudflare check: every request rides that tab's session. Official
downloads need Chrome (`chrome.downloads`); Safari can't serve them.

## Tools

- **`musescore_search`** — search scores. Defaults to MuseScore's
  "Free to view, play & download" facet (`free_only=true`); set
  `free_only=false` to search the whole catalog. Returns id, title, uploader,
  composer, instrumentation, difficulty, counts, and MuseScore's catalogue
  flags (`listedFree`, `listedDownloadable`, `publicDomain`, `purchased`,
  `official`). `listedFree`/`listedDownloadable` do **not** promise a free PDF:
  a non-Premium account can still hit a purchase paywall, which only shows at
  download time as `status: "gated"`.
- **`musescore_get_score`** — one score's metadata (title, license, measures,
  key, parts, duration, dates) by URL or `user_id` + `score_id`.
- **`musescore_download`** — resolve the official download URL (pdf/mid/mscz/mxl)
  for a free or entitled score; with `output_path` (local bridge) the browser
  downloads it and the MCP moves it there.
- **`musescore_score_to_pdf`** — best obtainable PDF: official PDF → page-1 SVG
  render → page-1 PNG → `gated`. Read `status` first: `complete`, `partial`
  (page 1 only — not the full score), `gated` (`requiresPurchase: true`), or
  `open_in_browser` (open `downloadUrl` in your signed-in browser).
- **Remote bridge (hosted MCP):** files can't be written where you can reach
  them, so `output_path` is ignored and the render PDF comes back as a download
  link (`fileUrl`; embedded inline only when the host has no blob store);
  official files come back as `open_in_browser` + URL.
- **`musescore_fetch_svgs`** — the page-1 render SVG; locally into `output_dir`,
  hosted as `files[]` with a download `url` and a `blobKey` per page.
- **`musescore_svg_to_pdf`** — stitch `.svg` / `.svgz` pages into a PDF (pure JS).
  Pass exactly one of `svg_paths` (local files), `svg_blob_keys` (the blobKeys
  `musescore_fetch_svgs` returned, hosted) or `svg_files` (inline base64).
- **`musescore_healthcheck`** — verify the ContextMint Bridge connection end-to-end.

> **Downloads:** free scores (`is_free`) are downloadable; paid scores need
> PRO/purchase. `musescore_download` resolves the official download URL from the
> store's `type_download_list`, gated on `is_free` or `hasAccess`, and returns
> the link for you to open in your browser — the MCP can't stream the file
> itself (Cloudflare + cross-origin S3 redirect). `musescore_score_to_pdf`
> writes a local PDF only in the SVG fallback path.

<!-- fleet:context-groups -->
## In context groups

MuseScore is a member of the **family** group (mcp-host context groups): 9 of 10 tools carry `_meta.mint`; `musescore_healthcheck` carries none.

- Nothing here answers **what's new** or **what's due** or **what's on**.
- Every other hinted tool, by intent:
  - **lookup:** `musescore_search`, `musescore_get_score`, `musescore_get_session_context`
  - **other:** `musescore_score_to_pdf`, `musescore_fetch_svgs`, `musescore_download`, `musescore_svg_to_pdf`
  - **change:** `musescore_register_session`, `musescore_set_active_session`
- **Browser-bridged:** every call rides your signed-in tab through the ContextMint Bridge, so when the browser is closed (or the extension is not connected) the group answers that MuseScore needs your browser open, rather than an empty list.
<!-- /fleet:context-groups -->

It joins a compound ask only by name: "…and find piano sheet music for the
recital piece" routes to `musescore_search`.

## Notes

- Read-only. No credentials stored — auth lives in your browser tab.
- Optional env: `MUSESCORE_WS_PORT` (default 37149), `MUSESCORE_OUTPUT_DIR` (default `~/Downloads`),
  `MUSESCORE_DELIVERY` (`auto`|`file`|`inline`, default `auto`), `MUSESCORE_INLINE_MAX_BYTES` (default 4 MiB).
