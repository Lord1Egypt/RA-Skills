# pokemon-go-event-planner — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**4 endpoints across 1 platform group(s).**

## Serebii (4)

### `serebii_pokemongo_event_categories`

- **HTTP:** `GET /serebii/pokemongo/event-categories`
- **What:** List Serebii Pokémon GO event category pages. Returns the nine native event category pages linked from the Pokémon GO event index.
- **Params:** _none_

### `serebii_pokemongo_event_detail_global`

- **HTTP:** `GET /serebii/pokemongo/events/{filename}`
- **What:** Get a Serebii Pokémon GO global event page. Returns the public tables from one native Global Events detail page. Linked pages and media are not fetched.
- **Params:** `filename` (string, **required**) — Native event page filename returned by the Global Events list

### `serebii_pokemongo_events`

- **HTTP:** `GET /serebii/pokemongo/events`
- **What:** List events from a Serebii Pokémon GO category page. Returns the rows from one native Serebii Pokémon GO event category page, preserving source order and date labels.
- **Params:** `category` (string, **required**) — Native event page filename from event-categories

### `serebii_pokemongo_raid_bosses`

- **HTTP:** `GET /serebii/pokemongo/raid-bosses`
- **What:** Read Serebii Pokémon GO current raid bosses. Returns every native current boss table from raidbattles.shtml, preserving source tier headings, duration text, Pokémon identities, type links, shiny labels and published CP/capture values. Dates and values remain publisher strings; no timezone, future availability or local CP calculation is inferred. Illustration tables, editorial prose and media downloads are excluded. Takes no query parameters.
- **Params:** _none_
