# nascar-race-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**18 endpoints across 1 platform group(s).**

## NASCAR (18)

### `nascar_driver_standings`

- **HTTP:** `GET /nascar/standings/drivers/{series}`
- **What:** Get NASCAR driver championship standings. Returns the native racinginsights points rows for one series: position, playoff rank, points, playoff points, deltas, starts, poles, wins, stage wins, top 5/10, laps led, DNFs, driver id/name, car number and manufacturer. There is no season selector: the upstream path's year segment does not key the season (the 2024 object holds the 2025 standings and the 2025 and 2026 objects are identical 2026 standings), so the service reads the current UTC year's published object, falling back to the previous year's object while the new season is not yet published. The series must be in that season's race feed.
- **Params:** `series` (integer, **required**) — Source series ID from series discovery (current season)

### `nascar_final_driver_standings`

- **HTTP:** `GET /nascar/standings/final-drivers/{season}/{series}`
- **What:** Get NASCAR driver points for a past or current season. Returns the native season-keyed driver points rows for one season and series: position, driver id and name, points, points earned, playoff points and rank, deltas, starts, poles, wins, stage wins, top 5/10, laps led, DNFs, winnings, car number and manufacturer. Unlike nascar-driver-standings, which always reads the current table, this route selects the season: Objects were published for all three series in every season with a race feed (2015 onward) and the series must be in that season's race feed. Season is a native resource key.
- **Params:** `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series discovery

### `nascar_lap_averages`

- **HTTP:** `GET /nascar/race/{season}/{series}/{race}/lap-averages`
- **What:** Get NASCAR practice lap averages for a race weekend. Returns the native lap-averages sessions: each titled session lists every car with its overall average and rank, best lap and rank, and consecutive 5/10/15/20/25/30-lap averages and ranks (999 and a null rank mean the car did not run that many consecutive laps). Some races publish none; a denied object stays a source error. The race must belong to the selected season and series.
- **Params:** `race` (integer, **required**) — Source race ID from the selected season and series; `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series discovery

### `nascar_lap_notes`

- **HTTP:** `GET /nascar/race/{season}/{series}/{race}/lap-notes`
- **What:** Get NASCAR lap-by-lap race notes. Returns the native lap-notes feed keyed by lap number; every note keeps its note id, text, flag state and the driver ids it mentions. Lap 0 carries pre-race notes such as qualifying incidents and penalties. The race must belong to the selected season and series.
- **Params:** `race` (integer, **required**) — Source race ID from the selected season and series; `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series discovery

### `nascar_lap_times`

- **HTTP:** `GET /nascar/race/{season}/{series}/{race}/lap-times`
- **What:** Get NASCAR lap-by-lap times for a race. Returns the native lap-times feed: one row per car (number, full name, manufacturer, running position, NASCAR driver id) with every lap's time, speed and running position, plus the per-lap flag states. A full Cup race is about 0.7 MB; driver_id keeps only that car's rows (all flag rows stay), and a driver who did not run returns an empty laps list. The race must belong to the selected season and series.
- **Params:** `driver_id` (integer, optional) — Optional NASCAR driver id (NASCARDriverID) to keep one car's laps; `race` (integer, **required**) — Source race ID from the selected season and series; `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series discovery

### `nascar_live_feed`

- **HTTP:** `GET /nascar/live-feed`
- **What:** Get NASCAR’s latest published global session feed. Preserves the native anonymous feed and its source identity and timestamps. This resource does not accept series or historical selectors.
- **Params:** _none_

### `nascar_live_points`

- **HTTP:** `GET /nascar/live-points`
- **What:** Get NASCAR live projected points. Returns the native live-points rows of the session published last: driver id and name, car number, points position and points, deltas, points earned this race, stage points/winners, wins, top 5/10, poles and the chase, eligibility, rookie and fastest-lap flags. Outside a live session the race, series and run ids are 0 and the rows are the latest published standings. No query selectors are accepted.
- **Params:** _none_

### `nascar_loop_data`

- **HTTP:** `GET /nascar/race/{season}/{series}/{race}/loop-data`
- **What:** Get NASCAR loop data (advanced driver stats) for a race. Returns the native loopstats rows: race id/name, series, scheduled and actual laps, and per driver the start, mid-race, finish, closing, best, worst and average positions, green-flag passes and times passed, passing differential, quality passes, fastest laps, top-15 laps, laps led, laps run and driver rating. A race the source publishes as null loop data is a 404. The race must belong to the selected season and series.
- **Params:** `race` (integer, **required**) — Source race ID from the selected season and series; `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series discovery

### `nascar_manufacturer_standings`

- **HTTP:** `GET /nascar/standings/manufacturers/{season}/{series}`
- **What:** Get NASCAR manufacturer standings for a season. Returns the native manufacturer-points rows for one season and series: position, manufacturer, points, wins, delta to the leader, and the source URL and logo. Position and delta stay native strings (the leader's delta is LEADER). Season is a native resource key; the series must be in that season's race feed.
- **Params:** `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series discovery

