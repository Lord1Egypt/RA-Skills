---
name: etix
description: Search Etix events, venues, and performers and pull event/venue details via MCP. Triggers on phrases like "find events on etix", "etix tickets for", "what's playing at <venue> on etix", "etix event details for", "search etix for <artist>", or any request involving Etix events, venues, performers, or showtimes. Requires etix-mcp installed and the ContextMint Bridge extension active with an open etix.com tab (see Setup below).
---

# etix-mcp

MCP server for Etix — natural-language search of events, venues, and performers, plus full event and venue detail. Routes through your signed-in etix.com tab via the ContextMint Bridge browser extension, so Etix's DataDome bot-wall sees a real browser session instead of a Node process. No Etix account is required — this is public event-discovery data.

- **npm:** [npmjs.com/package/etix-mcp](https://www.npmjs.com/package/etix-mcp)
- **Source:** [github.com/chrischall/etix-mcp](https://github.com/chrischall/etix-mcp)

> ⚠️ Etix does not publish a public consumer API, and its consumer site sits behind a DataDome interstitial. This server reads the same `/ticket/api/online/...` endpoints and server-rendered pages that etix.com itself uses, dispatched through your own signed-in browser tab via the ContextMint Bridge extension. Use at your own discretion.

<!-- fleet:setup -->
## Setup

### Hosted (claude.ai connector)

Add `https://mcp.nullnet.app/c/<account>/etix/mcp` as a custom connector in claude.ai (Settings → Connectors), with your mcp-host account name for `<account>`. Nothing runs on your machine, but your browser does: the hosted server reaches Etix through your signed-in tab, so the ContextMint Bridge steps below still apply.

### Local (Claude Code, Claude Desktop, any MCP client)

Claude Desktop: install the `.mcpb` from the [releases](https://github.com/chrischall/etix-mcp/releases).

Anywhere else, add it to `.mcp.json` in your project (or `~/.claude.json`):

```json
{
  "mcpServers": {
    "etix": {
      "command": "npx",
      "args": ["-y", "etix-mcp"]
    }
  }
}
```

| Variable | Required | What |
| --- | --- | --- |
| `ETIX_WS_PORT` | no | Optional. Override the fetchproxy WebSocket port for this server only. Leave blank to use FETCHPROXY_WS_PORT, else 37149 (the shared fleet port). |
| `FETCHPROXY_WS_PORT` | no | Optional. The fetchproxy WebSocket port shared by every fleet server (default 37149). Leave blank for the default. |
| `ETIX_DEBUG` | no | Optional. Set to 1 for stderr per-request bridge timing. |
| `FETCHPROXY_WS_HOST` | no | Optional. Bind interface for the bridge (default 127.0.0.1; a literal IP only, anything else is ignored). Keep on loopback — it exists for ONE topology: a hosted child in its own network namespace. Leave blank. |
| `FETCHPROXY_IDENTITY_DIR` | no | Optional. Where to store the long-term fetchproxy identity keypair (default ~/.fetchproxy/identity/; an absolute path only, anything else is ignored). Exists for a host that runs a separate child per caller, so they can share one identity. Leave blank. |

### Browser bridge (ContextMint Bridge)

Etix is reached through your own signed-in browser tab, so it needs the **ContextMint Bridge** extension (the renamed fetchproxy extension, same maintainer):

- **Install:** the Chrome Web Store and App Store listings (both as ContextMint Bridge) are not public yet. Until they are, install a build from [nullnet-app/contextmint-bridge releases](https://github.com/nullnet-app/contextmint-bridge/releases): for Chrome, verify the zip with `shasum -a 256 -c contextmint-bridge-chrome-<version>.zip.sha256` and load it unpacked (`chrome://extensions` → Developer mode → Load unpacked); for Safari, follow the bridge repo's README.
- **Sign in** to Etix in that browser and leave a tab open.
- **Pair once:** the first call prints an 8-digit pair code (`NNNN-NNNN`); check it matches the extension popup and approve. The approval persists.
- **Two browsers with the extension?** The other one prints a fresh pair code on every call while the call still succeeds. Do not approve those codes.
<!-- /fleet:setup -->

Open [etix.com](https://www.etix.com/ticket/) in that browser and let it finish loading, so the DataDome check clears. After pairing, run `etix_healthcheck` to confirm the bridge is green end-to-end.

## Tools

| Tool | Purpose |
| --- | --- |
| `etix_search` | Search events, venues, and performers by keyword. Each result carries its id + canonical etix.com URL. |
| `etix_get_event` | Full detail for an event/performance by `event_id` — name, date/time, venue (address + coordinates), organizer, price range and individual priced offer levels. |
| `etix_get_venue` | A venue by `venue_id` — name, organizer, address, and its list of upcoming events. |
| `etix_find_location` | Resolve a city or postal code to coordinates (building block for location-based browsing). |
| `etix_healthcheck` | End-to-end bridge check — round-trips `/robots.txt` and reports which hop failed (bridge down vs. extension not connected vs. DataDome challenge on your tab). Call when other tools fail. |

<!-- fleet:context-groups -->
## In context groups

Etix is a member of the **family** group (mcp-host context groups): 4 of 5 tools carry `_meta.mint`; `etix_healthcheck` carries none.

- No canonical read for **what's on**: the tools listed under it below answer it, but none is the group's default.
- Nothing here answers **what's new** or **what's due**.
- Every other hinted tool, by intent:
  - **lookup:** `etix_search`, `etix_get_event`, `etix_find_location`
  - **what's on:** `etix_get_venue`
- **Browser-bridged:** every call rides your signed-in tab through the ContextMint Bridge, so when the browser is closed (or the extension is not connected) the group answers that Etix needs your browser open, rather than an empty list.
<!-- /fleet:context-groups -->

Etix is public discovery with nothing of yours to list (no account, children or saved venues), so no tool is canonical and none declares a subject: a bare "what's on this weekend?" fan-out never calls Etix. A compound ask reaches Etix only when it names something to search, e.g. "anything on the family calendar this weekend, and are there tickets left for the jazz show at Middle C?" — the group answers its own canonical reads, then calls `etix_search` → `etix_get_venue` / `etix_get_event` for the named show.

## Acknowledgement of Terms

By using this MCP server, you acknowledge and agree to the following:

**1. This server uses your own etix.com session.** Every request is dispatched through your own browser tab via the ContextMint Bridge extension — your cookies, your TLS, your session.

**2. No public API.** Etix does not offer a public consumer API; this reads the website's own endpoints and pages. Etix may change them at any time.

**3. Use at your own discretion**, consistent with Etix's Terms of Use. This is an unofficial, AI-developed project with no affiliation to Etix.
