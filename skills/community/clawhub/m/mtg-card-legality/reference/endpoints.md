# mtg-card-legality — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**2 endpoints across 1 platform group(s).**

## Scryfall (2)

### `scryfall_named`

- **HTTP:** `GET /scryfall/cards/named`
- **What:** Find a Scryfall card by name. Find one card by exact or fuzzy name. Supply exactly one of exact and fuzzy and optionally a set code to select a printing. Choose JSON for card details, plain text for readable rules text, or image for the selected printing image URL.
- **Params:** `exact` (string, optional) — Exact card name; `face` (string, optional) — Select the back of a double-faced card for image output. Omission selects the front; `format` (string, optional) — Choose JSON, plain text, or a card image URL; `fuzzy` (string, optional) — Partial or approximate card name; `pretty` (boolean, optional) — Indent the JSON response; `set` (string, optional) — Set code from the sets index; `version` (string, optional) — Select an image variant. The default is display

### `scryfall_rulings`

- **HTTP:** `GET /scryfall/cards/rulings`
- **What:** Get official rulings for a Scryfall card. Get a card ruling list using a Scryfall UUID, collector number plus set, or Multiverse, MTGO, or Arena ID. Each ruling carries its publication date, source, and comment. An empty list means the card has no rulings.
- **Params:** `collector_number` (string, optional) — Printing collector number as text, including any suffix; `id` (string, optional) — ID in the namespace selected by kind; `kind` (string, **required**) — Card identifier namespace for rulings; `pretty` (boolean, optional) — Indent the JSON response; `set` (string, optional) — Set code from the sets index
