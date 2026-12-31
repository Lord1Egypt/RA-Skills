# Renidly Data API — Reference

Base: `https://renidly.com/api/data/v1` · Auth: `X-renidly-apikey` header · Envelope, errors, credits: see `SKILL.md`.

The Data API serves a clean, deduplicated dataset of B2B professional records — people, organizations, institutions, skills, job-change events, and workforce data — addressable by stable opaque IDs (`prsn_`, `org_`, `inst_`, `skl_`) or rich filters. List endpoints are cursor- or page-paginated (paging fields sit in a `pagination` object). Single-record lookups that resolve nothing return `200` with `success:false` + a not-found `error_code` and are billed (a real lookup ran); a malformed id is a free `400`.

## Endpoint index

| Method & path | Purpose |
|---|---|
| `GET /health` | Liveness probe (no key, free) |
| `GET /people/profile` | One professional record by id or handle |
| `GET /people/search` | Filter professional records |
| `POST /people/batch/enrich` | Submit a bulk people-enrichment job |
| `GET /people/batch/enrich` | Track a people-enrichment job |
| `GET /companies/company` | One organization by id or slug |
| `GET /companies/search` | Filter organizations |
| `GET /companies/employees` | People at an organization |
| `POST /companies/batch/enrich` | Submit a bulk company-enrichment job |
| `GET /companies/batch/enrich` | Track a company-enrichment job |
| `GET /institutions/institution` | One institution by normalized name |
| `GET /institutions/search` | Search institutions by name |
| `GET /institutions/alumni` | Alumni / students of an institution |
| `GET /skills/skill` | One skill by `skl_` id |
| `GET /skills/search` | Search the skill catalog by name |
| `GET /job-changes/search` | Recent join / leave / title-change events |
| `GET /companies/workforce` | One organization's workforce metrics |
| `GET /companies/headcount` | An organization's monthly headcount, hires, departures |
| `GET /companies/talent-flows` | Where an organization's people go / come from |
| `GET /workforce/indexes` | World / country / industry monthly headcount |
| `GET /workforce/rankings` | Workforce leaderboards |
| `GET /workforce/companies` | Organizations with workforce data |

---

## People

### GET /people/profile
One complete professional record.
- **Params (one required):** `id` (opaque `prsn_…`, preferred/stable) **or** `handle` (profile handle; may change).
- **Returns:** full record — identifiers, name fields, headline, summary, current & historical positions (with organization id/name/slug/url), education, skills, certifications, languages, projects, publications, geo, audience size, flags (`is_creator`, `is_premium`, `is_open_to_work`, `is_hiring`, `is_influencer`), volunteering. Positions are under `full_positions`.
- **Not found:** `200`, `success:false`, `error_code` `1010` (billed).

### GET /people/search
Filter professional records; cursor-paginated. Combine filters with AND.
- **Text filters:** `first_name`, `last_name`, `headline`, `summary`, `geo_city`, `title` (min 3 chars each where free-text).
- **Keyword/exact:** `geo_country_code`, `primary_language`, `is_creator`, `is_premium`, `organization_slugs` (comma-sep), `institution_ids` (comma-sep `inst_`), `certifications`, `certification_authority`, `speaks_language`.
- **Skills:** `skills` (comma-sep normalized names), `skills_match` (`any` default | `all`), `skill_count_min`, `skill_count_max`.
- **Scope:** `current_only` (bool — restrict title/company matches to current positions).
- **Career/tenure:** `last_change_within_days`, `last_change_type` (`joined`|`left`|`title_change`), `tenure_min_years`, `tenure_max_years`, `company_count_min`, `company_count_max`, `current_company_count_min`, `is_boomerang`.
- **Education:** `education_level`, `degree`, `field_of_study`.
- **Relational (combine with at least one filter above):** `follower_count_min`, `company_size_min`/`company_size_max`, `industry` (comma-sep, ≤20), `experience_min_years`, `function` (needs `function_min_years`), `description` (min 3), `exclude_titles`, `exclude_organization_slugs`, `exclude_industries`.
- At least one filter is required. `institution_ids` takes ≤20; `certification_authority`, `degree`, `field_of_study` and each `certifications` entry are min 3.
- **Paging:** `cursor` (opaque; omit for first page), `limit` (1–50, default 20). Response carries `pagination.has_more` + `pagination.next_cursor`.

