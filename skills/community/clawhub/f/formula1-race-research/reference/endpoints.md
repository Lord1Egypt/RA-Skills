# formula1-race-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**28 endpoints across 1 platform group(s).**

## Formula1 (28)

### `formula1_driver`

- **HTTP:** `GET /formula1/driver`
- **What:** One Formula 1 driver profile. Returns one driver profile: full name, team, nationality and car number, the season the statistics describe, the current-season statistics (grand prix and sprint results, points and positions) and the career statistics, plus identity facts such as date and place of birth. The nested-statistics label and value are kept as text so suffixed values such as "1 (x9)" survive unchanged.
- **Params:** `driver_slug` (string, **required**) — Driver profile slug from a season page or standings row, such as kimi-antonelli example(kimi-antonelli)

### `formula1_driver_grid`

- **HTTP:** `GET /formula1/driver-grid`
- **What:** The Formula 1 driver grid the site currently shows. Returns the current race grid: each driver's first and last name, team, nationality, team colour, profile slug and profile URL. The grid page has no season selector (a season query is ignored upstream), so the route describes the season the page header names and reports that season in the payload. The grid is the current race line-up and can be smaller than the standings row set, which also lists mid-season substitutes.
- **Params:** _none_

### `formula1_driver_season_results`

- **HTTP:** `GET /formula1/driver-season-results`
- **What:** One Formula 1 driver's race-by-race results for a season. Returns one driver's per-round results for a season: round, Grand Prix name, weekend date, the constructor the driver raced for in that round, finishing position or a non-numeric classification such as DNF, NC or DSQ, and the points scored. The page lists the rounds the driver appears in, not every round of the championship; each row's round is the championship round of its meeting, joined by meeting id from the season's results archive table, and is omitted when that meeting cannot be matched. The driver code is the page's real key; the slug only builds the URL and a wrong slug still serves the driver.
- **Params:** `driver_code` (string, **required**) — Uppercase driver code from formula1-driver-standings, such as ANDANT01 example(ANDANT01); `driver_slug` (string, optional) — Driver profile slug used only in the upstream URL; a placeholder is used when omitted example(kimi-antonelli); `season` (integer, optional) — Four-digit championship year, 1950 through the current season; defaults to the current season example(2026)

### `formula1_driver_standings`

- **HTTP:** `GET /formula1/driver-standings`
- **What:** Formula 1 drivers' championship standings. Returns one season's drivers' championship table: position, driver name and abbreviation, nationality, team, points, and the driver code, profile slug and standings URLs the page links to. The results archive covers 1950 through the current season.
- **Params:** `season` (integer, optional) — Four-digit championship year, 1950 through the current season; defaults to the current season example(2026)

### `formula1_filters`

- **HTTP:** `GET /formula1/filters`
- **What:** List the pinned Formula 1 request values. Returns the pinned value space the Formula1 routes validate locally: the eleven session-result views with their page labels, the four season awards, the accepted season range per route class, the current season, and the discovery notes for driver codes, team values, meeting ids and the two slug spaces. The site publishes no value-listing endpoint for these; the values are read from its own page navigation and covered by exact-set tests. No upstream call is made.
- **Params:** _none_

### `formula1_json_awards`

- **HTTP:** `GET /formula1/json/awards`
- **What:** Formula 1 season awards from the JSON API. Returns one season's award dropdown: the four award labels and the absolute extension path that returns each award's per-round winners. The award values match formula1-json-season-award's award enum.
- **Params:** `season` (integer, **required**) — Four-digit championship year, 1950 through next season example(2026)

### `formula1_json_constructors`

- **HTTP:** `GET /formula1/json/constructors`
- **What:** Formula 1 constructors from the JSON API. Returns one season's constructor dropdown: each team's value (the standings identifier), name, logo image and team colour codes. This is the discovery surface for the team value formula1-team-season-results accepts.
- **Params:** `season` (integer, **required**) — Four-digit championship year, 1950 through next season example(2026)

### `formula1_json_driver_assembly`

