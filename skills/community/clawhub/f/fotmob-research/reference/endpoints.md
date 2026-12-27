# fotmob-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**42 endpoints across 1 platform group(s).**

## FotMob (42)

### `fotmob_audio_coverage`

- **HTTP:** `GET /fotmob/audio-coverage`
- **What:** FotMob mobile audio coverage. Returns the Android app audio stream index and team feed metadata. Matches carry a numeric match_id and streams with language, type and URL; feeds preserve the upstream team feed array. Both upstreams answer anonymously.
- **Params:** _none_

### `fotmob_audio_matches`

- **HTTP:** `GET /fotmob/audio-matches`
- **What:** FotMob matches with audio commentary. Returns FotMob's current match-to-audio-language availability index. Match ids are open-ended and can be passed to /fotmob/match. The list is independent of a selected match date and may include matches outside the current fixtures feed.
- **Params:** _none_

### `fotmob_commentary`

- **HTTP:** `GET /fotmob/commentary`
- **What:** FotMob mobile match commentary. Returns the English Android app commentary bundle for one match, preserving the upstream JSON with Lang, team ids, Events, AutoCommentaries, PulseInfo and Source. An unknown match id maps to 404.
- **Params:** `id` (string, **required**) — Numeric FotMob match id

### `fotmob_fifa_ranking_periods`

- **HTTP:** `GET /fotmob/fifa-ranking-periods`
- **What:** FotMob FIFA ranking period directory. Lists the FIFA ranking periods FotMob currently offers for the required `gender` (`men` or `women`). Each period has a `periodId` and a `periodName` date label. Pass a `periodId` to the FotMob FIFA rankings endpoint; the ids change over time and are not a fixed set.
- **Params:** `gender` (string, **required**) — Ranking gender

### `fotmob_fifa_rankings`

- **HTTP:** `GET /fotmob/fifa-rankings`
- **What:** FotMob FIFA national-team rankings. Returns ranked national-team points and rank changes for one period. Discover valid periodId values for the selected gender from /fotmob/fifa-ranking-periods.
- **Params:** `gender` (string, **required**) — Ranking gender; `period_id` (string, **required**) — Period id returned for this gender by /fotmob/fifa-ranking-periods

### `fotmob_fifa_rankings_current`

- **HTTP:** `GET /fotmob/fifa-rankings-current`
- **What:** FotMob mobile current FIFA rankings. Returns the Android app current FIFA national-team ranking rows. The app endpoint exposes the current ranking only, without the web selector for gender or historical periods.
- **Params:** _none_

### `fotmob_fixture_difficulty`

- **HTTP:** `GET /fotmob/fixture-difficulty`
- **What:** FotMob league fixture difficulty. Returns FotMob's per-team remaining-fixture difficulty for one domestic league as the league page loads it: every team with `matchesLeft` and its remaining `fixtures`, each with `matchId`, the opponent (`opponentId`, `opponentName`, `opponentShortName`), `isHome`, a numeric `difficulty` and the UTC kickoff `matchDateUtc`. Discover league ids with /fotmob/leagues. Only domestic leagues with a published difficulty answer (for example 47 Premier League, 87 LaLiga, 54 Bundesliga, 55 Serie A, 53 Ligue 1); cups, international competitions and unknown ids return not found.
- **Params:** `league_id` (string, **required**) — Numeric FotMob league id discoverable through /fotmob/leagues

### `fotmob_head_to_head`

- **HTTP:** `GET /fotmob/head-to-head`
- **What:** FotMob mobile head-to-head. Returns the Android app head-to-head matches and summary from db/h2h plus the two team-context objects from pub/h2h. The db payload is preserved under head_to_head; home_info and away_info preserve the team context. Two anonymous reads are made.
- **Params:** `away_id` (string, **required**) — Numeric FotMob away team id; `home_id` (string, **required**) — Numeric FotMob home team id

### `fotmob_latest_news`

- **HTTP:** `GET /fotmob/latest-news`
- **What:** FotMob latest football news. Returns the global English latest-news feed. Items are article previews; the upstream response contains up to 20 items per offset. Use start_index increments of 20 to page without overlap.
- **Params:** `start_index` (integer, optional) — Zero-based news offset; defaults to 0

### `fotmob_league_fixtures`

- **HTTP:** `GET /fotmob/league-fixtures`
- **What:** FotMob mobile league fixtures. Returns normalized played and scheduled league or cup matches and the team list from the Android app league-data bundle, preserving the complete source XML under raw_xml. Each row has a stage label and a status; scores are absent without a result and exclude shootout goals; kickoff is Central European time (Europe/Oslo).
- **Params:** `league_id` (string, **required**) — Numeric FotMob league id

### `fotmob_league_profile`

