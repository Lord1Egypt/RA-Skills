# indeed-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Endpoints this skill uses, grouped by platform. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**4 endpoints across 1 platform group(s).**

## Indeed (4)

### `indeed_countries`

- **HTTP:** `GET /indeed/countries`
- **What:** Indeed country sites. Lists the Indeed country sites accepted by the optional `country` parameter of indeed-search, indeed-job and indeed-locations-suggest: ISO 3166-1 alpha-2 code, name, the site's hostname (used for posting links) and its default locale. `default_country` (`US`) is used when `country` is omitted. The list is the set verified live against Indeed's GraphQL API on 2026-12-09 by sweeping every ISO code: other codes are rejected by Indeed as not a valid Indeed site, so the API rejects them with 400. `GB` is the United Kingdom (`UK` is not accepted) and `AQ` is Indeed's worldwide site.
- **Params:** _none_

### `indeed_job`

- **HTTP:** `GET /indeed/job`
- **What:** Indeed job detail. Returns one Indeed job posting by its job key (the `job_key` field returned by search). A job key from any country site resolves; `country` and `locale` choose the language of labels such as attributes and occupations, and `url` links to the posting's own country site.
- **Params:** `country` (string, optional) — Indeed country site, an ISO 3166-1 alpha-2 code listed by GET /indeed/countries (case-insensitive; GB for the UK, AQ for Indeed's worldwide site). Omit for the US site. Unsupported codes return 400.; `jk` (string, **required**) — Indeed job key (16-character hex); `locale` (string, optional) — Label language as language-REGION (ISO 639-1 language, for example de-DE or en-US). Omit for the country site's default_locale from GET /indeed/countries.

### `indeed_locations_suggest`

- **HTTP:** `GET /indeed/locations/suggest`
- **What:** Indeed location suggestions. Returns Indeed's own location-search autocomplete suggestions for a partial location string -- the same suggestions the app's search bar offers -- for building a valid `l` value for search. `country` picks the Indeed site whose places are suggested (default US).
- **Params:** `country` (string, optional) — Indeed country site, an ISO 3166-1 alpha-2 code listed by GET /indeed/countries (case-insensitive; GB for the UK, AQ for Indeed's worldwide site). Omit for the US site. Unsupported codes return 400.; `limit` (integer, optional) — Max suggestions to return, defaults to 10, maxes at 25; `locale` (string, optional) — Label language as language-REGION (ISO 639-1 language, for example de-DE or en-US). Omit for the country site's default_locale from GET /indeed/countries.; `q` (string, **required**) — Partial location text

### `indeed_search`

- **HTTP:** `GET /indeed/search`
- **What:** Indeed job search. Searches Indeed job postings by keyword and location on any of Indeed's 63 country sites (`country`, listed by GET /indeed/countries; default US). `sort` enum: `relevance` (default), `date`. Outside the US, page through results with `cursor`: `page` above 1 and `fromage` read the US web pages and are US-only.
- **Params:** `country` (string, optional) — Indeed country site, an ISO 3166-1 alpha-2 code listed by GET /indeed/countries (case-insensitive; GB for the UK, AQ for Indeed's worldwide site). Omit for the US site. Unsupported codes return 400.; `cursor` (string, optional) — Continue a search: the extras.pageInfo.nextCursor of the previous response (up to 512 base64 characters). Cannot be combined with page above 1 or fromage; `fromage` (integer, optional) — Only jobs posted within this many days; `l` (string, optional) — Location (city, state, or zip); `limit` (integer, optional) — Results per request, 1 to 100, defaults to 10. A limit other than 10 cannot be combined with page above 1 or fromage; `locale` (string, optional) — Label language as language-REGION (ISO 639-1 language, for example de-DE or en-US). Omit for the country site's default_locale from GET /indeed/countries.; `page` (integer, optional) — Page number, 1-based, defaults to 1; `q` (string, **required**) — Search keywords; `radius` (integer, optional) — Search radius in miles; `sort` (string, optional) — Sort order: relevance, date