- **HTTP:** `GET /formula1/json/driver-assembly`
- **What:** One Formula 1 driver's editorial assembly. Returns one driver's full editorial assembly payload exactly as the API sends it: the driver reference and identifier, SEO copy, profile and logo images, shop link, results-archive CTA, pull quote, vertical video stories, gallery images and the related article/video assemblies. Use either `reference` (the alphanumeric driver code from formula1-json-drivers) or `identifier` (the driver slug), never both.
- **Params:** `identifier` (string, optional) — Driver identifier (lowercase letters and hyphens) such as alexander-albon example(alexander-albon); `reference` (string, optional) — Alphanumeric driver reference from formula1-json-drivers, such as ALEALB01 example(ALEALB01)

### `formula1_json_drivers`

- **HTTP:** `GET /formula1/json/drivers`
- **What:** Formula 1 driver codes from the JSON API. Returns one season's driver dropdown: each driver's code (the value formula1-driver-season-results and the HTML standings rows use), display names, name format, avatar image and team colour codes. A season with no driver entries returns an empty list.
- **Params:** `season` (integer, **required**) — Four-digit championship year, 1950 through next season example(2026)

### `formula1_json_editorial`

- **HTTP:** `GET /formula1/json/editorial`
- **What:** Formula 1 editorial JSON resources. Returns one editorial resource exactly as the API sends it: the season event listing (every round with its event slug, official name, circuit facts and dates), the driver listing, the constructor listing, the atom race calendar (meeting dates with city and timezone) or the results archive metadata. The resource is a closed set; every resource except race-calendar requires a season, and race-calendar rejects one.
- **Params:** `resource` (string, **required**) — Resource: events, driver-listing, constructor-listing, race-calendar or results-archive; `season` (integer, optional) — Four-digit championship year; required for events, driver-listing, constructor-listing and results-archive, and not accepted for race-calendar example(2026)

### `formula1_json_event_tracker`

- **HTTP:** `GET /formula1/json/event-tracker`
- **What:** Formula 1 event tracker: current season context and live-timing source. Returns the event tracker payload the site's own front end reads: the current season context (season year, current or next meeting key, event and season state), the current meeting's identity and dates, the live-timing and static replay base URLs, and any published race results. This is the current-event surface; the URLs it names are not fetched by any route (live timing stays out of scope).
- **Params:** _none_

### `formula1_json_meeting_datasets`

- **HTTP:** `GET /formula1/json/meeting-datasets`
- **What:** Formula 1 session datasets for one meeting, from the JSON API. Returns one meeting's dataset dropdown: each dataset's label, its relative path (with the meeting or session parameters), whether it is a session result, whether it is available and the editorial session type. This is the discovery surface for the dataset values formula1-json-results accepts for that meeting; a sprint dataset appears only on sprint weekends.
- **Params:** `meeting` (integer, **required**) — Numeric meeting id from formula1-json-meetings example(1299); `season` (integer, **required**) — Four-digit championship year example(2026)

### `formula1_json_meetings`

- **HTTP:** `GET /formula1/json/meetings`
- **What:** Formula 1 meeting ids from the JSON API. Returns one season's meeting dropdown from formula1.com's own JSON API: each meeting's numeric id, name, country code and ISO country name, and which one the site marks as current. Use the id with formula1-json-results and formula1-json-meeting-datasets; the JSON API requires the site's embedded public-bundle key, which this service rediscovers on first use and refreshes when the gateway rejects it.
- **Params:** `season` (integer, **required**) — Four-digit championship year, 1950 through next season example(2026)

### `formula1_json_race_assembly`

- **HTTP:** `GET /formula1/json/race-assembly`
- **What:** One Formula 1 race weekend's editorial assembly. Returns one race weekend's full editorial assembly payload exactly as the API sends it: the structured data (fomRaceId, season, identifier, SEO copy, brand colour and images), the session schedule (race.meetingSessions with session codes, names and UTC start/end times), the circuit description, session link sets, promotional content and the related article/video assemblies. Use either `meeting` or `season`+`identifier`, never both. Identifiers match the race-hub event slugs from formula1-race-calendar.
- **Params:** `identifier` (string, optional) — Race identifier (lowercase letters, numbers, hyphens) such as brazil; required with season example(brazil); `meeting` (integer, optional) — Numeric meeting id from formula1-json-meetings; use it alone example(1299); `season` (integer, optional) — Four-digit championship year for the season+identifier mode example(2026)

### `formula1_json_results`

