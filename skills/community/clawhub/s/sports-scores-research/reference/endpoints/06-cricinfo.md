# sports-scores-research — endpoint reference — Cricinfo

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Endpoints this skill uses, grouped by platform. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**25 endpoints across 1 platform group(s).**

## Cricinfo (25)

### `cricinfo_ball_by_ball`

- **HTTP:** `GET /cricinfo/ball-by-ball`
- **What:** Get a bounded Cricinfo ball-by-ball window. Returns the structured deliveries that Cricinfo's public ball-by-ball commentary page includes in its first load: the most recent overs (usually two to four, about 12 to 20 balls) of the current innings, or of the final innings once the match is over. It is not the full match, and repeating the call returns the same latest window. `window` states exactly what was returned: the `inning`, `first_over` and `last_over` (1-based over numbers), `over_count` and `ball_count`; `has_older_balls` is true when the innings has earlier balls that this endpoint cannot return, `next_older_over` names the newest over left out, `covers_full_innings` is true only when the window starts at over 1 with nothing older, and `paging_supported` is always false. `innings` lists every innings with `in_window` marking the one covered. Each ball carries batter, non-striker and bowler identities, runs and extras, boundary and wicket flags with dismissal text, pitch line and length, shot type and control, wagon-wheel coordinates, cleaned commentary text and an end-of-over summary on an over's last ball. Before a match starts the window is empty. Use `/cricinfo/commentary` for the live-score page's mixed ball and editorial commentary feed, and `/cricinfo/match-statistics` for over-by-over totals of every innings.
- **Params:** `url` (string, **required**) — Canonical Cricinfo match URL (full-scorecard, live-cricket-score or any match tab)

### `cricinfo_calendar`

- **HTTP:** `GET /cricinfo/calendar`
- **What:** Get the Cricinfo international calendar. Returns the dated international cricket calendar that Cricinfo currently publishes, with no parameters. Each event has its ISO date, the match name such as a fixture and venue, and any series labels for that day. The response also gives the event count.
- **Params:** _none_

### `cricinfo_commentary`

- **HTTP:** `GET /cricinfo/commentary`
- **What:** Get Cricinfo match commentary. Returns the latest ball-by-ball and editorial commentary embedded in a public Cricinfo match page. `url` may be a canonical full-scorecard or live-score URL.
- **Params:** `limit` (integer, optional) — Maximum commentary entries returned, from 1 to 100; `url` (string, **required**) — Canonical Cricinfo full-scorecard or live-score URL

### `cricinfo_grounds`

- **HTTP:** `GET /cricinfo/grounds`
- **What:** List Cricinfo grounds. Returns the featured public ground directory snapshot and the country index used to discover Cricinfo venue pages. Use the existing venue endpoint for detailed ground profiles.
- **Params:** `limit` (integer, optional) — Maximum featured grounds returned, from 1 to 100

### `cricinfo_live_matches`

- **HTTP:** `GET /cricinfo/live`
- **What:** Get Cricinfo live matches. Returns Cricinfo's current live-score list with no parameters, covering live, upcoming and recently completed matches. Each match has its title, format, state, status text, start date, series, both teams with scores, and a scorecard `url` you can pass to the match endpoint.
- **Params:** _none_

### `cricinfo_match`

- **HTTP:** `GET /cricinfo/match`
- **What:** Get a Cricinfo match scorecard. Returns a public Cricinfo match scorecard with match state, team scores, and available innings totals and batter/bowler lines. Upcoming matches return an empty innings list. `url` must be a canonical `https://www.cricinfo.com/series/.../(full-scorecard|live-cricket-score)` URL; live-score URLs are normalized to the paired scorecard.
- **Params:** `url` (string, **required**) — Canonical Cricinfo full-scorecard or live-cricket-score URL

### `cricinfo_match_impact_player`

- **HTTP:** `GET /cricinfo/match-impact-player`
- **What:** Get Cricinfo match impact-player ratings. Returns Cricinfo's Impact Player table for one match: every player's total, batting and bowling impact scores with the raw runs, balls faced, wickets and runs conceded and Cricinfo's context-adjusted smart runs and smart wickets, plus the most valued player. `batted`, `bowled` and `fielded` are `yes` or `dnb` (did not bat or bowl). Cricinfo publishes this table only for some matches (on 2026-11-16 one of six sampled matches had it); for any other match the endpoint returns 404. `url` may be any canonical Cricinfo match URL (scorecard, live score or a match tab).
- **Params:** `url` (string, **required**) — Canonical Cricinfo match URL (full-scorecard, live-cricket-score or any match tab)

