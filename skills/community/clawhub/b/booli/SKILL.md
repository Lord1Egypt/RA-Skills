---
name: booli
description: >-
  Search and analyse Swedish real estate on booli.se — active for-sale
  listings, sold prices (slutpriser), area resolution, and market
  statistics. Use when the user asks about Swedish property, Booli,
  bostäder, lägenheter, villor, or slutpriser.
---

# Booli (booli.se)

Tools for the Swedish property portal Booli, reading its consumer GraphQL
API. Money is in **SEK**, areas in **m²**, rooms as a number.

<!-- fleet:setup -->
## Setup

### Hosted (claude.ai connector)

Add `https://mcp.nullnet.app/c/<account>/booli/mcp` as a custom connector in claude.ai (Settings → Connectors), with your mcp-host account name for `<account>`. Nothing runs on your machine, but your browser does: the hosted server reaches Booli through your signed-in tab, so the ContextMint Bridge steps below still apply.

### Local (Claude Code, Claude Desktop, any MCP client)

Claude Desktop: install the `.mcpb` from the [releases](https://github.com/chrischall/booli-mcp/releases).

Anywhere else, add it to `.mcp.json` in your project (or `~/.claude.json`):

```json
{
  "mcpServers": {
    "booli": {
      "command": "npx",
      "args": ["-y", "@chrischall/booli-mcp"]
    }
  }
}
```

| Variable | Required | What |
| --- | --- | --- |
| `BOOLI_TRANSPORT` | no | Optional. Selects the path: auto (default — direct fetch first, browser-bridge fallback when walled), fetchproxy (always the bridge), or direct. |
| `BOOLI_WS_PORT` | no | Optional. Overrides the bridge WebSocket port for this server only; leave blank to use the fleet-wide port (FETCHPROXY_WS_PORT, else 37149). |
| `FETCHPROXY_WS_PORT` | no | Optional. The fleet-wide bridge port every fetchproxy server shares (default 37149); BOOLI_WS_PORT wins when both are set. Leave blank. |
| `FETCHPROXY_WS_HOST` | no | Optional. Bind interface for the bridge, a literal IP only (anything else is ignored); default 127.0.0.1. Keep on loopback — it exists for a hosted child in its own network namespace. Leave blank. |
| `FETCHPROXY_IDENTITY_DIR` | no | Optional. Where to store the long-term bridge identity keypair, an absolute path only (anything else is ignored); default ~/.fetchproxy/identity/. Exists for a host that runs a separate child per caller. Leave blank. |

### Browser bridge (ContextMint Bridge)

Booli is reached through your own signed-in browser tab, so it needs the **ContextMint Bridge** extension (the renamed fetchproxy extension, same maintainer):

- **Install:** the Chrome Web Store and App Store listings (both as ContextMint Bridge) are not public yet. Until they are, install a build from [nullnet-app/contextmint-bridge releases](https://github.com/nullnet-app/contextmint-bridge/releases): for Chrome, verify the zip with `shasum -a 256 -c contextmint-bridge-chrome-<version>.zip.sha256` and load it unpacked (`chrome://extensions` → Developer mode → Load unpacked); for Safari, follow the bridge repo's README.
- **Sign in** to Booli in that browser and leave a tab open.
- **Pair once:** the first call prints an 8-digit pair code (`NNNN-NNNN`); check it matches the extension popup and approve. The approval persists.
- **Two browsers with the extension?** The other one prints a fresh pair code on every call while the call still succeeds. Do not approve those codes.
<!-- /fleet:setup -->

### Booli specifics

booli.se is behind a Cloudflare bot wall that blocks server-side requests,
so booli-mcp falls back to routing each query through **your own www.booli.se
browser tab** via the ContextMint Bridge. No Booli login is needed — just a
normal, Cloudflare-cleared page view in a tab you keep open.

- `BOOLI_TRANSPORT` picks the path: `auto` (default — tries a direct fetch
  first, falls back to the bridge when walled), `fetchproxy` (always the
  bridge), `direct` (fail if walled).
- Run `booli_healthcheck` to confirm the path is working.

## Start with an area

Booli's searches scope by a numeric **area id**, not a place name. Resolve
first, or pass a free-text `location` and the search tools resolve the top
hit for you.

1. `booli_search_areas` — `{ query: "Nacka" }` → areas with `area_id` and
   `display_name`. Pass an `area_id` into the search tools.

## For-sale listings

- `booli_search_listings` — search active listings by `area_id` or
  free-text `location`, plus optional `min_list_price`/`max_list_price`
  (SEK), `min_list_sqm_price`/`max_list_sqm_price`, `min_rooms`/`max_rooms`,
  `min_living_area`/`max_living_area` (m²), `min_plot_area`/`max_plot_area`,
  `object_type` (comma-separated: Lägenhet, Villa, Kedjehus-Parhus-Radhus,
  Fritidshus, Gård, Tomt/Mark), `min_construction_year`/`max_construction_year`,
  `is_new_construction`, `sort` + `ascending`. Paginated by `page` — check
  `total_count`/`pages`. Returns slim summaries by default (`view: "full"`
  for full raw records).
- `booli_get_listing` — full detail for one property by its **residence id**
  (the number in a booli.se/bostad/<id> URL, or a result's `residence_id`).
  Works for both active and sold properties.

## Sold prices (slutpriser) — the comparables

- `booli_search_sold` — sold properties with the achieved **sold price**,
  **sold date**, and **over/under-asking %**. Same scope/filters as the
  for-sale search, plus `min_sold_price`/`max_sold_price`,
  `min_sold_sqm_price`/`max_sold_sqm_price`, and `min_sold_date`/`max_sold_date`
  (YYYYMMDD). `sort` also accepts `soldDate`/`soldPrice`; the default is
  `soldDate` descending (most recent sales first), as for `booli_market_stats`.
- `booli_market_stats` — median/average sold price, price per m², and
  average over/under-asking % for an area (same filters as the sold
  search, over ONE page — `page`/`pages` say which; `total_count` is the
  whole matching set, not the sample). `sample_size` is the rows on the page
  and `sold_price_count`/`price_per_sqm_count`/`price_change_count` the rows
  behind each metric — check them before trusting a thin median.

<!-- fleet:context-groups -->
## In context groups

Booli is a member of the **home** group (mcp-host context groups): 5 of 6 tools carry `_meta.mint`; `booli_healthcheck` carries none.

- Nothing here answers **what's new** or **what's due** or **what's on**.
- Every other hinted tool, by intent:
  - **lookup:** `booli_search_areas`, `booli_search_listings`, `booli_get_listing`, `booli_search_sold`, `booli_market_stats`
- **Browser-bridged:** every call rides your signed-in tab through the ContextMint Bridge, so when the browser is closed (or the extension is not connected) the group answers that Booli needs your browser open, rather than an empty list.
<!-- /fleet:context-groups -->

Booli has no canonical read: it has no account, so there is nothing of yours
to list (no saved homes or watched areas, so no subject), and every search
needs a place first. A group ask like "what's new at home?" passes Booli by;
it joins when the ask names a place — "…and what have 3-room flats in Nacka
sold for lately?" reaches `booli_search_sold`, and "homes for sale in
Södermalm" reaches `booli_search_listings`.

## Diagnostics

- `booli_healthcheck` — one-call probe of the data path (direct or bridge).

All tools are read-only.
