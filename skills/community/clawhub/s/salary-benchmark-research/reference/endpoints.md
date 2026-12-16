# salary-benchmark-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**4 endpoints across 1 platform group(s).**

## Levels.fyi (4)

### `levelsfyi_company_search`

- **HTTP:** `GET /levelsfyi/company-search`
- **What:** Search Levels.fyi companies by name. Matches Levels.fyi companies by name or prefix and returns each match's display name, slug, icon, entity type, source ranking position and parent. Use it to discover the slug that levelsfyi-company and the company_slug filter on levelsfyi-salaries accept. Results are the source's own ranking order; a query that matches nothing is an honest empty result.
- **Params:** `query` (string, **required**) — Company name or prefix, 1 to 80 characters

### `levelsfyi_job_families`

- **HTTP:** `GET /levelsfyi/job-families`
- **What:** List Levels.fyi job families and their categories. Returns the complete Levels.fyi job-family directory: each family's slug, numeric id, display name, category, aliases, icon and description. Use it to discover the job_family_slug value that levelsfyi-salaries, levelsfyi-top-companies and levelsfyi-histogram require. The directory is the source's own list, returned in source order with no filtering or paging, and it is the only place these slugs are published.
- **Params:** _none_

### `levelsfyi_locations`

- **HTTP:** `GET /levelsfyi/locations`
- **What:** Resolve Levels.fyi location slugs to ids and currency. Resolves one to twenty Levels.fyi location slugs into their numeric id, type, display name, latitude and longitude when published, state and ISO country code, country name, local currency and default salary interval. Use it to discover the country_id that levelsfyi-salaries and levelsfyi-top-companies accept, and the location_slug that levelsfyi-histogram requires. Unknown slugs are rejected by the source wholesale rather than partially resolved, so a 404 means none of the supplied slugs exists.
- **Params:** `slugs` (string, **required**) — Comma-separated location slugs, up to 20, for example united-states

### `levelsfyi_salaries`

- **HTTP:** `GET /levelsfyi/salaries`
- **What:** Read published Levels.fyi salary submissions. Returns the newest published salary submissions for one job family: company, company slug and icon, title, level, focus tag, years of experience, tenure and time at level, offer date, location with country, DMA and city ids, work arrangement, employment type, compensation perspective and salary format, base salary, total compensation, base salary currency, the caller's currency and the source's exchange rate, company size and funding stage, and the source's redaction and anonymisation flags. Pass a job_family_slug from levelsfyi-job-families; country_ids from levelsfyi-locations, currency from levelsfyi-currencies, company_slug from levelsfyi-company-search and focus_tag_slug from levelsfyi-focus-tags each narrow the set. The source publishes only the first page of any filter: offset 0 is the only offset it accepts and limit tops out at 20, so this route returns the newest 1 to 20 rows and does not advertise further pages. total is the source's own match count for the filter, so total greater than count means more rows exist than this page carries. Rows the source redacts are returned with is_redacted or anonymise set rather than dropped; fields the source publishes as the boolean false or as a range label ("2-4", "11+") are represented rather than coerced.
- **Params:** `company_slug` (string, optional) — Restrict to one company slug from levelsfyi-company-search; `country_ids` (string, optional) — Comma-separated country ids from levelsfyi-locations; omit for no country filter; `currency` (string, optional) — ISO-4217 currency code from levelsfyi-currencies; defaults to USD; `focus_tag_slug` (string, optional) — Restrict to one focus tag slug from levelsfyi-focus-tags; `job_family_slug` (string, **required**) — Job family slug from levelsfyi-job-families; `limit` (integer, optional) — Rows to return, 1 to 20; defaults to 20