- **HTTP:** `GET /fotmob/league-profile`
- **What:** FotMob mobile league profile. Returns the Android app league profile bundle for one league id, preserving the upstream JSON with TournamentTemplateId, Name, Gender, CountryCode, Feeds, stage counts and league flags.
- **Params:** `league_id` (string, **required**) — Numeric FotMob league id

### `fotmob_league_table`

- **HTTP:** `GET /fotmob/league-table`
- **What:** FotMob mobile league table. Returns the Android app league table for one league id as normalized standings rows plus the complete source XML. Rows carry position, team id and name, points, played, won/drawn/lost, goals, goal difference and home splits; raw_xml preserves the whole upstream table bundle.
- **Params:** `league_id` (string, **required**) — Numeric FotMob league id

### `fotmob_league_top_stats`

- **HTTP:** `GET /fotmob/league-top-stats`
- **What:** FotMob mobile league top stats. Returns the Android app top-stats bundle for one league id, preserving the upstream JSON with TopLists, ExtraTopLists and LeagueName. Each list carries StatName, Title, StatList entries and StatLocation.
- **Params:** `league_id` (string, **required**) — Numeric FotMob league id

### `fotmob_leagues`

- **HTTP:** `GET /fotmob/leagues`
- **What:** FotMob competition directory. Returns FotMob's full public league directory grouped into popular, international, and country collections. Use league ids with other FotMob endpoints.
- **Params:** _none_

### `fotmob_lineup_builder_players`

- **HTTP:** `GET /fotmob/lineup-builder-players`
- **What:** FotMob lineup builder player metadata. Returns public metadata for 1 to 11 selected lineup players. Player ids are open-ended and can be discovered through /fotmob/search or /fotmob/lineup-builder-team. Unknown ids without complete public metadata return 404.
- **Params:** `player_ids` (string, **required**) — Comma-separated list of 1 to 11 numeric FotMob player ids

### `fotmob_lineup_builder_team`

- **HTTP:** `GET /fotmob/lineup-builder-team`
- **What:** FotMob lineup builder team data. Returns the public lineup builder's prefilled formation, starting lineup, and squad for a team id. Discover open-ended team ids with /fotmob/search. Some teams legitimately have no squad list.
- **Params:** `team_id` (string, **required**) — Numeric FotMob team id discoverable through /fotmob/search

### `fotmob_match`

- **HTTP:** `GET /fotmob/match`
- **What:** FotMob mobile match facts. Returns the Android app match-facts bundle for one match id. JSON sections are decoded under sections; compact upstream sections such as the lineup text, event feed, and head-to-head rows are preserved under raw_sections.
- **Params:** `id` (string, **required**) — Numeric FotMob match id

### `fotmob_match_heatmap`

- **HTTP:** `GET /fotmob/match-heatmap`
- **What:** FotMob match player heatmaps. Returns the per-player heatmaps FotMob shows on a played match page as structured data, not an image. Each player carries `opta_player_id` (FotMob keys heatmaps by Opta id; join it to `content.playerStats.<id>.optaId` in /fotmob/match) and a list of `points` with `x`, `y` and `radius` in the `pitch` coordinate box (`min_x`, `min_y`, `width`, `height`; 105 by 68 when verified). `intensity_falloff` lists the radial opacity stops FotMob draws around every point, so overlapping points read as higher intensity. Players are sorted by Opta id. A match that has not been played, or whose payload has no `content.heatmapUrl`, returns 404.
- **Params:** `match_id` (string, **required**) — Numeric FotMob match id discoverable through /fotmob/matches, /fotmob/team or /fotmob/player-matches

### `fotmob_match_media`

- **HTTP:** `GET /fotmob/match-media`
- **What:** FotMob match videos and media metadata. Returns the public highlight-video and media metadata for one match. The request uses FotMob's English United States variant; unavailable media is represented by null source fields.
- **Params:** `id` (string, **required**) — Numeric FotMob match id, discoverable from /fotmob/matches or /fotmob/search

### `fotmob_match_news`

- **HTTP:** `GET /fotmob/match-news`
- **What:** FotMob match news stories. Returns the news stories FotMob's public match page shows for one match, as a list with `id`, `title`, `imageUrl`, `gmtTime`, `sourceStr`, `sourceIconUrl` and the article `page.url` (up to 20 stories; English United States variant). Discover match ids with /fotmob/matches, /fotmob/team or /fotmob/search. FotMob answers an unknown match id, or a match without stories, with an empty list, so an empty list is a successful response. Read a FotMob-authored story with /fotmob/news-article.
- **Params:** `id` (string, **required**) — Numeric FotMob match id discoverable through /fotmob/matches, /fotmob/team or /fotmob/search

### `fotmob_match_odds`

