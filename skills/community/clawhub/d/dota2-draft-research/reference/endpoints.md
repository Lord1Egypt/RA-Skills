# dota2-draft-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**2 endpoints across 1 platform group(s).**

## OpenDota (2)

### `opendota_hero_matchups`

- **HTTP:** `GET /opendota/hero-matchups`
- **What:** OpenDota Dota 2 hero matchup records. Returns how often a hero faced each other hero in recent public games and how often it won, sorted by games played, with localized hero names and win-rate percentages. An unknown hero id returns not found.
- **Params:** `hero_id` (integer, **required**) — Positive hero ID from opendota-heroes

### `opendota_heroes`

- **HTTP:** `GET /opendota/heroes`
- **What:** OpenDota hero directory. Returns the live OpenDota hero lookup needed to resolve `hero_id` values in live and detailed match responses. It includes every current hero ID with its internal name, localized name, primary attribute (`agi`, `all`, `int`, or `str`) and attack type (`Melee` or `Ranged`).
- **Params:** _none_
