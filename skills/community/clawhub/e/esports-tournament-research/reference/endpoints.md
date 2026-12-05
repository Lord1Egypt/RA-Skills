# esports-tournament-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**17 endpoints across 2 platform group(s).**

## BO3 (10)

### `bo3_match`

- **HTTP:** `GET /bo3/match`
- **What:** BO3.gg match detail. Returns one BO3.gg match by slug: teams with scores and winner, status, best-of, tier, start and end time, tournament, stage and round, the maps played with scores, the site's AI prediction, live and recorded streams and the key-fact insights for each team. The slug comes from bo3-match-history.
- **Params:** `slug` (string, **required**) — Match slug from bo3-match-history, for example vitality-vs-natus-vincere-27-10-2026

### `bo3_match_games`

- **HTTP:** `GET /bo3/match-games`
- **What:** BO3.gg esports match maps with round-by-round results. Returns the maps of one BO3.gg match with round-by-round results: for each map the number, map name, state, start, duration in seconds, final score, per-half side results (CT or T score, overtime) and every round with its number, duration, end reason, winning side and running score. A match with no maps yet returns an empty list.
- **Params:** `match_id` (integer, **required**) — Numeric BO3 match id (the id of a bo3-match-history row)

### `bo3_match_history`

- **HTTP:** `GET /bo3/match-history`
- **What:** BO3.gg esports match history. Returns BO3.gg's esports match history for one game, newest first by default, with paging and filters: `status` (`finished`, `defwin`, `upcoming`, `current`, `canceled`, `postponed`; the default is finished and default-win matches together), `tier` (`s` to `d`), an inclusive `from`/`to` day range (UTC), `sort` and `offset`/`limit` (up to 100 per page). Each match has teams, scores, winner, best-of, tournament, maps and the site's AI prediction; `total` and `has_more` page through the full history.
- **Params:** `from` (string, optional) — First start day, YYYY-MM-DD (UTC, inclusive); `game` (string, optional) — Game; one of cs2, valorant, lol, dota2, r6siege, mlbb; defaults to cs2; `limit` (integer, optional) — Page size, 1 to 100; defaults to 20; `offset` (integer, optional) — Zero-based offset; defaults to 0; `sort` (string, optional) — Order by start time; one of newest, oldest; defaults to newest; `status` (string, optional) — Match status; one of finished, defwin, upcoming, current, canceled, postponed; defaults to finished and defwin together; `tier` (string, optional) — Tournament tier; one of s, a, b, c, d; `to` (string, optional) — Last start day, YYYY-MM-DD (UTC, inclusive)

### `bo3_match_players`

- **HTTP:** `GET /bo3/match-players`
- **What:** BO3.gg per-player match statistics. Returns every player's statistics for one BO3.gg match, ordered by team then nickname: kills, deaths, assists, headshots, first kills and deaths, trades, KAST, rating, ADR, damage, utility and money figures as a numeric `stats` map, plus the multikill counts (2K to 5K), team and opponent. The match slug comes from bo3-match-history.
- **Params:** `slug` (string, **required**) — Match slug from bo3-match-history, for example vitality-vs-natus-vincere-27-10-2026

### `bo3_player_leaderboard`

- **HTTP:** `GET /bo3/player-leaderboard`
- **What:** BO3.gg CS2 player leaderboard. Returns BO3.gg's CS2 player leaderboard over a day range (default: the last six months): players ranked by `sort` (`rating`, `kd`, `kills`, `damage`, `assists`, `headshots`, `games`, `rounds`) in `order` (`desc`, `asc`), optionally limited to games at one tournament `tier` (`s` to `d`), with paging. Each player has team, games, rounds and every per-game average as a `stats` map; players below the API's minimum-games threshold for the window are excluded (`min_games_count`). CS2 only.
- **Params:** `from` (string, optional) — First day, YYYY-MM-DD (UTC); defaults to six months before to; `limit` (integer, optional) — Page size, 1 to 100; defaults to 20; `offset` (integer, optional) — Zero-based offset; defaults to 0; `order` (string, optional) — Direction; one of desc, asc; defaults to desc; `sort` (string, optional) — Stat to rank by; one of rating, kd, kills, damage, assists, headshots, games, rounds; defaults to rating; `tier` (string, optional) — Tournament tier of the games counted; one of s, a, b, c, d; `to` (string, optional) — Last day, YYYY-MM-DD (UTC); defaults to today

### `bo3_player_stats`