### POST /people/batch/enrich  ·  GET /people/batch/enrich
Async bulk enrichment of up to 1000 people. See `SKILL.md` → “Batch / async jobs”.
- **Submit body:** `{ "ids": ["prsn_…"], "handles": ["…"], "enrich_live": false }` — ids must carry the endpoint's prefix (else `400`); duplicates are dropped. `enrich_live` forces the freshest per-item resolution. Balance is pre-checked (`402`, `1080`, nothing charged). Returns `202` + `job_id`.
- **Track params:** `job_id` (required), `after` (numeric result cursor, start 0; ≤100 entries per page). Returns `status`, `error` (e.g. `insufficient_balance` when a job halts), `total`, `resolved`, `errors` (count of not-found items), `next_cursor`, a `not_found` list, and `profiles` keyed to the exact input you sent. Jobs expire after 6 h; unknown/expired → `404` (`1090`).

---

## Organizations (Companies)

### GET /companies/company
One organization record.
- **Params (one required):** `id` (opaque `org_…`, preferred) **or** `slug` (slug; may change).
- **Returns:** firmographics — name, slug, url, logo, description/tagline, industry, employee count & range, HQ + locations, founded date, specialties, audience size, Crunchbase URL when available.
- **Not found:** `200`, `success:false`, `error_code` `1020` (billed).

### GET /companies/search
Filter organizations; cursor-paginated.
- **Params:** `name` **or** `website` required (min 3 chars). Plus `staff_count_min`/`staff_count_max`, `follower_count_min`/`follower_count_max` (each `*_max` must exceed its `*_min`), `industries`, `industries_v2`, `hq_city` (min 3 each), `hq_country_code`, `founded`, `cursor`, `limit` (1–50, default 20).

