# pokemon-team-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**6 endpoints across 1 platform group(s).**

## Serebii (6)

### `serebii_abilitydex_ability`

- **HTTP:** `GET /serebii/abilitydex/ability`
- **What:** Read a Serebii AbilityDex page. Returns one ability page as its data tables in source order: names, game text, in-depth effect, overworld effect and the Pokémon that have the ability. Each table keeps its title, cell text, links and image alt text.
- **Params:** `ability` (string, **required**) — Ability id from serebii-abilitydex-ability-list, for example static

### `serebii_abilitydex_ability_list`

- **HTTP:** `GET /serebii/abilitydex/ability-list`
- **What:** List the abilities in Serebii's AbilityDex. Returns every ability id linked from Serebii's AbilityDex index, grouped by its A-L and M-Z menus, plus the distinct ids. Each id is the input for serebii-abilitydex-ability. Takes no query parameters.
- **Params:** _none_

### `serebii_attackdex_move`

- **HTTP:** `GET /serebii/attackdex/move`
- **What:** Read a Serebii AttackDex move page. Returns one move page of a Serebii AttackDex edition as its data tables in source order: names, battle type, category, power, accuracy, PP, effect, move flags, game-specific data and the Pokémon that learn it by level up, TM, egg or tutor. Each table keeps its title, section, cell text, links and image alt text.
- **Params:** `edition` (string, **required**) — AttackDex edition (generation); `move` (string, **required**) — Move id from serebii-attackdex-move-list, for example thunderbolt

### `serebii_attackdex_move_list`

- **HTTP:** `GET /serebii/attackdex/move-list`
- **What:** List the moves in a Serebii AttackDex edition. Returns every move id linked from one Serebii AttackDex edition's index, grouped by its A-Z menus, plus the distinct ids. Each id is the move value for serebii-attackdex-move in the same edition.
- **Params:** `edition` (string, **required**) — AttackDex edition (generation)

### `serebii_pokedex_pokemon`

- **HTTP:** `GET /serebii/pokedex/pokemon`
- **What:** Read a Serebii Pokédex species page. Returns one species page of a Serebii Pokédex edition as its data tables in source order: names, numbers, gender ratio, types, abilities, weaknesses, hold items, egg groups, evolution chain, forms, locations, flavor text, level-up/TM/egg/tutor move lists and base and max stats. Each table keeps its title, section, game tab (for pages that switch between games such as Legends: Z-A and Scarlet/Violet), cell text, line breaks, links and image alt text. Media is never downloaded.
- **Params:** `edition` (string, **required**) — Pokédex edition; `pokemon` (string, **required**) — Species id from serebii-pokedex-pokemon-list: 025 for rby-sm, pikachu for swsh, sv and champions

### `serebii_pokedex_pokemon_list`

- **HTTP:** `GET /serebii/pokedex/pokemon-list`
- **What:** List the species in a Serebii Pokédex edition. Returns every species id linked from one Serebii Pokédex edition's index page, grouped by the page's own menus (regional National Dex ranges, A-Z ranges and the regional game Pokédex), plus the distinct ids. Each id is the pokemon value for serebii-pokedex-pokemon in the same edition: a three-digit National Dex number for rby through sm, or a name slug for swsh, sv and champions.
- **Params:** `edition` (string, **required**) — Pokédex edition