- **HTTP:** `GET /bo3/player-stats`
- **What:** BO3.gg player statistics. Returns one statistics view of a BO3.gg player over a day range (default: the last six months): `general` (match, game, round, kill, death, assist and damage totals), `maps` (rating, kills and damage per map) or `accuracy` (hits, damage and kills by hit group). General views fill `stats`; the other views fill `rows`.
- **Params:** `from` (string, optional) — First day, YYYY-MM-DD; defaults to six months before to; `kind` (string, optional) — Statistics view; one of general, maps, accuracy; defaults to general; `slug` (string, **required**) — Player slug, for example donk; `to` (string, optional) — Last day, YYYY-MM-DD; defaults to today (UTC)

### `bo3_team_ranking_dates`

- **HTTP:** `GET /bo3/team-ranking-dates`
- **What:** BO3.gg official ranking dates and regions. Returns the days for which Valve published an official ranking for a game (newest first) and the region labels BO3.gg accepts for that game's team rankings. Use it to choose `date` and `region` for bo3-team-rankings.
- **Params:** `game` (string, optional) — Game; one of cs2, valorant, lol, dota2, r6siege, mlbb; defaults to cs2

### `bo3_team_rankings`

- **HTTP:** `GET /bo3/team-rankings`
- **What:** BO3.gg team rankings, current and historical. Returns BO3.gg's team ranking for a game, worldwide or for one region, for the latest day or any past `date`, paged up to 100 per page. A date that Valve published (listed by bo3-team-ranking-dates) returns the official Valve ranking (`source` `valve_official`, `official` true); other dates return BO3.gg's own daily ranking (`internal`). Rows carry rank, rank change, points, region, country and the five-player roster with ratings.
- **Params:** `date` (string, optional) — Ranking day, YYYY-MM-DD; defaults to the latest; `game` (string, optional) — Game; one of cs2, valorant, lol, dota2, r6siege, mlbb; defaults to cs2; `page` (integer, optional) — 1-based page; defaults to 1; `per_page` (integer, optional) — Page size, 1 to 100; defaults to 30; `region` (string, optional) — Region label for the game as listed by bo3-team-ranking-dates, for example Europe; omit for worldwide

### `bo3_team_stats`

- **HTTP:** `GET /bo3/team-stats`
- **What:** BO3.gg team statistics. Returns one statistics view of a BO3.gg team over a day range (default: the last six months): `general` (match, game, round and kill totals), `advanced` (CT/T, pistol, eco, force and full-buy round records), `accuracy` (hits and damage by hit group), `economy` (win rate by own and enemy economy level) or `map-pool` (maps picked and banned). General views fill `stats`; the other views fill `rows`.
- **Params:** `from` (string, optional) — First day, YYYY-MM-DD; defaults to six months before to; `kind` (string, optional) — Statistics view; one of general, advanced, accuracy, economy, map-pool; defaults to general; `slug` (string, **required**) — Team slug, for example vitality; `to` (string, optional) — Last day, YYYY-MM-DD; defaults to today (UTC)

### `bo3_tournaments`

- **HTTP:** `GET /bo3/tournaments`
- **What:** BO3.gg tournament list with filters. Returns BO3.gg esports tournaments for one game with paging and filters: `status` (`current`, `upcoming`, `finished`, `canceled`, `postponed`), `tier` (`s` to `d`), `event_type` (`lan`, `online`) and `sort` (`newest`, `oldest`, `prize` for the largest prize pool first), up to 100 per page. Each tournament has its slug, name, status, tier, event type, prize pool in USD, dates and image; `total` and `has_more` page through the full list (over 3,000 CS2 events).
- **Params:** `event_type` (string, optional) — Event type; one of lan, online; `game` (string, optional) — Game; one of cs2, valorant, lol, dota2, r6siege, mlbb; defaults to cs2; `limit` (integer, optional) — Page size, 1 to 100; defaults to 20; `offset` (integer, optional) — Zero-based offset; defaults to 0; `sort` (string, optional) — Order; one of newest, oldest, prize; defaults to newest; `status` (string, optional) — Tournament status; one of current, upcoming, finished, canceled, postponed; `tier` (string, optional) — Tournament tier; one of s, a, b, c, d

## LoL Esports (7)

### `lolesports_completed_events`

- **HTTP:** `GET /lolesports/completed-events`
- **What:** League of Legends Esports completed matches. Returns every completed match of one tournament with final game wins and the game ids and VOD references for each game. An empty list is valid for a tournament that has not started.
- **Params:** `hl` (string, optional) — Language for names and labels; one of cs-CZ, de-DE, en-US, es-ES, es-MX, fr-FR, hu-HU, ja-JP, ko-KR, pl-PL, pt-BR, th-TH, tr-TR, vi-VN, zh-TW; defaults to en-US; `tournament_id` (string, **required**) — Numeric tournament id from lolesports-tournaments

### `lolesports_event`

