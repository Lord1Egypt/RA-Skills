---
name: hemnet
description: >-
  Search and analyse Swedish real estate on hemnet.se — active for-sale
  listings, sold prices (slutpriser), full listing details, photos, market
  statistics, address resolution, and a Swedish mortgage calculator. Use
  when the user asks about Swedish property, Hemnet, bostäder, lägenheter,
  villor, or slutpriser.
---

# Hemnet (hemnet.se)

Tools for Sweden's largest property portal. All reads go through Hemnet's
public GraphQL API (no login, no configuration). Money is in **SEK**,
areas in **m²**, rooms as a number.

<!-- fleet:setup -->
## Setup

### Hosted (claude.ai connector)

Add `https://mcp.nullnet.app/c/<account>/hemnet/mcp` as a custom connector in claude.ai (Settings → Connectors), with your mcp-host account name for `<account>`. Nothing runs on your machine, but your browser may be needed: when Hemnet walls the hosted server's direct requests, it falls back to a Hemnet tab in your browser, so the ContextMint Bridge steps below still apply.

### Local (Claude Code, Claude Desktop, any MCP client)

Claude Desktop: install the `.mcpb` from the [releases](https://github.com/chrischall/hemnet-mcp/releases).

Anywhere else, add it to `.mcp.json` in your project (or `~/.claude.json`):

```json
{
  "mcpServers": {
    "hemnet": {
      "command": "npx",
      "args": ["-y", "hemnet-mcp"]
    }
  }
}
```

| Variable | Required | What |
| --- | --- | --- |
| `HEMNET_TRANSPORT` | no | Transport mode: `auto` (default) tries a direct anonymous fetch and switches to the ContextMint Bridge browser bridge when Hemnet serves a Cloudflare challenge; `direct` fails hard when walled; `fetchproxy` always uses the bridge. |
| `HEMNET_WS_PORT` | no | Localhost port of the fetchproxy concentrator the ContextMint Bridge extension connects to (default 37149). Every MCP on one machine shares it, so move it for all of them or not at all. |
| `FETCHPROXY_WS_HOST` | no | Bind interface for the fetchproxy concentrator, a literal IP only (default 127.0.0.1). Keep on loopback; it exists for hosted deployments that run each MCP in its own network namespace. |
| `FETCHPROXY_IDENTITY_DIR` | no | Absolute path where the fetchproxy long-term identity keypair is stored (default ~/.fetchproxy/identity/). |

### Browser bridge (ContextMint Bridge)

Hemnet is fetched directly first. Only when the site walls that request (a bot challenge) does the call go through a Hemnet tab in your own browser, which needs the **ContextMint Bridge** extension (the renamed fetchproxy extension, same maintainer). No sign-in is needed.

- **Install:** the Chrome Web Store and App Store listings (both as ContextMint Bridge) are not public yet. Until they are, install a build from [nullnet-app/contextmint-bridge releases](https://github.com/nullnet-app/contextmint-bridge/releases): for Chrome, verify the zip with `shasum -a 256 -c contextmint-bridge-chrome-<version>.zip.sha256` and load it unpacked (`chrome://extensions` → Developer mode → Load unpacked); for Safari, follow the bridge repo's README.
- **Open** a Hemnet tab in that browser when the bridge is needed; a normal page view is enough.
- **Pair once:** the first call prints an 8-digit pair code (`NNNN-NNNN`); check it matches the extension popup and approve. The approval persists.
- **Two browsers with the extension?** The other one prints a fresh pair code on every call while the call still succeeds. Do not approve those codes.
<!-- /fleet:setup -->

No Hemnet account or login is needed. The default transport (`auto`) tries
a direct anonymous fetch first and only rides the browser bridge when
Hemnet's Cloudflare wall refuses it; then any open www.hemnet.se tab (no
login, just a normal page view) is enough.

## Start with a location

Hemnet searches take numeric **location ids**, not place names. Resolve
first:

1. `hemnet_autocomplete_location` — `{ query: "Vasastan" }` →
   `{ location_id, full_name, parent_full_name }` hits.

Then pass a `location_id` into the search tools — or pass a free-text
`location` and the tool resolves the top hit for you.

## For-sale listings

- `hemnet_search_listings` — search by `location`/`location_ids` plus
  optional `price_min`/`price_max` (SEK), `rooms_min`/`rooms_max`,
  `living_area_min`/`living_area_max` (m²), `housing_form_groups`
  (`HOUSES`, `APARTMENTS`, `ROW_HOUSES`, `VACATION_HOMES`, `PLOTS`,
  `OTHERS`), `keywords`, `sort` (`NEWEST`/`OLDEST`).
- `hemnet_get_listing` — full detail by id or `/bostad/` URL: price, fee
  (avgift), yearly running costs, m², rooms, tenure, energy class,
  broker, description, status labels, coordinates, and photo URLs.
- `hemnet_get_listing_photos` — just the gallery URLs.
- `hemnet_compare_listings` — several listings at once (≤20).
- `hemnet_get_by_address` — resolve a street address (+ city/area) to a
  live listing. Scans up to 500 listings in the location; a miss with
  `truncated: true` is not definitive — add `price_min`/`price_max`.

## Sold prices (slutpriser) — Hemnet's signature dataset

- `hemnet_search_sold` — sold listings with achieved **final price**,
  the **asking price**, and the **over/under-asking %**. The comps for
  valuation.
- `hemnet_get_sold_listing` — full detail for one sold listing.
- `hemnet_get_market_stats` — median/average final price and price-per-m²
  for a location (accepts the same filters as the sold search). It
  aggregates the most recent `max_sales` sales (default 200, max 500;
  the old `limit` still works as an alias and `offset` is ignored), so
  compare `sampled_sales` with `total_matching_sales`, and check
  `sample_size` before trusting thin medians.

## Local calculation

- `hemnet_calculate_mortgage` — Swedish monthly cost (SEK): interest +
  mandated amortisation (amorteringskrav from LTV; rules as of 1 April
  2026, no debt-ratio rule) + BRF fee/operating cost, with both gross and
  after-tax (ränteavdrag) totals. Down payment defaults to the legal 10%
  minimum. No network.

<!-- fleet:context-groups -->
## In context groups

Hemnet is a member of the **home** group (mcp-host context groups): 10 of 11 tools carry `_meta.mint`; `hemnet_healthcheck` carries none.

- Nothing here answers **what's new** or **what's due** or **what's on**.
- Every other hinted tool, by intent:
  - **lookup:** `hemnet_autocomplete_location`, `hemnet_search_listings`, `hemnet_get_listing`, `hemnet_get_listing_photos`, `hemnet_search_sold`, `hemnet_get_sold_listing`, `hemnet_compare_listings`, `hemnet_get_by_address`, `hemnet_get_market_stats`
  - **other:** `hemnet_calculate_mortgage`
- **Browser bridge as a fallback:** calls go direct; only when Hemnet walls them do they ride a browser tab through the ContextMint Bridge, and then a closed browser (or an unconnected extension) makes the group answer that Hemnet needs your browser open, rather than an empty list.
<!-- /fleet:context-groups -->

There is no account, so nothing lists the person's homes or saved
searches, and every search needs a place the person names. A compound ask
("what's on at home, and anything new on Hemnet?") gets no Hemnet line from
the group's intent tools; ask a direct question with a place instead ("new
apartments for sale in Vasastan?", "what did villas sell for in Täby?"),
which the group routes to these lookups by their aliases (for sale, bostad,
slutpris, mortgage, …). The browser is needed only when Hemnet's Cloudflare
wall forces the bridge leg.

## Diagnostics

- `hemnet_healthcheck` — one-call check that the GraphQL endpoint is
  reachable.

## Notes

- Tenure: `Bostadsrätt` (co-op apartment, has a monthly `fee`/avgift),
  `Äganderätt` (owned house), `Hyresrätt` (rental).
- `price_per_sqm` is always derived when price + living area allow it,
  even when Hemnet omits it (common on houses).
- This project is developed and maintained by AI (Claude). Use within
  hemnet.se's terms of service.