- **HTTP:** `GET /formula1/json/results`
- **What:** One Formula 1 session dataset's rich JSON payload. Returns one session dataset's full JSON payload for a meeting, exactly as formula1.com's own API returns it: session metadata, the result rows with every field the API sends, classification codes, gaps, lap counts, points, qualifying segment times and the meeting block. The dataset is the closed set from formula1-json-meeting-datasets; practice requires its numbered session and every other dataset rejects one. The payload is kept verbatim in data, so no rich field is reshaped or dropped.
- **Params:** `dataset` (string, **required**) — Dataset: race, qualifying, starting-grid, pitstops, fastestlaps, sprint, sprint-grid, sprint-shootout or practice; `meeting` (integer, **required**) — Numeric meeting id from formula1-json-meetings example(1299); `session` (integer, optional) — Practice session, 1 to 3; required for the practice dataset and rejected for the others example(1)

### `formula1_json_season_award`

- **HTTP:** `GET /formula1/json/season-award`
- **What:** One Formula 1 season award's rich JSON payload. Returns one season award extension payload exactly as the API sends it: the award text, call-to-action, article or video tags, and the per-round winner data with classified times, driver and team references. The award enum is the closed set the JSON API publishes; a season that predates an award is a valid empty data list.
- **Params:** `award` (string, **required**) — Award: fastest-laps, pole-positions, fastest-pit-stops or driver-of-the-day; `season` (integer, **required**) — Four-digit championship year example(2026)

### `formula1_json_team_assembly`

- **HTTP:** `GET /formula1/json/team-assembly`
- **What:** One Formula 1 team's editorial assembly. Returns one team's full editorial assembly payload exactly as the API sends it: the team key and identifier, SEO copy, profile and logo images, shop link, profile text, vertical video stories, gallery images and the related article/video assemblies. Use either `key` (the numeric teamKey from formula1-json-editorial resource=constructor-listing) or `identifier` (the team slug), never both.
- **Params:** `identifier` (string, optional) — Team identifier (lowercase letters, numbers and hyphens) such as mercedes example(mercedes); `key` (string, optional) — Numeric team key from the constructor listing, such as 543 example(543)

### `formula1_meetings`

- **HTTP:** `GET /formula1/meetings`
- **What:** Formula 1 meetings with numeric meeting ids for one season. Returns one season's Grand Prix weekends in championship order with the site's numeric meeting id, the results-archive slug, the Grand Prix name, the weekend date and the winner's race result once the round has run. The meeting id is the only stable race key and is the selector the session-results route takes; on a detail URL the season and slug segments are decorative.
- **Params:** `season` (integer, optional) — Four-digit championship year, 1950 through the current season; defaults to the current season example(2026)

### `formula1_race_calendar`

- **HTTP:** `GET /formula1/race-calendar`
- **What:** Formula 1 race calendar for one season. Returns the season's published calendar: every Grand Prix weekend including future rounds and pre-season testing, with the race-hub event slug, the short and official event names, the host country, the parsed weekend start and end dates, the completed marker and the championship round. The event slug is the race-hub selector and is a different slug space from the results-archive slug; winners come from the season-results route.
- **Params:** `season` (integer, optional) — Four-digit championship year, 2018 through next season; defaults to the current season example(2026)

### `formula1_race_hub`

- **HTTP:** `GET /formula1/race-hub`
- **What:** One Formula 1 race weekend hub. Returns one race weekend's hub: the event's official name, description, host location and weekend bounds from the page's schema.org structured data, the published session schedule with UTC start and end times, the circuit facts (length, first Grand Prix, lap count) and, once the race has run, the top-five result table. The event slug is the race-hub slug from formula1-race-calendar and is a different slug space from the results-archive slug.
- **Params:** `event_slug` (string, **required**) — Race-hub event slug from formula1-race-calendar, such as brazil or united-arab-emirates example(brazil); `season` (integer, optional) — Four-digit championship year, 2018 through next season; defaults to the current season example(2026)

### `formula1_season_awards`

- **HTTP:** `GET /formula1/season-awards`
- **What:** Formula 1 season award winners by round. Returns one season award's per-round winner list: the DHL Fastest Lap, Pirelli Pole Position, DHL Fastest Pit Stop (a team award) or Salesforce Driver of the Day. Each row carries the round, numeric meeting id, Grand Prix name, winner and the award time where the page renders one. An award the site does not publish for the requested season returns HTTP 400 with an explicit message.
- **Params:** `award` (string, **required**) — Season award: fastest-laps, pole-positions, fastest-pit-stops or driver-of-the-day; `season` (integer, optional) — Four-digit championship year, 1950 through the current season; defaults to the current season example(2026)