- **HTTP:** `GET /lolesports/event`
- **What:** League of Legends Esports match detail. Returns one match: league, tournament, teams with game wins, best-of strategy, each game's id, number, state (`unneeded`, `unstarted`, `inProgress`, `completed`), blue/red side assignment and VODs, plus broadcast streams. Use a game `id` with lolesports-game-window or lolesports-game-details. An unknown match id returns not found.
- **Params:** `hl` (string, optional) — Language for names and labels; one of cs-CZ, de-DE, en-US, es-ES, es-MX, fr-FR, hu-HU, ja-JP, ko-KR, pl-PL, pt-BR, th-TH, tr-TR, vi-VN, zh-TW; defaults to en-US; `match_id` (string, **required**) — Numeric match id from lolesports-schedule, lolesports-live or lolesports-standings

### `lolesports_game_details`

- **HTTP:** `GET /lolesports/game-details`
- **What:** League of Legends Esports player game details. Returns per-player detail frames for one game: level, KDA, gold, creep score, kill participation, damage share, wards, attack damage, ability power, armor, magic resistance, final items, rune ids and skill order. Use participant ids from lolesports-game-window metadata. The same `starting_time` rule as lolesports-game-window applies.
- **Params:** `game_id` (string, **required**) — Numeric game id from lolesports-event; `participant_ids` (string, optional) — Participant numbers 1 to 10 joined by underscores, for example 1_2_3; `starting_time` (string, optional) — RFC 3339 UTC timestamp whose seconds are divisible by 10; frames begin there

### `lolesports_leagues`

- **HTTP:** `GET /lolesports/leagues`
- **What:** League of Legends Esports leagues. Returns every league on lolesports.com with its numeric `id`, `slug`, name, region, image and display status (`force_selected`, `selected`, `not_selected`, `hidden`). Use a league `id` with lolesports-schedule or lolesports-tournaments. Region labels are upstream values such as `EMEA`, `KOREA`, `CHINA`, `NORTH AMERICA` and `INTERNATIONAL`.
- **Params:** `hl` (string, optional) — Language for names and labels; one of cs-CZ, de-DE, en-US, es-ES, es-MX, fr-FR, hu-HU, ja-JP, ko-KR, pl-PL, pt-BR, th-TH, tr-TR, vi-VN, zh-TW; defaults to en-US

### `lolesports_schedule`

- **HTTP:** `GET /lolesports/schedule`
- **What:** League of Legends Esports schedule. Returns the match schedule around today: start time, state (`unstarted`, `inProgress`, `completed`), block name, league, teams, outcome and game wins, and best-of strategy. Optionally filter with `league_id`. Follow `older_page_token` for past results and `newer_page_token` for later fixtures; a missing token means that direction is exhausted.
- **Params:** `hl` (string, optional) — Language for names and labels; one of cs-CZ, de-DE, en-US, es-ES, es-MX, fr-FR, hu-HU, ja-JP, ko-KR, pl-PL, pt-BR, th-TH, tr-TR, vi-VN, zh-TW; defaults to en-US; `league_id` (string, optional) — Numeric league id from lolesports-leagues, or up to 10 comma-separated ids to combine leagues; omit for all leagues; `page_token` (string, optional) — older_page_token or newer_page_token copied from a previous response

### `lolesports_standings`

- **HTTP:** `GET /lolesports/standings`
- **What:** League of Legends Esports standings. Returns one tournament's stages (for example Regular Season, Playoffs), each with sections of matches and ordered team rankings with win-loss records. Playoff brackets include `previous_match_ids` that link rounds; `rounds=true` also names each bracket round. Use match ids with lolesports-event.
- **Params:** `hl` (string, optional) — Language for names and labels; one of cs-CZ, de-DE, en-US, es-ES, es-MX, fr-FR, hu-HU, ja-JP, ko-KR, pl-PL, pt-BR, th-TH, tr-TR, vi-VN, zh-TW; defaults to en-US; `rounds` (boolean, optional) — true adds each section's id and type (group or bracket) and bracket round names with their match ids; costs a second upstream call; false or omitted keeps the default response; `tournament_id` (string, **required**) — Numeric tournament id from lolesports-tournaments

### `lolesports_tournaments`

- **HTTP:** `GET /lolesports/tournaments`
- **What:** League of Legends Esports tournaments. Returns a league's tournaments (splits and seasons) with numeric `id`, `slug`, `start_date` and `end_date`, newest first. Use a tournament `id` with lolesports-standings or lolesports-completed-events. An unknown league id returns not found.
- **Params:** `hl` (string, optional) — Language for names and labels; one of cs-CZ, de-DE, en-US, es-ES, es-MX, fr-FR, hu-HU, ja-JP, ko-KR, pl-PL, pt-BR, th-TH, tr-TR, vi-VN, zh-TW; defaults to en-US; `league_id` (string, **required**) — Numeric league id from lolesports-leagues