### `cricinfo_match_statistics`

- **HTTP:** `GET /cricinfo/match-statistics`
- **What:** Get Cricinfo match statistics. Returns the public Stats tab of one Cricinfo match: the featured batting performances (runs, balls, strike rate, shot control, best scoring shot and runs per wagon-wheel zone) and bowling performances (dots, economy and pitch-map cells), and for every innings the totals and extras, partnerships, fall of wickets, phase splits, over-by-over runs with running totals and run rates, and DRS reviews. Phase `type` is `powerplay`, `middle_overs` or `final_overs`. Before a match starts the innings and performance lists are empty and `head_to_head` lists the teams' previous meetings. Over-by-over rows, phases and DRS reviews are empty when Cricinfo has not published them for an innings, for example during a live multi-day match. `url` may be any canonical Cricinfo match URL (scorecard, live score or a match tab).
- **Params:** `url` (string, **required**) — Canonical Cricinfo match URL (full-scorecard, live-cricket-score or any match tab)

### `cricinfo_news`

- **HTTP:** `GET /cricinfo/news`
- **What:** Get latest Cricinfo news. Returns a bounded snapshot of Cricinfo's latest public stories, including titles, summaries, authors, genres, publication times, images, and associated match or series identifiers.
- **Params:** `limit` (integer, optional) — Maximum stories returned, from 1 to 100

### `cricinfo_photos`

- **HTTP:** `GET /cricinfo/photos`
- **What:** Get latest Cricinfo photos. Returns bounded metadata for the latest public Cricinfo photos, including captions, credits, dimensions, dates, and image variants. Media files are not downloaded by the endpoint.
- **Params:** `limit` (integer, optional) — Maximum photos returned, from 1 to 100

### `cricinfo_rankings`

- **HTTP:** `GET /cricinfo/rankings`
- **What:** Get ICC rankings from Cricinfo. Returns ICC rankings (team or player) from a Cricinfo rankings page, given as the required `url`, which must be a canonical `https://www.cricinfo.com/rankings/...` address. Each entry has its rank, name, country, rating, points, matches and format, plus a team or player id.
- **Params:** `url` (string, **required**) — Canonical Cricinfo rankings URL

### `cricinfo_records`

- **HTTP:** `GET /cricinfo/records`
- **What:** Get a Cricinfo record table. Returns a bounded table from a Cricinfo records page. `record` is a relative Statsguru record path such as `batting/most_runs_career.html`. `class` must be one of `1`, `2`, `3`, `4`, `5`, `6`, `8`, `9`, `10`, `11`, `12`, `20`, `21`, `22`, or `23`. Record tables are scoped to one subject, so `id` and `type` are required, for example `id=6` with `type=team` for India or `id=2023` with `type=year`; list team ids with the records index endpoint.
- **Params:** `class` (integer, **required**) — Record match-class. Allowed values: 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 20, 21, 22, 23; `current` (string, optional) — Record currentness selector; `id` (string, **required**) — Numeric record subject identifier, such as a team id or a year; `record` (string, **required**) — Relative Statsguru record path; `type` (string, **required**) — Record subject type, such as team or year

### `cricinfo_records_index`

- **HTTP:** `GET /cricinfo/records/index`
- **What:** List Cricinfo records catalog. Returns the public Cricinfo records catalog, including match classes, record categories, selectable teams or entities, and example suggestions. Use the existing records endpoint to retrieve a specific table.
- **Params:** _none_

### `cricinfo_rss`

- **HTTP:** `GET /cricinfo/rss`
- **What:** Read a Cricinfo RSS feed. Returns a Cricinfo RSS feed. `url` must be one of Cricinfo's official news, live-score, country-story, or player-story RSS URLs.
- **Params:** `url` (string, **required**) — Official Cricinfo RSS feed URL

### `cricinfo_scores`

- **HTTP:** `GET /cricinfo/scores`
- **What:** Get current Cricinfo match scores. Returns the current match cards in Cricinfo's public homepage snapshot, including match state, scores, and canonical scorecard URLs. This is a point-in-time feed, not a fixture archive or streaming subscription.
- **Params:** _none_

### `cricinfo_series`

- **HTTP:** `GET /cricinfo/series`
- **What:** Get a Cricinfo series schedule and standings. Returns a series's match schedule and standings from its dedicated page. `series_id` must be the slug-and-ID portion of a canonical Cricinfo series URL, such as `indian-premier-league-2024-1410320`.
- **Params:** `series_id` (string, **required**) — Slug-and-ID portion of a canonical series URL

