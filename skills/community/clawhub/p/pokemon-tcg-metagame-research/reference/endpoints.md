# pokemon-tcg-metagame-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**12 endpoints across 1 platform group(s).**

## Limitless TCG (12)

### `limitless_deck`

- **HTTP:** `GET /limitless/deck`
- **What:** Get a Pokémon TCG deck archetype. Returns one archetype: its variants, total earnings and points, top-8 highlights, core cards with inclusion rates, latest tournament results with decklist IDs, recorded stream matches and most successful players.
- **Params:** `format` (string, optional) — Format or rotation code for the core cards and results; `id` (string, **required**) — Archetype ID from /limitless/decks; `variant` (string, optional) — Variant ID from the variants list; 0 is the archetype without a variant

### `limitless_deck_cards`

- **HTTP:** `GET /limitless/deck/cards`
- **What:** Get a Pokémon TCG archetype's average card counts. Returns the mean number of copies of every card across an archetype's tournament decklists in one format (the archetype's Cards tab): Pokémon, Trainer and Energy sections with the average count, set, number, print and TCGplayer/Cardmarket prices, the decklist count, the archetype's variants and every format that has decklists. Without format the most recent format is shown; variant narrows to one variant.
- **Params:** `format` (string, optional) — Format: standard, expanded, standard-jp, expanded-jp or a rotation code such as TEF-30C from the formats list of a previous response; `id` (string, **required**) — Archetype ID from /limitless/decks; `lang` (string, optional) — Card language; defaults to en; `mode` (string, optional) — Print version; defaults to regular; `variant` (string, optional) — Variant ID from the variants list of /limitless/deck

### `limitless_decklist`

- **HTTP:** `GET /limitless/decklist`
- **What:** Get a Pokémon TCG decklist. Returns one tournament decklist grouped into Pokémon, Trainer and Energy with counts, set codes, numbers and TCGplayer/Cardmarket prices, plus every placing achieved with the same list. lang translates card names; mode picks which print is shown.
- **Params:** `id` (string, **required**) — Decklist ID; `lang` (string, optional) — Card language; defaults to en; `mode` (string, optional) — Print shown for each card; defaults to regular; `source` (string, optional) — Results database; defaults to global

### `limitless_decklists`

- **HTTP:** `GET /limitless/decklists`
- **What:** List Pokémon TCG tournament decklists. Returns tournament decklists with archetype, player, placing and tournament, newest tournaments first (sort=last) or ranked by the championship points the list earned (sort=rank), with the shared filters.
- **Params:** `division` (array, optional) — Comma-separated divisions; `format` (string, optional) — Comma-separated formats or rotation codes; `page` (integer, optional) — 1-based page; `per_page` (integer, optional) — Rows per page; `region` (array, optional) — Comma-separated regions; `sort` (string, optional) — Order; defaults to last; `time` (string, optional) — Comma-separated time windows or season codes; `type` (array, optional) — Comma-separated event types

### `limitless_decks`

- **HTTP:** `GET /limitless/decks`
- **What:** Get the Pokémon TCG metagame by archetype. Returns deck archetypes ranked by championship points, earnings, day-2 finishes, top-8 finishes or wins, with each archetype's share. Without time or format the site shows the current standard format. variants=true splits archetypes into variants; q searches archetype names instead.
- **Params:** `division` (array, optional) — Comma-separated divisions; `format` (string, optional) — Comma-separated formats or rotation codes; `page` (integer, optional) — 1-based page; `per_page` (integer, optional) — Rows per page; `q` (string, optional) — Archetype name search; `rank` (string, optional) — Ranking metric; defaults to points; `region` (array, optional) — Comma-separated regions; `time` (string, optional) — Comma-separated time windows or season codes; `type` (array, optional) — Comma-separated event types; `variants` (boolean, optional) — Split archetypes into variants

### `limitless_filters`

- **HTTP:** `GET /limitless/filters`
- **What:** List Limitless TCG filter values. Returns the live value space of every Limitless results-database filter: time windows and seasons, event types, formats and rotation-specific format codes, regions, divisions, player rating zones and rank metrics, plus the card-search and decklist options. Use it before filtering tournaments, decks, decklists or players.
- **Params:** _none_

### `limitless_online_metagame`

- **HTTP:** `GET /limitless/online/metagame`
- **What:** Get the Limitless online metagame. Returns the archetype breakdown of online tournaments on play.limitlesstcg.com for one game (Pokémon TCG, One Piece, Digimon or Pokémon TCG Pocket), format and set window: deck count, share, win-loss-tie record and win rate per archetype, with the tournament, player and match totals. Without format or set the page's current default window is used. Get every format, set and rotation from /limitless/online/metagame/filters.
- **Params:** `combine` (boolean, optional) — Combine related deck variants into one archetype (PTCG, DCG and POCKET only); `format` (string, optional) — Format value for the game from /limitless/online/metagame/filters (PTCG standard, expanded, block, Worlds, WOTC and other formats; OP standard or extra; DCG standard or uc; POCKET standard or noex); `game` (string, optional) — Game; defaults to PTCG; `rotation` (string, optional) — Rotation year of the set; required with set for the PTCG standard format, rejected elsewhere; `set` (string, optional) — Set window code from /limitless/online/metagame/filters, for formats that have set windows

### `limitless_online_metagame_filters`

- **HTTP:** `GET /limitless/online/metagame/filters`
- **What:** List Limitless online metagame filter values. Returns the live game, format and set-window values of the play.limitlesstcg.com metagame for one game and format: every format with its group, every set window with its rotation year (PTCG standard) and the default set, and whether the game supports combining deck variants. Set windows differ per format, so pass the format you want to browse.
- **Params:** `format` (string, optional) — Format whose set windows to list; defaults to the game's default format; `game` (string, optional) — Game; defaults to PTCG

### `limitless_online_tournaments`

- **HTTP:** `GET /limitless/online/tournaments`
- **What:** List Limitless online-platform tournaments. Returns tournaments run on play.limitlesstcg.com for any supported game (Pokémon TCG, VGC, Pocket, One Piece, Lorcana and more), most recent first, with game, format, date, player count and organizer ID.
- **Params:** `format` (string, optional) — Format ID of the chosen game from /limitless/games; `game` (string, optional) — Game ID from /limitless/games; `limit` (integer, optional) — Rows per page, 1-500; defaults to 50; `organizer_id` (integer, optional) — Organizer ID; `page` (integer, optional) — 1-based page

### `limitless_tournament`

- **HTTP:** `GET /limitless/tournament`
- **What:** Get a Pokémon TCG tournament's standings. Returns one tournament's name, date, country, player count, format and final standings with each player's archetype and decklist ID. Global events have masters, seniors and juniors divisions; City League events (source=japan) have one.
- **Params:** `division` (string, optional) — Age division of a global event; defaults to masters; `id` (string, **required**) — Tournament ID from /limitless/tournaments or /limitless/tournaments/japan; `source` (string, optional) — Results database; defaults to global

### `limitless_tournament_statistics`

- **HTTP:** `GET /limitless/tournament/statistics`
- **What:** Get a Pokémon TCG tournament's archetype statistics. Returns one global tournament's "Most successful decks" table: every archetype's deck count, share of the field, championship points and the sub-variants behind the count, plus the event header and stream graphics. coverage_note says which part of the event the table covers (for example phase 2 or top 8). City League events have no statistics tab.
- **Params:** `division` (string, optional) — Age division; defaults to masters; `id` (string, **required**) — Tournament ID from /limitless/tournaments

### `limitless_tournaments`

- **HTTP:** `GET /limitless/tournaments`
- **What:** List completed Pokémon TCG tournaments. Returns completed premier Pokémon TCG tournaments from the Limitless results database (Regionals, Internationals, Worlds, Champions League, leagues and more), newest first, with date, country, format, player count and winner. Filters are comma-separated multi-selects; q switches to the site's tournament-name search.
- **Params:** `format` (string, optional) — Comma-separated formats: standard, expanded, standard-jp, expanded-jp or a rotation code such as TEF-30C from /limitless/filters; `page` (integer, optional) — 1-based page; `per_page` (integer, optional) — Rows per page; `q` (string, optional) — Tournament name search (max 200 characters); `region` (array, optional) — Comma-separated regions; `time` (string, optional) — Comma-separated time windows: modern, legacy, 1months, 3months, 6months, 12months or a season code such as 2526 (2025-2026); `type` (array, optional) — Comma-separated event types