### GET /companies/employees
People who work or worked at an organization; cursor-paginated. Filters combine with AND.
- **Params:** `slug` (required — the organization's slug). `current_only` (bool). `title` (partial-match job-title filter, min 3 chars — e.g. `software engineer`; combine with `current_only=true` to target a current role). `geo_country_code`, `geo_city` (min 3). `start_year` (1900–current) + optional `start_month` (1–12) to match people who started in that period. `sort` (`newest` | `oldest` | `recently_left` — use `recently_left` with `current_only=false`). `cursor`, `limit` (1–50, default 20).

### POST /companies/batch/enrich  ·  GET /companies/batch/enrich
Async bulk enrichment of up to 1000 organizations. Same shape as people batch (`ids` take `org_…`, `handles` take slugs); Track returns results under `companies`, keyed to your inputs, plus a `not_found` list.

---

## Institutions

### GET /institutions/institution
One institution.
- **Params:** `normalized_name` (required — lowercase, hyphenated; discover via institutions search). Returns name, normalized name, url, opaque `inst_` id. Not found → `200`, `error_code` `1040` (billed).

### GET /institutions/search
Partial-match search on institution name; page-paginated.
- **Params:** `name` (required, min 3). `page` (≥1, default 1), `limit` (1–50, default 20). Use it to discover an institution's `normalized_name` (for alumni) or its `inst_` id (for the people-search `institution_ids` filter).

### GET /institutions/alumni
Alumni and current students of an institution; page-paginated. Each result is a professional record plus the education record linking them to the institution.
- **Params:** `institution_id` (`inst_…`, preferred — wins when both are set) **or** `normalized_name` (exact match) — one required. `current_only` (bool — current students: no end year, or ending this year or later). `degree`, `field_of_study`, `geo_city` (min 3 each). `geo_country_code`. Year ranges: `start_year_min` 1900–current; `start_year_max`/`end_year_min`/`end_year_max` 1900–current+10; `max ≥ min`. `sort` (`newest` | `oldest` | `recently_graduated`). `page`, `limit`.

---

## Skills

### GET /skills/skill
One skill by opaque `skl_` id (from skills search).
- **Params:** `id` (required, `skl_…`). Returns `id`, `name`, `normalized_name`. Not found → `200`, `error_code` `1030` (billed).

### GET /skills/search
Partial-match search on skill name; page-paginated. Lightweight.
- **Params:** `name` (required, min 3). `page`, `limit` (1–50, default 20). Use it to find a skill's `skl_` id or its `normalized_name` for the people-search `skills` filter.

---

## Job changes

### GET /job-changes/search
Recent professional job-change events — people who joined, left, or changed titles at organizations; page-paginated.
- **Params:** `event_type` (`joined` | `left` | `title_change`). `organization_ids` (comma-sep `org_…`, ≤50). `geo_city` (min 3), `geo_country_code`. `title` (partial match, min 3). `days_ago` (1–365 recency window; omit for none). `page` (≤10000), `limit`.
- **Use for:** trigger-based prospecting, territory monitoring, relationship-change alerts.

---

## Workforce

Monthly headcount, hiring and departures, growth, attrition and layoff signals, talent movement between organizations, and market-wide indexes by country and industry. Refreshed monthly.

- **Coverage:** organization endpoints cover organizations with at least 10 current employees in our data; for others they return `200`, `success:false`, `error_code` `1022` (billed — a lookup ran). Indexes include organizations of every size. An unknown `slug` → `200`, `success:false`, `1020`.
- **Preliminary months:** job changes take a while to show up, so the four most recent months carry `preliminary: true` and fill in over the following months (departures most of all). The current month is partial.
- **Cost:** 1 credit per call (not in the cost list, so the default applies), billed even on `1022`.
- **Org lookup:** `id` (`org_…`, preferred — never changes) **or** `slug` — one required.
- **Shared series params** (headcount + indexes): `by` (`total` default | `department` | `seniority` | `country`); `keys` (comma-sep departments, levels or countries, only with a non-`total` `by`; ≤50 countries; omit for all); `from` (`YYYY-MM`, 2010 or later; default 23 months before `to`, i.e. 24 months); `to` (`YYYY-MM`; default current month).
- **`keys` values:** department — `engineering`, `research_science`, `data_ml`, `product`, `design`, `it_security`, `sales`, `marketing`, `customer_success_support`, `consulting_services`, `operations`, `finance`, `legal`, `people_hr`, `education`, `healthcare`, `retail_hospitality`, `skilled_trades_manufacturing`, `other`, `unclassified`. Seniority — `intern`, `junior`, `mid`, `senior_ic`, `manager`, `director`, `vp`, `c_suite`, `unclassified`. Country — 2-letter ISO code where the person lives (case-insensitive), `other` (countries with fewer than 3 people), `unclassified`.

### GET /companies/workforce
One organization's workforce metrics.
- **Params:** `id` or `slug`.
- **Returns:** `id`, `data_month` (month of the refresh), `period_12m` (`from`/`to`; ends four months before `data_month`), `last_year` (calendar year for talent-movement metrics), and `metrics` — an object of numbers. A metric is omitted when it can't be computed reliably; new ones may appear, ignore unknown names.
- **Metrics:** size — `staff`, `coverage` (`staff` ÷ the company's stated employee count), `side_job_pct`, `side_gig` (`1` for freelance/gig marketplaces; left out of indexes and rankings). Over `period_12m` — `growth_12m_pct`, `hires_12m`, `departures_12m`, `attrition_12m_pct`, `layoff_ratio` (departure rate of the last 3 months ÷ its 12-month average before them; `1` normal, `2` twice as fast), `left_for_one_company_pct` (share of those leavers who went to one organization; ≥25 looks like a sale or merger), `exec_departures_12m`, `joined_last_12m`, `rehires_12m`, `rehire_pct`, `promotions_12m`, `promotion_rate_pct`. Retention — `retention_6m_pct`, `retention_12m_pct`, `retention_24m_pct`. In `last_year` — `moved_in_last_year`, `moved_out_last_year`, `net_flow_last_year`. Current employees — `tenure_median_months`, `experience_median_years`, `age_median`, `age_known`, `edu_known`, `bachelor`, `master`, `doctorate`, `mba`, `stem_known`, `stem`, `ai_core_people`, `ai_any_people`, `ai_title_people`, `ai_course_people`. Read counts together with `staff` and `coverage`.
- **No data:** `1022`. **Unknown slug:** `1020`.

### GET /companies/headcount
Monthly headcount, hires and departures for one organization, in total or split, from 2010 to the current month.
- **Params:** `id` or `slug`, plus `by`, `keys`, `from`, `to`.
- **Returns:** `id`, `by`, `groups[]` — one per `key` (`all` for `by=total`), each with `months[]` of `{ month, headcount, hires, departures, preliminary }`. A group starts at its first month with anyone in it; a `keys` value the organization doesn't have is simply absent.
- **No data:** `1022`. **Unknown slug:** `1020`.

### GET /companies/talent-flows
Organizations people moved to after leaving this one, or came from before joining it, ranked by people, most first.
- **Params:** `id` or `slug`. `direction` (`out` default | `in`). `from_year` (≥2010; default two years before `to_year`), `to_year` (≥2010, up to the current year; default current year). `department`, `seniority` (filter on the person's last role at the organization they left). `limit` (1–50, default 20).
- **Returns:** `id`, `direction`, `from_year`, `to_year`, `companies[]` of `{ id, name, slug, logo_url, people }`. A move counts in the year the person started at the new organization; organizations with fewer than 2 moves are left out; `companies` is empty when nothing matches.
- **Unknown slug:** `1020`.

### GET /workforce/indexes
Monthly headcount, hires and departures summed over every organization: the world, one country, or one industry. Same response shape as `/companies/headcount`.
- **Params (at most one of):** `country` (2-letter HQ country code, case-insensitive), `industry` (exact name, ≤150 chars), `list` (`countries` | `industries` — returns the valid values as an array of strings instead of an index). None → world index. Plus `by`, `keys`, `from`, `to`.
- **Returns:** `scope` (`world` | `country` | `industry`), `name`, `by`, `groups[]`.
- **No such country or industry:** `1022`.

### GET /workforce/rankings
Top organizations on one leaderboard, worldwide or in one HQ country, from the latest settled 12 months. Covers organizations with at least 200 employees in our data; excludes gig marketplaces.
- **Params:** `board` (required): `growing` (growth %, only organizations with ≥50 employees a year earlier), `shrinking` (growth %, negative), `layoffs` (`layoff_ratio`, above 1), `magnets` (`net_flow_last_year`), `hirers` (`hires_12m`). `country` (2-letter, optional). `limit` (1–50, default 20).
- **Returns:** `board`, `country` (when given), `companies[]` of `{ rank, id, name, slug, logo_url, staff, value }`.
- **No leaderboard for this country:** `1022`.

### GET /workforce/companies
Every organization with workforce data; page-paginated. Order is stable within a monthly refresh.
- **Params:** `min_staff` (≥10, default 50), `page` (1–10000, default 1), `limit` (1–10000, default 1000).
- **Returns:** `data.total` (organizations matching `min_staff`), `data.companies[]` of `{ id, name, slug }`, and `pagination` (`page`, `limit`, `has_more`). A page past the end returns an empty `companies`.

---

## Data API notes & edge cases

- **Prefer stable IDs over handles/slugs.** Handles and slugs can change; `prsn_`/`org_`/`inst_`/`skl_` never do.
- **Single lookups with a well-formed id are billable even when empty** (a real lookup ran) — this is why not-found is `200`, not `404`. Not-found responses are not cached, so repeating one is billed again. Batch submit/track calls are free; each item (resolved or not-found) is billed at the matching single-lookup cost. Workforce `1022` (no data) is billed the same way.
- **`enrich_live` on batch** forces the freshest per-item resolution instead of the standard dataset read; it costs the same per item, it's just slower.
- **Cursors and IDs are opaque** — pass them back verbatim; never build or mutate them.
- **`current_only`** narrows title/company matching to current positions on people search and company employees (`sort=recently_left` needs `current_only=false`; with `true` the sort falls back to default order); on alumni it means current students.
