---
name: eventbrite
description: "Query eventbrite.com from a shell — your tickets/orders, your organizations' events and attendees via the documented token API (curl), and public event discovery/search via the fpx browser bridge (the search API is WAF-walled and absent from the documented API). Use when you want Eventbrite data without an MCP server, in a script, or one-shot."
---

# Eventbrite access (curl + fpx)

Two surfaces, two tools — match the tool to reachability:

1. **Documented API `https://www.eventbriteapi.com/v3`** — reachable
   server-side with a personal OAuth token. Use plain `curl`. Covers your
   identity, your orders/tickets, organizations you own (events, attendees,
   orders), and any event **by id**. It has **no public event search** —
   Eventbrite removed it from the documented API in 2019.
2. **Consumer site API `https://www.eventbrite.com/api/v3/destination/…`** —
   WAF-blocked for any server-side client (returns an HTML "Whoops!" page).
   Public event **search/discovery** lives only here, so those calls route
   through the user's signed-in browser tab with `fpx`.

## One-time setup

**Token (curl surface):** create a private token at
<https://www.eventbrite.com/platform/api-keys> (free for any Eventbrite
account) and export it as `EVENTBRITE_TOKEN`.

**Bridge (fpx surface):** install `fpx` and the ContextMint Bridge
extension, then pair, as `references/fpx-setup.md` describes (the shared
setup text shipped in `@fetchproxy/cli`; don't edit the copy, refresh it from
the CLI). The Eventbrite-specific part:

```sh
fpx profile add eventbrite --domain eventbrite.com
fpx profile declare eventbrite --cookie csrftoken   # the search POST's CSRF cookie; declare BEFORE pairing
fpx pair -p eventbrite --subdomain www              # 8-digit pair code → approve in the ContextMint Bridge popup
```

Keep an eventbrite.com tab open (signed in for account data).

## Core calls

Token surface — every request is:

```sh
curl -sS "https://www.eventbriteapi.com/v3/users/me/" \
  -H "Authorization: Bearer $EVENTBRITE_TOKEN" | jq
```

Bridge surface — stdout is data only, ready for `jq`:

```sh
fpx get 'https://www.eventbrite.com/api/v3/destination/events/?event_ids=<id>&expand=event_sales_status,primary_venue' \
  -p eventbrite | jq '.events[0]'
```

Ready-to-run request bodies and `jq` recipes: `references/token-api.md`
(curl surface) and `references/discovery-api.md` (fpx surface, incl. event
search). Read the relevant reference before composing a call — the search
body shape and the resolve-location-first rule live there.

## Rules

- **Resolve places before searching**: destination search takes place ids,
  not free-text locations — autocomplete first (see `discovery-api.md`).
- **Pagination**: v3 responses carry a `pagination` envelope; loop with
  `?continuation=<token>` while `has_more_items` is true.
- **fpx exit codes** (full table in `references/fpx-setup.md`): `2` bridge
  (pair/approve in ContextMint Bridge, or open an eventbrite.com tab), `3` bot
  wall (refresh a signed-in eventbrite.com tab), `4` upstream non-2xx.
- **Read-only**: these recipes only read data. The documented API supports
  organizer writes (create/update events etc.) but they are out of scope
  here — don't improvise write calls from this skill.
- Never log or commit the token or captured cookies.

## In context groups

When this server is hosted as the `eventbrite` MCP (mcp-host context groups),
every tool sits in the **family** group:

- **Canonical read:** `eb_my_orders` answers "what's on?" — the signed-in
  account's upcoming ticket orders. With `view: "brief"` it answers one line
  per order (`event name — start date (YYYY-MM-DD) or "no date" — order status`) inside the
  untrusted-data envelope (an event name starting with `-- ` or `\` gets
  one leading `\`, so it never reads as a note), `-- none` when there is
  nothing, and
  `-- N of M shown` / `-- more` when the page is partial, followed by
  `-- next: continuation=<token>` — pass that token back as `continuation`
  for the next page. No subject (one
  token is one account).
- **Date range:** it is a *ranged* read. `start` / `end` (`YYYY-MM-DD`, both
  inclusive, either optional) keep the orders whose event starts in the range,
  on the date the line prints; an event that began earlier and is still
  running is not in it. Eventbrite filters orders by upcoming/past only, so
  the tool reads the pages itself, up to 10 per call. If that was not all, it
  ends with `-- more` and the `-- next:` token; pass the token with the same
  dates. Orders with no event date are counted in one note
  (`-- 2 orders with no event date not shown`).
- **Nothing answers what's-new or what's-due**; every other tool is a
  `lookup` (events, venues, organizers, organization reports, event search).
- **A compound ask** looks like "what tickets do we have coming up … and
  anything due at school?" — the family group answers the first half from
  `eb_my_orders`, the school group the second.
- **Browser:** the canonical read uses `EVENTBRITE_TOKEN` and never needs a
  browser. Only event discovery falls back to the browser bridge when no token
  is configured; there, the group answers "needs your browser open" when the
  signed-in eventbrite.com tab is not.