- **HTTP:** `GET /fotmob/match-odds`
- **What:** FotMob mobile provider match odds. Returns current provider odds for one match, preserving the upstream JSON. provider_name must be a key from fotmob/mobile/odds oddsProviders (for example Bet365_UK affiliate); status_id defaults to 0.
- **Params:** `match_id` (string, **required**) — Numeric FotMob match id; `provider_name` (string, **required**) — Provider key from fotmob/mobile/odds oddsProviders; `status_id` (integer, optional) — Upstream status id, default 0

### `fotmob_matches`

- **HTTP:** `GET /fotmob/matches`
- **What:** FotMob mobile live match feed. Returns the Android app live-match feed for one calendar date as normalized leagues and match rows. The mobile host answers anonymously and is separate from the web JSON gateway.
- **Params:** `date` (string, **required**) — Match date in YYYYMMDD format; `ongoing` (boolean, optional) — Request the app ongoing view when true; `timezone` (string, optional) — Optional IANA timezone used for the app tz offset; defaults to UTC

### `fotmob_news`

- **HTTP:** `GET /fotmob/news`
- **What:** FotMob league news. Returns a page of FotMob news items for one league. League ids are discoverable from /fotmob/leagues; start_index is a zero-based offset.
- **Params:** `league_id` (string, **required**) — Numeric FotMob league id; `start_index` (integer, optional) — Zero-based news offset; defaults to 0

### `fotmob_news_article`

- **HTTP:** `GET /fotmob/news-article`
- **What:** FotMob full top-news article. Returns the full article body for a FotMob-authored top-news story. Pass the complete id-and-slug value from the public /topnews/<id> URL. News previews from external publishers remain external and are not fetched.
- **Params:** `id` (string, **required**) — Complete FotMob top-news article id and slug from the public article URL

### `fotmob_odds`

- **HTTP:** `GET /fotmob/odds`
- **What:** FotMob mobile odds configuration. Returns the Android app v4 odds provider configuration for one discovered three-letter country code, preserving the upstream JSON. A restricted market can return an empty object.
- **Params:** `country` (string, **required**) — Three-letter code from fotmob/mobile/odds-countries

### `fotmob_odds_countries`

- **HTTP:** `GET /fotmob/odds-countries`
- **What:** FotMob mobile odds country directory. Lists the complete three-letter country code set the Android app odds configuration accepts.
- **Params:** _none_

### `fotmob_player`

- **HTTP:** `GET /fotmob/player`
- **What:** FotMob mobile player profile. Returns the Android app player profile bundle for one player id, preserving the upstream JSON. The profile includes identity, team membership, season overview, trophies, traits and career fields supplied by the app.
- **Params:** `id` (string, **required**) — Numeric FotMob player id

### `fotmob_player_matches`

- **HTTP:** `GET /fotmob/player-matches`
- **What:** FotMob mobile player match history. Returns one page of the Android app player match-history records, preserving the upstream JSON. Empty league_id/team_id become all/all; before is the numeric cursor from a previous response.
- **Params:** `before` (string, optional) — Numeric timestamp cursor from a previous response; `league_id` (string, optional) — Numeric league filter or all; defaults to all; `player_id` (string, **required**) — Numeric FotMob player id; `team_id` (string, optional) — Numeric team filter or all; defaults to all

### `fotmob_player_vs_player`

- **HTTP:** `GET /fotmob/player-vs-player`
- **What:** FotMob mobile player comparison. Returns the Android app two-player comparison payload, preserving the upstream JSON. Stage filters are optional and open-ended.
- **Params:** `player_id1` (string, **required**) — Numeric FotMob player id; `player_id2` (string, **required**) — Numeric FotMob player id; `stage_ids1` (string, optional) — Optional stage id filter for player 1; `stage_ids2` (string, optional) — Optional stage id filter for player 2

### `fotmob_referee_profile`

- **HTTP:** `GET /fotmob/referee-profile`
- **What:** FotMob mobile referee profile. Returns the Android app referee profile JSON for one referee id, preserving the upstream payload. Use fotmob_match raw sections or search to discover referee ids.
- **Params:** `id` (string, **required**) — Numeric FotMob referee id

### `fotmob_rumours`

- **HTTP:** `GET /fotmob/rumours`
- **What:** FotMob mobile transfer rumours. Returns one page of the Android app transfer-rumour feed, preserving the upstream JSON.
- **Params:** `last` (string, optional) — 6months, 1year, 2years or 3years; default 6months; `page` (integer, optional) — One-based page, default 1

### `fotmob_search`

- **HTTP:** `GET /fotmob/search`
- **What:** FotMob mobile search suggestions. Returns the Android app grouped search suggestions for a free-form term. The upstream response is preserved under data; groups can include matchSuggest, teamSuggest, leagueSuggest, and squadMemberSuggest, and a query with no results returns total 0 with no groups.
- **Params:** `term` (string, **required**) — Search phrase, 1 to 50 characters