### `formula1_season_results`

- **HTTP:** `GET /formula1/season-results`
- **What:** Formula 1 season results table. Returns one season's completed rounds: round number, numeric meeting id, results-archive slug, Grand Prix name, weekend date, race winner with abbreviation, winning team, lap count and race time. A season that has not started yet is a valid empty result.
- **Params:** `season` (integer, optional) — Four-digit championship year, 1950 through the current season; defaults to the current season example(2026)

### `formula1_seasons`

- **HTTP:** `GET /formula1/seasons`
- **What:** Formula 1 seasons published by the results archive. Returns every championship season the formula1.com results archive publishes, newest first, with the season the site currently defaults to marked as current. This is the discovery surface for the season parameter the other Formula 1 routes accept: the archive covers 1950 through the current season.
- **Params:** _none_

### `formula1_session_results`

- **HTTP:** `GET /formula1/session-results`
- **What:** One Formula 1 session result table by meeting id. Returns one session's classified table for a meeting: race, qualifying, starting grid, practice 1 to 3, pit-stop summary, fastest laps or the three sprint sessions. The meeting id is the real selector; the season and slug parameters only build the upstream URL and are decorative on the site's own detail pages. A session the site has no data for (a sprint view on a non-sprint weekend, or a practice session the weekend did not run) is a valid empty result.
- **Params:** `meeting_id` (integer, **required**) — Numeric meeting id from formula1-meetings, such as 1299 example(1299); `meeting_slug` (string, optional) — Results-archive slug used in the upstream URL only; the meeting id selects the data. Defaults to a fixed placeholder example(brazil); `season` (integer, optional) — Four-digit season used in the upstream URL only; the meeting id selects the data. Defaults to the current season example(2026); `session` (string, **required**) — Session view: race-result, qualifying, starting-grid, practice-1, practice-2, practice-3, pit-stop-summary, fastest-laps, sprint-results, sprint-grid or sprint-qualifying

### `formula1_team`

- **HTTP:** `GET /formula1/team`
- **What:** One Formula 1 team profile. Returns one team profile: team name, the current drivers the profile lists with their profile slugs, the season the statistics describe, the current-season statistics and the career statistics, plus profile facts such as full team name, base, team chief and power unit.
- **Params:** `team_slug` (string, **required**) — Team profile slug from a season page or standings row, such as mercedes example(mercedes)

### `formula1_team_grid`

- **HTTP:** `GET /formula1/team-grid`
- **What:** The Formula 1 team grid the site currently shows. Returns the current team grid: each team's name, team colour, profile slug, profile URL and the drivers the card names. The team page has no season selector (a season query is ignored upstream), so the route describes the season the page header names and reports that season in the payload.
- **Params:** _none_

### `formula1_team_season_results`

- **HTTP:** `GET /formula1/team-season-results`
- **What:** One Formula 1 team's race-by-race points for a season. Returns one team's per-round points for a season: round, Grand Prix name, weekend date and the points the team scored in that round. The page lists the rounds the team appears in; each row's round is the championship round of its meeting, joined by meeting id from the season's results archive table, and is omitted when that meeting cannot be matched. The team value comes from formula1-team-standings and the upstream page matches it case-insensitively, so Mercedes and mercedes both serve the same team.
- **Params:** `season` (integer, optional) — Four-digit championship year, 1950 through the current season; defaults to the current season example(2026); `team` (string, **required**) — Results-archive team value from formula1-team-standings, such as Mercedes or Williams-Renault; matched case-insensitively example(Mercedes)

### `formula1_team_standings`

- **HTTP:** `GET /formula1/team-standings`
- **What:** Formula 1 constructors' championship standings. Returns one season's constructors' championship table: position, team, points and the team standings URL. The constructors' championship started in 1958; a pre-1958 season returns available=false with an empty table, and a season the site has not published yet returns an empty table.
- **Params:** `season` (integer, optional) — Four-digit championship year, 1950 through the current season; defaults to the current season example(2026)
