---
name: alltrails
description: This skill should be used when the user asks about AllTrails hiking/trail data. Triggers on phrases like "find trails near", "AllTrails", "trail details", "hike reviews", "trail conditions", "my saved trails", "trails I've completed", or any request involving hiking trails, trail search, reviews, photos, or a user's AllTrails lists and activity.
---

# alltrails-mcp

**Unofficial** MCP server for AllTrails — read-only access to trail search, details, reviews, photos, weather, and a signed-in user's saved lists / completed trails / activity feed.

> ⚠️ AllTrails has **no public API**. This server reverse-engineers the internal one used by alltrails.com, which is fronted by DataDome bot protection and governed by AllTrails' Terms of Service. It may break at any time, and automated use may violate their ToS. Use at your own discretion for your own account.

- **npm:** [npmjs.com/package/alltrails-mcp](https://www.npmjs.com/package/alltrails-mcp)
- **Source:** [github.com/chrischall/alltrails-mcp](https://github.com/chrischall/alltrails-mcp)

<!-- fleet:setup -->
## Setup

### Hosted (claude.ai connector)

Add `https://mcp.nullnet.app/c/<account>/alltrails/mcp` as a custom connector in claude.ai (Settings → Connectors), with your mcp-host account name for `<account>`. Nothing runs on your machine, but your browser does: the hosted server reaches AllTrails through your signed-in tab, so the ContextMint Bridge steps below still apply.

### Local (Claude Code, Claude Desktop, any MCP client)

Claude Desktop: install the `.mcpb` from the [releases](https://github.com/chrischall/alltrails-mcp/releases).

Anywhere else, add it to `.mcp.json` in your project (or `~/.claude.json`):

```json
{
  "mcpServers": {
    "alltrails": {
      "command": "npx",
      "args": ["-y", "alltrails-mcp"]
    }
  }
}
```

| Variable | Required | What |
| --- | --- | --- |
| `ALLTRAILS_USER_ID` | no | Optional numeric AllTrails user id for the per-user tools (saved lists, completed trails, activity feed). If omitted, those tools resolve the signed-in user via /api/alltrails/me. |
| `ALLTRAILS_REQUEST_TIMEOUT_MS` | no | Per-request timeout in ms (default 30000). |
| `ALLTRAILS_DEBUG_LOG` | no | 1/true/yes/on logs each request/response to stderr — method, path, status, response size, and a redacted 200-char request-body prefix (response bodies are never logged). |
| `ALLTRAILS_WS_PORT` | no | fetchproxy concentrator port (default 37149, shared by the whole fetchproxy fleet — override only for local dev/tests). |
| `ALLTRAILS_LOCALE` | no | Overrides the x-language-locale request header (default "en-US"). |
| `ALLTRAILS_CALLER` | no | Overrides the x-at-caller request header (default "Mugen"). |

### Browser bridge (ContextMint Bridge)

AllTrails is reached through your own signed-in browser tab, so it needs the **ContextMint Bridge** extension (the renamed fetchproxy extension, same maintainer):

- **Install:** the Chrome Web Store and App Store listings (both as ContextMint Bridge) are not public yet. Until they are, install a build from [nullnet-app/contextmint-bridge releases](https://github.com/nullnet-app/contextmint-bridge/releases): for Chrome, verify the zip with `shasum -a 256 -c contextmint-bridge-chrome-<version>.zip.sha256` and load it unpacked (`chrome://extensions` → Developer mode → Load unpacked); for Safari, follow the bridge repo's README.
- **Sign in** to AllTrails in that browser and leave a tab open.
- **Pair once:** the first call prints an 8-digit pair code (`NNNN-NNNN`); check it matches the extension popup and approve. The approval persists.
- **Two browsers with the extension?** The other one prints a fresh pair code on every call while the call still succeeds. Do not approve those codes.
<!-- /fleet:setup -->

Every API request runs as a same-origin fetch inside your signed-in alltrails.com tab — DataDome fingerprints Node-originated requests, so there is no stored-cookie mode. The `x-at-key` app key is never stored in code or config: it is captured live from the tab's own API traffic and held in memory only.

## Tools

### `view` — slim by default

Every tool marked `view?` below answers in one of two shapes, and the cheap one
is what you get for free:

- **`view: "compact"` (the default)** — a slim projection of just the fields
  you act on. Each tool's row says exactly which.
- **`view: "full"`** — AllTrails' whole untouched record.

You do not pass anything to get the compact answer. Reach for `view: "full"`
only when you need a field the projection drops — most often route geometry
from `alltrails_get_trail`.

**`view` is not `detail`.** `alltrails_get_trail` also takes a `detail`
(`basic`/`medium`/`offline`) argument, and that one is forwarded to AllTrails —
it decides what the API sends *us*. `view` decides what we hand back to you.
Full route geometry needs **both**: `detail: "offline"` to fetch it and
`view: "full"` to keep it.

### Discovery (still routed through the signed-in fetchproxy bridge)
| Tool | Notes |
|------|-------|
| `alltrails_search(query?, types?, lat?, lng?, limit?, view?)` | Search AllTrails by name. A free-text `query` uses the same suggestions endpoint as the alltrails.com search box (good relevance; may mix record types — pass `types: ["trail"]` for trails only). `lat`/`lng` are ignored by the API (results carry an implicit account/IP geo bias). Returns slim per-result summaries capped at `limit` by default; `view: "full"` returns AllTrails' whole records. This is the way to find trails in/near a place. |
| `alltrails_resolve_location(query, kinds?, limit?)` | Resolve a place name to AllTrails location records — `country`/`state`/`city`/`area`/`poi` — each with `{ name, kind, id, slug, latitude, longitude, region, country, label }`. Good for disambiguating (which "Oregon"?) or getting a place's coordinates/slug. |

### Trail detail
| Tool | Notes |
|------|-------|
| `alltrails_get_trail(trailId, detail?, view?)` | Trail details. `detail`: `basic` \| `medium` (default) \| `offline` (includes route geometry) — this one goes to AllTrails. Returns a slim projection by default (name, overview, length in m+mi, elevation gain in m+ft, difficulty, rating, route type, location); `view: "full"` returns the whole record, route geometry included. |
| `alltrails_get_trail_reviews(trailId, limit?, view?)` | User reviews (default limit 20). Returns just `{ user, rating, comment }` per review, under `{ count, reviews }`, by default; `view: "full"` returns AllTrails' whole review records. |
| `alltrails_get_trail_photos(trailId, view?)` | Trail photos. Returns `{ id, title, likeCount, user, uploadedAt, url }` per photo, under `{ count, photos }`, by default — `url` serves the actual image and is derived by the projection, so it is **not** in the `view: "full"` record. |
| `alltrails_get_trail_gpx(trailId)` | Export the trail's route as a GPX 1.1 document (track points with per-point elevation) — save to `.gpx` or import into nav apps. |
| `alltrails_get_trail_weather(trailId)` | Weather overview for the trail. |

### Per-user (requires a signed-in session)
| Tool | Notes |
|------|-------|
| `alltrails_get_profile(view?)` | The signed-in user's profile (`/api/alltrails/me`), projected to identity fields `{ id, username, slug, firstName, lastName, location, isPro }` by default; `view: "full"` returns the whole record (email, settings). |
| `alltrails_list_user_lists(userId?, view?)` | Saved lists / favorites as `{ count, lists: [{ id, name, itemCount, visibility }] }` by default. Defaults to the signed-in user. |
| `alltrails_get_list_items(listId, view?)` | The trails saved in a list, by list id (from `list_user_lists`, or a public `list` record from `search`). Items are **sparse references** — each is `{ trailId, type, order, notes, addedAt }`; hydrate details with `get_trail`. By default the items are projected to those five fields and sorted by the curator's `order`; `view: "full"` returns the whole records, in the order AllTrails sent them. |
| `alltrails_list_completed_trails(userId?, view?)` | Trails marked completed, as `{ count, trails }` in the slim search-trail shape by default. Defaults to the signed-in user. |
| `alltrails_get_activity_feed(userId?, feed?, maxItems?, cursor?, view?)` | Activity feed. Without `feed` it returns the feed **directory** (just `{ name, displayName }` per feed by default); pass `feed`: `local` (nearby activity) \| `timeline` (people you follow) \| `personal` (own posts) for the actual items. Paginate with `cursor` (from `nextCursor`). Items are projected to `{ type, timestamp, user, trail, activity stats, review }` by default; `view: "full"` returns AllTrails' whole records; `view: "brief"` returns one line per item (`who: what — <YYYY-MM-DD> — recorded/reviewed/…`) inside the untrusted-data envelope, with `-- none` / `-- more` notes, and reads `timeline` when no `feed` is named. |

`userId` defaults to the signed-in user (resolved via `/api/alltrails/me`, or `ALLTRAILS_USER_ID`).

### Diagnostics
| Tool | Notes |
|------|-------|
| `alltrails_healthcheck` | Round-trips a probe through the fetchproxy bridge and reports role/port/timing plus a hint distinguishing "bridge never came up" from "extension not connected" from "AllTrails-side problem". Call it when a real tool fails. |

<!-- fleet:context-groups -->
## In context groups

AllTrails is a member of the **travel** group (mcp-host context groups): 12 of 13 tools carry `_meta.mint`; `alltrails_healthcheck` carries none.

- **Canonical read:** `alltrails_get_activity_feed` answers **what's new**.
- Nothing here answers **what's due** or **what's on**.
- Every other hinted tool, by intent:
  - **lookup:** `alltrails_get_trail`, `alltrails_get_trail_reviews`, `alltrails_get_trail_photos`, `alltrails_get_trail_gpx`, `alltrails_get_trail_weather`, `alltrails_search`, `alltrails_resolve_location`, `alltrails_get_profile`, `alltrails_list_user_lists`, `alltrails_get_list_items`, `alltrails_list_completed_trails`
- **Browser-bridged:** every call rides your signed-in tab through the ContextMint Bridge, so when the browser is closed (or the extension is not connected) the group answers that AllTrails needs your browser open, rather than an empty list.
<!-- /fleet:context-groups -->

The canonical feed read takes `view: "brief"`; with no `feed` named it reads the timeline of people you follow. It has no `subject` — AllTrails has no listable set of the person's subjects (no children, properties or accounts) — and no `when`, as the feed takes no date range. The lookups carry the words people say (`hike`, `trailhead`, `weather`, `saved trails`, …) as aliases. There are no writes.

A compound ask looks like "anything new from my hiking friends, and what's on at the park this weekend?" — the group calls the feed in `brief` beside the other travel members and merges the lines. The brief lines arrive inside the untrusted-data envelope (`data: string[]` — the feed is written by other AllTrails members), with `-- none` for an empty feed and `-- more` when AllTrails reports another page.

## Workflows

**Find a trail and read reviews:**
1. `alltrails_search(query: "angels landing", types: ["trail"])` → pick a trail id
2. `alltrails_get_trail(trailId)` → details
3. `alltrails_get_trail_reviews(trailId)` → what hikers say

**Review your own hiking history:**
1. `alltrails_get_profile` → confirm you're signed in
2. `alltrails_list_completed_trails()` / `alltrails_list_user_lists()`

## Caution

- All tools are **read-only** — this server never writes to AllTrails.
- Compact summaries include both metric and imperial fields (`lengthMeters`/`lengthMiles`, `elevationGainMeters`/`elevationGainFeet`) — no unit conversion needed.
- A `403` usually means the tab isn't signed in — sign into alltrails.com in an open tab and retry. An "AllTrails bridge:" error means the bridge itself failed — run `alltrails_healthcheck`. A key-capture stall means the tab is idle — re-run the tool and reload a www.alltrails.com tab **while it is running**, since the key is read off a request made during the call and refreshing beforehand is not seen.
- Trail/user ids are numeric strings as they appear in AllTrails URLs.
