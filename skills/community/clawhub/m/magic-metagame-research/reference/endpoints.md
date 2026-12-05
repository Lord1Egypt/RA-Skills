# magic-metagame-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**6 endpoints across 1 platform group(s).**

## MTGGoldfish (6)

### `mtggoldfish_archetype`

- **HTTP:** `GET /mtggoldfish/archetype`
- **What:** Get an MTGGoldfish archetype. Returns one archetype: its representative decklist (main deck and sideboard), the event, placement, source and date it came from, paper and MTGO deck prices, the card breakdown (average copies and share of decks for each card) and the archetype's recent tournament decks.
- **Params:** `archetype` (string, **required**) — Archetype slug or numeric id from /mtggoldfish/metagame or /mtggoldfish/card-decks

### `mtggoldfish_deck`

- **HTTP:** `GET /mtggoldfish/deck`
- **What:** Get an MTGGoldfish decklist. Returns one deck's full list by numeric deck id: every card with quantity, section (main, sideboard, commander, companion), card type group, per-copy price and printing link, the deck's total price in the selected tab and Arena wildcard needs.
- **Params:** `id` (string, **required**) — Numeric deck id from tournament, archetype or deck-search results; `type` (string, optional) — Price tab; defaults to paper

### `mtggoldfish_filters`

- **HTTP:** `GET /mtggoldfish/filters`
- **What:** List MTGGoldfish filter values. Returns every accepted enum value of the MTGGoldfish routes: metagame, staples, tournament, deck-search and card-deck formats, staple categories, deck-search sources and boards, price and deck types, movers scopes, directions and periods, price lists, price indexes and price-history kinds. Set slugs and codes come from /mtggoldfish/sets.
- **Params:** _none_

### `mtggoldfish_metagame`

- **HTTP:** `GET /mtggoldfish/metagame`
- **What:** Get an MTGGoldfish format metagame. Returns one Magic: The Gathering format's metagame breakdown from MTGGoldfish: every archetype with its meta share, deck count, key cards, colors and paper (USD) and MTGO (tix) deck price, over MTGGoldfish's default 30-day window. Follow has_more with page.
- **Params:** `format` (string, **required**) — Metagame format; `page` (integer, optional) — Page, 1-500; defaults to 1

### `mtggoldfish_tournament`

- **HTTP:** `GET /mtggoldfish/tournament`
- **What:** Get an MTGGoldfish tournament. Returns one tournament's results: format, date and source, standings with place, deck id, archetype, colors, pilot and paper/MTGO deck prices, the archetype breakdown and the most played cards, creatures, spells and lands.
- **Params:** `id` (string, **required**) — Tournament id or slug from /mtggoldfish/tournaments

### `mtggoldfish_tournaments`

- **HTTP:** `GET /mtggoldfish/tournaments`
- **What:** Search MTGGoldfish tournaments. Searches MTGGoldfish's tournament results by name, format and date range and returns each event's id, name, date, format and decklist count. Follow has_more with page.
- **Params:** `date_from` (string, optional) — Start date YYYY-MM-DD; defaults to 14 days before date_to; `date_to` (string, optional) — End date YYYY-MM-DD; defaults to today; `format` (string, optional) — Tournament format; `name` (string, optional) — Event name contains, up to 120 characters; `page` (integer, optional) — Page, 1-500; defaults to 1
