---
name: booli-fpx
description: >-
  Query booli.se (Swedish property portal) from a shell with the fpx CLI
  (@fetchproxy/cli) instead of running the booli-mcp server — resolve areas,
  search for-sale and sold listings (slutpriser), and read property detail via
  one-shot GraphQL calls through a signed-in browser tab. Use when you want
  Booli data without the MCP, in a script, or on a machine where the MCP isn't
  installed.
---

# Booli via fpx (no MCP)

Booli fronts `www.booli.se` — including `/graphql` — with a Cloudflare managed
challenge that 403s any plain `curl`/Node request. `fpx` routes the request
through the user's own signed-in browser tab (the ContextMint Bridge extension),
which has already cleared the challenge, so the same anonymous GraphQL query
succeeds. No Booli login is needed — just a normal open tab.

This is the same data the `booli_*` MCP tools return (money in **SEK**, areas
in **m²**, rooms as a number), reached with one CLI call instead of a running
server.

## One-time setup

The shared fpx setup — installing the CLI and the ContextMint Bridge
extension, pairing (an 8-digit `XXXX-XXXX` code), exit codes, and what
`fpx health` can and cannot see — is in
[`references/fpx-setup.md`](references/fpx-setup.md), copied from
`@fetchproxy/cli`'s `skill-reference/SETUP.md`. The Booli-specific part:

```sh
fpx profile add booli --domain booli.se       # only the fetch capability is needed
fpx pair -p booli --subdomain www             # approve the pair code in ContextMint Bridge
```

Keep an open `www.booli.se` tab (no Booli login needed) and allow the
extension on `booli.se`. Pairing persists — after the first approval every
later `fpx` call reuses it.

## Core call

Every query is a POST of `{"query": "...", "variables": {...}}` to the GraphQL
endpoint. Write the body to a file (a heredoc avoids shell-quoting the GraphQL
string), then send it so stdout is the GraphQL JSON, ready for `jq`:

```sh
cat > /tmp/bq.json <<'JSON'
{ "query": "…", "variables": { … } }
JSON
fpx post-json 'https://www.booli.se/graphql' @/tmp/bq.json -p booli | jq '.data'
```

Ready-to-run query bodies (area lookup, for-sale search, sold search, property
detail) with `jq` recipes are in `references/graphql-queries.md`. Exhaustive
field lists live in the repo at `src/graphql.ts` — the operations here are
compact, live-verified subsets.

## The one rule: resolve the area first

Booli searches take a numeric **area id** (`areaId`), never a place name.
Always resolve the name first, take the `id`, then search:

```sh
printf '{"query":"query($s:String!){areaSuggestionSearch(search:$s){suggestions{id displayName}}}","variables":{"s":"Nacka"}}' > /tmp/a.json
fpx post-json 'https://www.booli.se/graphql' @/tmp/a.json -p booli \
  | jq -r '.data.areaSuggestionSearch.suggestions[] | "\(.id)\t\(.displayName)"'
# 76      Nacka kommun
```

Pass that `id` as the search input's `areaId` (a string). The `SearchRequest`
input needs `areaId`, `page` (1-based), `ascending`, `excludeAncestors: true`,
`facets: []`, `filters: [{key,value}]`, and `sort` (`""` = newest). Filters
reuse the same keys the MCP does (`minRooms`, `maxListPrice`, `objectType`, …).

## Exit codes (Booli specifics)

The full table is in `references/fpx-setup.md`. For Booli:

- `0` with a GraphQL `errors` array is still possible — check `jq '.errors // empty'`.
- `2` — run `fpx pair -p booli --subdomain www` and confirm a `www.booli.se` tab is open.
- `3` — the tab hasn't cleared Cloudflare: open/refresh a `www.booli.se` tab and retry.

## Notes

- Anonymous reads only — the same public GraphQL surface as the MCP; no account
  data. Stay within booli.se's terms.
- When a call fails, `fpx pair -p booli --subdomain www` is the real round-trip
  check; `fpx health` never connects to the bridge (see `references/fpx-setup.md`).
- Property detail is keyed by **residence id** — the number in a
  `/bostad/<id>` URL, which is a search result's `url` field, **not** `booliId`.
- This project is developed and maintained by AI (Claude).