### `fotmob_table`

- **HTTP:** `GET /fotmob/table`
- **What:** FotMob league table. Returns the league standings and the upstream table views, including all, home, away, form, and expected-goals tables. League ids are discoverable from /fotmob/leagues.
- **Params:** `league_id` (string, **required**) — Numeric FotMob league id

### `fotmob_team`

- **HTTP:** `GET /fotmob/team`
- **What:** FotMob mobile team info. Returns the Android app team-info bundle for one team id: identity, squad, fixtures, coach and venue are normalized, and raw_xml preserves the complete source team document with tables, trophies and other sections.
- **Params:** `id` (string, **required**) — Numeric FotMob team id

### `fotmob_team_fixtures`

- **HTTP:** `GET /fotmob/team-fixtures`
- **What:** FotMob paginated team fixtures. Returns one page of older team matches. Start with the fixtures.previousFixturesUrl cursor from /fotmob/team, then pass each response's previous value as cursor until it is empty or null. Team ids are open-ended numeric ids discoverable through /fotmob/search.
- **Params:** `cursor` (string, **required**) — Opaque cursor copied from fixtures.previousFixturesUrl in /fotmob/team or previous in the preceding response; `team_id` (string, **required**) — Numeric FotMob team id

### `fotmob_team_news`

- **HTTP:** `GET /fotmob/team-news`
- **What:** FotMob team news. Returns the paginated article feed shown on a public FotMob team news page. Team ids can be found with /fotmob/search or /fotmob/team.
- **Params:** `start_index` (integer, optional) — Zero-based news offset from 0 through 10000; `team_id` (integer, **required**) — Numeric FotMob team id

### `fotmob_transfer_feed`

- **HTTP:** `GET /fotmob/transfer-feed`
- **What:** FotMob mobile transfer feed. Returns one page of the Android app confirmed-transfer feed, preserving the upstream JSON.
- **Params:** `last` (string, optional) — 6months, 1year, 2years or 3years; default 6months; `page` (integer, optional) — One-based page, default 1

### `fotmob_transfers`

- **HTTP:** `GET /fotmob/transfers`
- **What:** FotMob transfer center. Returns confirmed transfers, rumours, or popular transfers with the public transfer-center filters. Fee values are in EUR. Use fotmob/leagues and fotmob/search to discover league and team ids. The upstream returns 50 rows per page and caps its hit count at 10,000.
- **Params:** `direction` (string, optional) — Transfer direction; applied when league_ids or team_ids is supplied; `exclude_extensions` (boolean, optional) — Exclude contract-extension records; `last` (string, optional) — Time window; `league_ids` (string, optional) — Comma-separated numeric FotMob league ids, up to 50; discover with /fotmob/leagues; `likely_only` (boolean, optional) — Return only likely rumours; mode must be rumours; `max_fee` (integer, optional) — Maximum transfer fee in EUR; `min_fee` (integer, optional) — Minimum transfer fee in EUR; `mode` (string, optional) — Feed mode; `order_by` (string, optional) — Sort column; `page` (integer, optional) — One-based result page; 50 rows per page; `team_ids` (string, optional) — Comma-separated numeric FotMob team ids, up to 50; discover with /fotmob/search

### `fotmob_trending_news`

- **HTTP:** `GET /fotmob/trending-news`
- **What:** FotMob trending football news. Returns the five-story Trending shelf shown on FotMob's public News page. Items are curated previews and may overlap the global latest-news feed; the upstream list is dynamic. No locale or country parameter is exposed because the complete accepted value space is not pinned.
- **Params:** _none_

### `fotmob_tv_guide`

- **HTTP:** `GET /fotmob/tv-guide`
- **What:** FotMob football TV guide. Returns the public seven-day football broadcast schedule for a country, with local schedule times. Discover all accepted country codes from /fotmob/tv-guide-countries. Timezone defaults to UTC.
- **Params:** `country` (string, **required**) — Market code from /fotmob/tv-guide-countries; `timezone` (string, optional) — IANA timezone for local times

### `fotmob_tv_guide_channels`

- **HTTP:** `GET /fotmob/tv-guide-channels`
- **What:** FotMob TV guide channels. Discovers channels attached to matches in the selected country's current seven-day public TV guide window. Use the country directory to discover the complete country code set.
- **Params:** `country` (string, **required**) — Market code from /fotmob/tv-guide-countries

### `fotmob_tv_guide_countries`

- **HTTP:** `GET /fotmob/tv-guide-countries`
- **What:** FotMob TV guide country directory. Lists the countries in FotMob's football TV guide country selector, each with a country `code` (such as `us`, `gb`, `de` or `jp`) and a name. Use a code with the FotMob TV guide and TV guide channels endpoints. It takes no parameters.
- **Params:** _none_