### `cricinfo_squads`

- **HTTP:** `GET /cricinfo/squads`
- **What:** Get a Cricinfo team squad. Returns recent public squad announcements and player rosters from a Cricinfo team profile, including player roles and withdrawal or overseas markers when published.
- **Params:** `url` (string, **required**) — Canonical Cricinfo team profile URL

### `cricinfo_stats`

- **HTTP:** `GET /cricinfo/stats`
- **What:** Query Cricinfo Statsguru. Returns a bounded Statsguru table. `class` must be one of `1`, `2`, `3`, `4`, `5`, `6`, `8`, `9`, `10`, `11`, `12`, `20`, `21`, `22`, or `23`; `type` must be one of `batting`, `bowling`, `fielding`, `allround`, `fow`, `team`, `official`, or `aggregate`; `view` may be `innings`, `match`, `series`, `ground`, `host`, `opposition`, `year`, or `season`.
- **Params:** `class` (integer, **required**) — Statsguru match-class. Allowed values: 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 20, 21, 22, 23; `ground` (string, optional) — Numeric ground identifier; `host` (string, optional) — Numeric host-country identifier; `limit` (integer, optional) — Maximum rows returned, from 1 to 100; `opposition` (string, optional) — Numeric opposition team identifier; `orderby` (string, optional) — Statsguru sort column; `orderby_desc` (boolean, optional) — Sort descending when true; `player` (string, optional) — Numeric Cricinfo player identifier; `season` (string, optional) — Season formatted as YYYY or YYYY/YY; `span_max` (string, optional) — Statsguru ending date; `span_min` (string, optional) — Statsguru starting date; `team` (string, optional) — Numeric Cricinfo team identifier; `type` (string, **required**) — Statsguru statistic family; `view` (string, optional) — Statsguru table view

### `cricinfo_story`

- **HTTP:** `GET /cricinfo/story`
- **What:** Get a Cricinfo story. Returns a public Cricinfo news article, match report, preview, or live blog. The response includes stable story metadata, typed content blocks, live-blog entries when present, and related links.
- **Params:** `url` (string, **required**) — Canonical Cricinfo story, report, preview, or live-blog URL

### `cricinfo_team`

- **HTTP:** `GET /cricinfo/team`
- **What:** Get a Cricinfo team profile. Returns public team identity, profile text, recent fixtures and results, and the rolling batting and bowling leaders shown on a Cricinfo team page.
- **Params:** `url` (string, **required**) — Canonical Cricinfo team profile URL

### `cricinfo_team_schedule`

- **HTTP:** `GET /cricinfo/team/schedule`
- **What:** Get a Cricinfo team match schedule. Returns a cricket team's recent fixtures and results from its Cricinfo team page, given as the required `url`, which must be a canonical `https://www.cricinfo.com/team/...` address. The response has the team's id, name and slug, and matches with series, format, state, status text, team scores and scorecard URL.
- **Params:** `url` (string, **required**) — Canonical Cricinfo team URL

### `cricinfo_teams`

- **HTTP:** `GET /cricinfo/teams`
- **What:** List Cricinfo teams. Returns Cricinfo's team directory with no parameters, organised into titled groups such as popular international teams. Each team has its id, name, slug, abbreviation, country, logo URL and primary colour where Cricinfo gives them, and whether it is a national side.
- **Params:** _none_

### `cricinfo_venue`

- **HTTP:** `GET /cricinfo/venue`
- **What:** Get a Cricinfo cricket-ground profile. Returns structured metadata, associated home teams, and the editorial profile for a public Cricinfo cricket-ground page. `url` must be a canonical `https://www.cricinfo.com/cricket-grounds/...` or legacy `/ci/content/ground/...html` URL.
- **Params:** `url` (string, **required**) — Canonical Cricinfo cricket-ground URL

### `cricinfo_venue_matches`

- **HTTP:** `GET /cricinfo/venue/matches`
- **What:** Get matches at a Cricinfo venue. Returns upcoming fixtures and recent results listed on a public Cricinfo ground page. `url` must be a canonical `https://www.cricinfo.com/cricket-grounds/...` URL.
- **Params:** `url` (string, **required**) — Canonical Cricinfo cricket-ground URL

### `cricinfo_videos`

- **HTTP:** `GET /cricinfo/videos`
- **What:** Get Cricinfo videos. Returns a bounded snapshot of Cricinfo's public video hub, including curated, trending, and genre-associated video metadata. Media files are not downloaded by the endpoint.
- **Params:** `limit` (integer, optional) — Maximum videos returned, from 1 to 100
