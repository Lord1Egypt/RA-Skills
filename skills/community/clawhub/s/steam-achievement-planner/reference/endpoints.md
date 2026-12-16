# steam-achievement-planner — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**4 endpoints across 1 platform group(s).**

## Steam (4)

### `steam_achievements`

- **HTTP:** `GET /steam/achievements`
- **What:** Get global achievement completion percentages for a Steam app. Returns the global unlock percentage for each of an app's achievements, sorted most-unlocked first. Apps without global achievement stats return an empty list.
- **Params:** `appid` (string, **required**) — Numeric Steam app id

### `steam_guide`

- **HTTP:** `GET /steam/guides/{id}`
- **What:** Get a public Steam Community Guide. Returns a public web guide's title, author, rendered description, sections, tags, and page metadata from its Steam Community page.
- **Params:** `id` (string, **required**) — Numeric Steam published guide id

### `steam_guides`

- **HTTP:** `GET /steam/guides`
- **What:** Browse public Steam Community Guides. Browses or searches one app's public Steam Guides page. An optional term is sent to Steam's searchText filter; sort, language, category, tag, page size, and pagination follow the public page.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `category` (array, optional) — Steam Guides category labels; repeat to select multiple; `language` (string, optional) — Steam Guides language value; `locale` (string, optional) — Steam Community interface locale; does not filter guide language; `page` (integer, optional) — Upstream page number; `page_size` (integer, optional) — Steam page-size option; the home sort may ignore it; `sort` (string, optional) — Steam browse sort; `tag` (array, optional) — App-specific guide tags or topics; repeat to select multiple, values discovered from /steam/guides/discovery; `term` (string, optional) — Optional search text passed to Steam's searchText filter

### `steam_search`

- **HTTP:** `GET /steam/search`
- **What:** Search the Steam store by title. Resolves a search term to Steam apps via the store typeahead (title, appid, price, platforms, metascore). Best for title -> appid lookup; returns roughly ten results. For faceted, paginated search use /steam/search/results.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code; `term` (string, **required**) — Search term
