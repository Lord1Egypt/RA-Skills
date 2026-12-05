# itchio-game-jam-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**8 endpoints across 1 platform group(s).**

## itch.io (8)

### `itchio_jam_calendar`

- **HTTP:** `GET /itchio/jams/calendar`
- **What:** Get itch.io game-jam calendar. Returns every jam in the public calendar payload, preserving source IDs, relative detail URLs, dates, joined counts, hue and optional featured/highlight values. Dates remain source strings. The calendar is a source-selected window, not an exhaustive archive. Participant, duration and featured UI filters operate locally and are not server query parameters.
- **Params:** _none_

### `itchio_jams_browse`

- **HTTP:** `GET /itchio/jams/browse`
- **What:** Browse itch.io game jams. Follows native timing/voting/featured/participation filters and context-specific sorts. Preserves source cards, host links, dates, display counts, result links, ordering and page links. Explicit empty pages return an empty array. The /jams landing grid supports page1 only and has no pagination field.
- **Params:** `page` (integer, optional) — One-based native page; `path` (string, optional) — Native relative path from jam options

### `itchio_jams_entries`

- **HTTP:** `GET /itchio/jams/entries`
- **What:** Read itch.io game-jam submissions. Resolves the current native submissions JSON URL from the public jam page and returns its full published document. Preserves source ordering, entry and project ID namespaces, generated_on, zero counts, contributor credits and optional project metadata. The upstream UI filters, sorts and paginates this document locally; this endpoint accepts no server-side filter, sort or page parameters. Account, rating and custom private submission data are excluded.
- **Params:** `path` (string, **required**) — Native relative /jam/slug/entries path linked by a public jam

### `itchio_jams_options`

- **HTTP:** `GET /itchio/jams/options`
- **What:** Discover itch.io game-jam filters and sorts. Returns every visible filter-group value, selected choice, clear-filter path and contextual sort. At /jams returns native landing-page browse links. Follow returned paths without guessing parameter translations. Account, hosting, joining and rating operations are excluded.
- **Params:** `path` (string, optional) — Native relative jam destination

### `itchio_jams_overview`

- **HTTP:** `GET /itchio/jams/overview`
- **What:** Read itch.io game-jam overview. Returns the jam's native identity, date strings, optional voting deadline, hosting credits/links, description text, status text, banner, display statistics and navigation. Preserves upcoming, active, voting and finished page metadata without computing a phase or countdown. Account and participation actions are excluded.
- **Params:** `path` (string, **required**) — Native relative /jam/slug destination from jam browse

### `itchio_jams_results`

- **HTTP:** `GET /itchio/jams/results`
- **What:** Read itch.io game-jam results. Reads a published per-criterion ranking page. Criteria must belong to the selected jam's live discovery menu. Preserves native ties, rank text, adjusted/raw score strings (including n/a), creator credits, submission links and relative pagination. No derived rankings or account actions.
- **Params:** `page` (integer, optional) — One-based native page; `path` (string, **required**) — Relative result destination from jam results options

### `itchio_jams_results_options`

- **HTTP:** `GET /itchio/jams/results/options`
- **What:** Discover itch.io game-jam ranking criteria. Returns every visible criterion label and native results path for one jam, including the default/primary selection. Criteria are host-defined and may include manual rankings or Overall. Use a root /jam/slug/results path linked from jam browse. Hidden or unpublished results are unavailable.
- **Params:** `path` (string, **required**) — Root relative /jam/slug/results destination

### `itchio_jams_submission`

- **HTTP:** `GET /itchio/jams/submission`
- **What:** Read itch.io jam submission metadata and scores. Returns the public submission's project/jam identity, title, summary, submitter credits and published per-criterion rank/score/raw-score strings. Preserves n/a manual scores and source ordering. results_available:false means the anonymous page provides no published score table; it does not assert that private or future results do not exist. Individual votes, comments, arbitrary custom answers, judge feedback and account actions are excluded.
- **Params:** `path` (string, **required**) — Native relative /jam/slug/rate/project-id link from entries or results
