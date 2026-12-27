---
name: hemnet-fpx
description: >-
  Query hemnet.se (Swedish property portal) from a shell with the fpx CLI
  (@fetchproxy/cli) instead of running the hemnet-mcp server — resolve
  locations, search for-sale and sold listings, and read listing detail via
  one-shot GraphQL calls through a signed-in browser tab. Use when you want
  Hemnet data without the MCP, in a script, or on a machine where the MCP
  isn't installed.
---

# Hemnet via fpx (no MCP)

Hemnet fronts `www.hemnet.se` — including `/graphql` — with a Cloudflare
managed challenge that 403s any plain `curl`/Node request. `fpx` routes the
request through the user's own signed-in browser tab (the ContextMint Bridge
extension), which has already cleared the challenge, so the same anonymous
GraphQL query succeeds. No Hemnet login is needed — just a normal open tab.

This is the same data the `hemnet_*` MCP tools return (money in **SEK**
strings, areas in **m²**), reached with one CLI call instead of a running
server.

## One-time setup

Install `fpx`, the ContextMint Bridge extension, pairing, exit codes and
troubleshooting are the shared fpx setup in `references/SETUP.md` (copied
verbatim from `@fetchproxy/cli` 3.9.0; refresh it from the CLI version you
use, never edit it by hand). The Hemnet-specific lines:

```sh
fpx profile add hemnet --domain hemnet.se    # only the fetch capability is needed
fpx pair -p hemnet --subdomain www           # 8-digit pair code → approve in ContextMint Bridge
```

Keep an open `www.hemnet.se` tab (no login needed) and allow `hemnet.se` in
the extension's site access. Pairing persists: after the first approval
every later `fpx` call reuses it.

## Core call

Every query is a POST of `{"query": "...", "variables": {...}}` to the
GraphQL endpoint. Send the body raw (no `--json`) so stdout is the GraphQL
JSON, ready for `jq`:

```sh
fpx post-json 'https://www.hemnet.se/graphql' @query.json -p hemnet \
  | jq '.data'
```

`@file` reads the body from a file; a literal `'{...}'` string works too but
shell-quoting the embedded query is fiddly — prefer a heredoc into a file.

Ready-to-run query bodies (autocomplete, for-sale search, listing detail,
sold search) with jq recipes are in `references/graphql-queries.md`. Exhaustive
field lists live in the repo at `src/graphql.ts` — the operations here are
compact, live-verified subsets.

## The one rule: resolve the location first

Hemnet searches take numeric **location ids**, never place names. Always
autocomplete first, take the `locationId`, then search:

```sh
printf '{"query":"query($q:String!,$l:Int!){autocompleteLocations(query:$q,limit:$l){hits{locationId fullName parentFullName}}}","variables":{"q":"Höllviken","l":3}}' > /tmp/q.json
fpx post-json 'https://www.hemnet.se/graphql' @/tmp/q.json -p hemnet \
  | jq -r '.data.autocompleteLocations.hits[] | "\(.locationId)\t\(.fullName)"'
# 898675  Höllviken tätort
```

## Exit codes: what they mean for Hemnet

The full table is in `references/SETUP.md`. For Hemnet:

- `0`: a GraphQL `errors` array can still ride in a `0` body, so check it.
- `2`: bridge unavailable → run `fpx pair -p hemnet --subdomain www` and
  confirm a `www.hemnet.se` tab is open.
- `3`: the tab hasn't cleared Cloudflare → open or refresh a
  `www.hemnet.se` tab and retry.
- `4`: upstream non-2xx from Hemnet.

## Notes

- Anonymous reads only — this touches the same public GraphQL surface as the
  MCP; no account data. Stay within hemnet.se's terms.
- When a call fails, `fpx pair -p hemnet --subdomain www` makes a real
  round trip and says which part is missing. `fpx health` never connects
  to the bridge, so it cannot tell you (see `references/SETUP.md` §5).
- This project is developed and maintained by AI (Claude).