### `nascar_owner_standings`

- **HTTP:** `GET /nascar/standings/owners/{season}/{series}`
- **What:** Get NASCAR owner (car) standings for a season. Returns the native owners-points rows for one season and series: position, owner id/name, vehicle number, points, bonus points, deltas, starts, poles, wins, top 5/10, DNFs and winnings. An empty published array (for example 2025 Cup) is returned as an empty list. Season is a native resource key; the series must be in that season's race feed.
- **Params:** `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series discovery

### `nascar_pit_stops`

- **HTTP:** `GET /nascar/race/{season}/{series}/{race}/pit-stops`
- **What:** Get NASCAR pit stops for a race. Returns every native live-pit-data row: vehicle number, driver name, manufacturer, leader lap and lap count, pit-in/out flag states, race times and ranks, total, stop, in-travel and out-travel durations, stop type, which tires changed, the laps before and after, and positions gained or lost. Exhibition races may not publish pit data (the denied object stays a source error). The race must belong to the selected season and series.
- **Params:** `race` (integer, **required**) — Source race ID from the selected season and series; `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series discovery

### `nascar_race_live_feed`

- **HTTP:** `GET /nascar/race/{season}/{series}/{race}/live-feed`
- **What:** Get a NASCAR race's last published session snapshot. Returns the native per-race live_feed: race, run and series ids, run name and type, lap and flag state, track, stage, caution and lead-change counts, and every vehicle row with its driver, timing, positions and pit stops. It is the last session the source published for that race (usually the final race state, sometimes a later run such as a test session), not a promise of a running session. The race must belong to the selected season and series and the body must carry that race and series id.
- **Params:** `race` (integer, **required**) — Source race ID from the selected season and series; `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series discovery

### `nascar_race_weekend`

- **HTTP:** `GET /nascar/weekend/{season}/{series}/{race}`
- **What:** Get NASCAR race-weekend results and sessions. Returns all native weekend_race and weekend_runs rows for a discovered race, preserving source result fields, run types and timestamps. The race must belong to the selected native season/series; driver biography fields (hometown, date of birth, age) are returned when the source publishes them. No ranking, status inference or local series filtering is performed.
- **Params:** `race` (integer, **required**) — Source race ID from selected season and series; `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series/race discovery

### `nascar_races`

- **HTTP:** `GET /nascar/races`
- **What:** Get the current-season NASCAR race feed. Preserves the native anonymous feed and its source identity and timestamps. This resource does not accept series or historical selectors.
- **Params:** _none_

### `nascar_schedule`

- **HTTP:** `GET /nascar/schedule/{season}/{series}`
- **What:** Get the NASCAR session schedule for a season and series. Returns every native schedule-feed row: event name (practice, qualifying, race), race id and name, track id and name, run type, and local and UTC start/end times. The feed can list a few races beyond the season race feed (the 2025 Cup schedule lists early 2026 events); rows are checked for the selected series. Season is a native resource key.
- **Params:** `season` (integer, **required**) — Four-digit native season; `series` (integer, **required**) — Source series ID from series discovery

### `nascar_season_races`

- **HTTP:** `GET /nascar/races/{season}`
- **What:** Get a NASCAR season race feed. Returns the complete published source series groups for a native calendar year. Discover race and series IDs here before requesting a weekend. Year is a source resource key, not a guarantee that every historical/future file is published; missing or denied source objects remain errors.
- **Params:** `season` (integer, **required**) — Four-digit native season year

### `nascar_series`

- **HTTP:** `GET /nascar/series`
- **What:** Discover NASCAR source series IDs. Returns every native series ID and source group key in a published season feed. No marketing label or unavailable season inventory is invented. Omission selects the current UTC calendar year.
- **Params:** `season` (integer, optional) — Published native season; omission uses current UTC year

### `nascar_tracks`

- **HTTP:** `GET /nascar/tracks`
- **What:** Get the NASCAR track catalog. Returns every native track item: track id, name and short name, surface, type, length, banking, turns, frontstretch/backstretch lengths, capacity, year built, owner, address, description, images, links and the track's race listing. Use it to discover the track_id values that race, schedule and live feeds carry. No query selectors are accepted.
- **Params:** _none_
