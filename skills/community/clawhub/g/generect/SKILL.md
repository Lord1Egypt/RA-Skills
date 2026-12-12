---
name: generect-api
description: Search B2B leads and companies, find/validate emails via Generect Live API. Use when the user needs to find people by job title/company/industry, search companies by ICP, generate business emails from name+domain, or validate email addresses. Covers lead generation, prospecting, enrichment, and email discovery workflows.
---

# Generect Live API

Real-time B2B data from LinkedIn, Crunchbase, and AI-powered email discovery.

**Base URL:** `https://api.generect.com`
**Auth:** `Authorization: Token <GENERECT_API_KEY>`
**Docs:** https://docs.generect.com

## Setup

Requires `GENERECT_API_KEY` environment variable. Get a key at https://app.generect.com/settings/api

## Endpoints

### Search Leads by ICP
`POST /api/linkedin/leads/by_icp/`

Find people by ICP filters. Returns enriched LinkedIn profiles with job history, education, skills.
Parallel requests limit: 50. Recommended timeout: 100 seconds. Max results: 2500.

**Requires exactly one of:** `company_link`, `company_id`, or `company_name` — OR set `without_company: true` for broad search (max 2400 results).

```json
{
  "company_link": "https://www.linkedin.com/company/slack-technologies",
  "locations": ["San Francisco, California, United States"],
  "personas": [
    ["Marketing Leaders", ["marketing", "digital marketing"], ["Director", "VP", "Head"], ["intern", "coordinator"]]
  ],
  "company_headcounts": ["11-50", "51-200"],
  "limit_by": 50
}
```

**Personas format:** Array of persona arrays, each with 4 elements:
1. Name (string) — required
2. Function (string[]) — required, works as OR (e.g. `["marketing", "sales"]`)
3. Seniority (string[]) — optional (pass `[]` if not used), works as AND with Function
4. Prohibit Keywords (string[]) — optional (pass `[]`), filters out leads with these in job title

**Key parameters:**
- `company_link` / `company_id` / `company_name` — target company (exactly one, or use `without_company`)
- `without_company` (bool) — search across all companies without company restriction
- `locations` (string[]) — lead locations
- `personas` (array of arrays) — see format above
- `limit_by` (int) — return only first N matching leads
- `company_locations` (string[]) — company HQ locations
- `company_headcounts` (string[]) — `["1-10", "11-50", "51-200", "201-500", "501-1000", "1001-5000", "5001-10000", "10 000+"]`
- `company_types` (string[]) — `["Public Company", "Educational", "Self Employed", "Government Agency", "Non Profit", "Self Owned", "Privately Held", "Partnership"]`
- `lead_industries` (string[]) — industries filter
- `exclude_names` (string[]) — skip leads by full name
- `filter_empty_vars` (string[]) — skip leads if vars empty, available: `job_started_on`, `profile_photo`, `started_at_position`, `company_website`
- `past_company_names` (string[]) — past company names
- `years_in_company` (int[]) — IDs: 1="Less than 1 year", 2="1 to 2 years", 3="3 to 5 years", 4="6 to 10 years", 5="More than 10 years"
- `years_in_position` (int[]) — same IDs as above
- `groups` (int[]) — LinkedIn group IDs
- `schools` (int[]) — school IDs
- `changed_jobs` (bool) — recently changed jobs
- `posted_on_linkedin` (bool) — recently posted on LinkedIn
- `mentioned_in_news` (bool) — mentioned in news
- `linkedin_filter_link` (string) — pre-built LinkedIn/Sales Navigator search URL (replaces other filters, max 2400 results)

> **Note:** This endpoint queries LinkedIn in real-time and can take 15-60+ seconds to respond.

Response: `{ "amount": N, "leads": [...] }` — each lead has `full_name`, `headline`, `job_title`, `company_name`, `company_website`, `linkedin_url`, `jobs[]`, `educations[]`, `skills[]`.

### Sizing a population — use `results_count`, there is no count endpoint

`/api/linkedin/leads/count/` and `/api/linkedin/companies/count/` both return **404** in
production. Do not call them.

The real mechanism is a field on the normal leads search: **`leads/by_icp/` returns
`results_count` = the true size of the matching population, independent of `limit_by`.**
So a population count costs 1 credit:

```json
{ "without_company": true, "lead_industries": ["Spectator Sports"],
  "company_locations": ["United States"], "company_headcounts": ["51-200"],
  "personas": [["p", ["partnership","business development"], [], []]], "limit_by": 1 }
```
→ `results_count: 1173` (verified 2026-08-19: identical at `limit_by` 1 and 50; moves with
industry, geo, headcount and persona **function**).

**`results_count` only comes back on a BROAD search.** With `company_link` set the
response is `{"amount": -1, "leads": [...]}` with no `results_count` field at all —
measured 2026-08-19 on 103 utility companies, every one. So "how many people at THIS
company match a function" cannot be bought for 1 credit: you have to pull the leads and
count them, and any `limit_by` cap turns that answer into a floor, not a headcount.

Two limits, both measured:
- **persona seniority does not narrow `results_count`** — it post-filters. The number is
  function-level, so don't report it as "N Heads of X".
- **`companies/by_icp/` has no equivalent** — its `amount` is just `-len(companies)`.
  To size a *company* population, count via leads and divide, or enumerate and accept a floor.
- **It drifts** — it is a live count, not a constant. The same query returned `8589` and then
  `8606` ninety minutes later (+0.2%). Round to hundreds; don't quote it to the unit.
- **Personas overlap — union ≠ sum.** Counting two personas separately and adding them
  double-counts anyone matching both (a "Director of Partnership Marketing" matches
  `partnership` and `marketing`). Measured: 4,504 + 8,606 separately vs **12,861** for both
  function lists in one persona. For a single headline number, use one persona with the
  merged function list.

### Search Companies by ICP
`POST /api/linkedin/companies/by_icp/`

Find companies by ICP. Returns company profiles with headcount, industry, location, funding.
Parallel requests limit: 20. Recommended timeout: 300 seconds. Max results: 1600.

```json
{
  "industries": ["Software Development"],
  "locations": ["United States"],
  "headcounts": ["51-200", "201-500"],
  "keywords": ["platform", "marketplace"],
  "company_types": ["Privately Held"],
  "limit_by": 10,
  "offset_by": 0
}
```

**Key parameters:**
- `industries` (string[]) — industry filters ([supported list](https://docs.google.com/spreadsheets/d/1pNW018ALP5NIenl7nnke8tqJmMsOZGkVdtt1MO9_yQU/edit#gid=1393250894))
- `locations` (string[]) — company locations ([supported list](https://docs.google.com/spreadsheets/d/1pNW018ALP5NIenl7nnke8tqJmMsOZGkVdtt1MO9_yQU/edit#gid=0))
- `headcounts` (string[]) — `["1-10", "11-50", "51-200", "201-500", "501-1000", "1001-5000", "5001-10000", "10 000+"]`
- `keywords` (string[]) — search keywords (OR logic, max 10, each ≤40 chars). Supports boolean: `["(education AND management)", "(project AND office)"]`
- `company_types` (string[]) — `["Public Company", "Educational", "Self Employed", "Government Agency", "Non Profit", "Self Owned", "Privately Held", "Partnership"]`
- `num_of_followers` (string[]) — `["1-50", "51-100", "101-1000", "1001-5000", "5001+"]`
- `revenues_range` (object) — `{"min": 0, "max": 1}` (revenue range filter)
- `limit_by` (int) — max companies to return (1-1600)
- `offset_by` (int) — skip first N results (0-1599), for pagination
- `get_max_companies` (bool) — get maximum companies
- `website_blacklist` (bool) — include/exclude bad websites
- `strict` (string[]) — strict post-filtering, e.g. `["company_locations"]`
- `exclude_ids` (string[]) — exclude by linkedin_id or linkedin_urn
- `exclude_domains` (string[]) — exclude by domain

> **Note:** Results are cached for 30 days based on `headcounts`, `locations`, `industries`, `keywords` combo. 1 company = 1 credit. Companies with 0 employees or bad websites are excluded.

Response: `{ "amount": N, "companies": [...] }` — each has `name`, `domain`, `industry`, `headcount_range`, `headcount_exact`, `location`, `description`, `linkedin_link`, `website`, `founded_year`, `company_type`, `crunchbase_urn`, `num_of_followers`.

> **Enumeration gotchas (all measured 2026-08-19, ESCharts run):**
> - `offset_by` caps at **1599** → exactly **1600 rows per filter combination**. A combination
>   that returns its ceiling is a ceiling, not a population. Slicing by `headcounts` does **not**
>   get past it (US/Spectator Sports returned the same 1420 either way) — only slicing by
>   **location** does.
> - `headcounts` is a **soft** filter. Without `strict`, a `["51-200"]` query returned 98 rows of
>   which 48 were outside the band. `strict: ["headcounts"]` fixes it but post-filters *paid*
>   rows. Cheaper: ask for every wanted band in one call and bucket locally on `headcount_range`.
> - **Dedupe on `linkedin_id`, never on `domain`.** A club and its charity share a domain:
>   `mancity.com` carries both *Manchester City FC* (501-1000) and *City in the Community*
>   (51-200); same for Tottenham/West Ham/West Brom foundations and for wnba.com (league + two
>   teams). Domain-dedup silently kept the wrong one on 73 of 2,257 rows.
> - `headcount_range` is unreliable at the top end — *Futbol Club Barcelona* comes back as
>   `"0-1"`. Don't discard the 0-1/1-10 bucket silently.


### LinkedIn data: our own endpoints only, never AnySite (Andrii, 2026-10-24)

«anysite linkedin краще не юзати!!». No AnySite call for LinkedIn data, neither `api.anysite.io/api/linkedin/*`
directly nor the gateway's `/api/v1/data/linkedin/*` (the same AnySite behind our backend; the account is shared
with production, a 429 bans prod's queue for 30 minutes and zero credits ban it for good). Use, in this order:
- people and companies: the search above (`/api/v1/search/database|realtime/leads|companies/`; database `detail: thin`
  is free up to 2000 rows a day per key, one quota for companies and leads) and the enrich endpoints;
- posts, jobs, typeahead (LinkedIn ids for locations, industries, schools, companies), groups, a lead's articles,
  endorsers and honors, a company's employee stats: PRO-1839, our own LinkedIn fleet. Public paths once merged:
  `/api/v1/search/realtime/posts/`, `/api/v1/search/realtime/jobs/`, `/api/v1/search/typeahead/`,
  `/api/v1/enrich/realtime/company/employee-stats/`, `/api/v1/enrich/realtime/post/` with `details`/`reposts`.
  On 2026-10-24 they were open PRs (#3063 → #3068 → #3069 → #3072, behind flag `pro-1839`, 404 on prod); until the
  merge they run from a worktree through `~andrii/work/linkedin-native-2026-10/harness.sh` against the live core
  queue. Mind the volume: every call is a fleet account.
The non-LinkedIn sources of the gateway below (Crunchbase, registries, review sites, jobs boards that are not
LinkedIn) are not affected.

### Datahub gateway — 3 345 non-LinkedIn endpoints on the same API key

`GET  /api/v1/data/` → the catalogue (3 345 endpoints across 32 categories:
company registries, jobs, real estate, news, gov, **company & startup intel**…).
`POST /api/v1/data/<endpoint>` → the call. Same `Authorization: Token <key>`.
GET on an endpoint returns 405 — everything is POST.

Discovered 2026-08-19 (Creem run). The catalogue is the anysite source layer exposed
through our own backend, so it needs no anysite credentials of its own — those live
on `core.Account` rows in prod and cannot be used from outside.

**Unknown parameters are silently ignored.** No error, no warning: the call returns the
unfiltered default list. Always verify a filter by checking that the rows actually
changed *and* match the filter. Measured on `crunchbase/db/search`: `country`,
`categories`, `employee_count_range`, `operating_status`, `company_type`, `investor`,
`region`, `total_funding_min`, `name`, `description` are all accepted and all ignored.

#### `crunchbase/db/search` — funding data at $0.005/company

The cheapest route to funding-stage data we have. One record carries:
`funding{total_usd, num_rounds, last_type, last_at, num_investors}`,
`funding_rounds[]{announced_on, investment_type, money_raised_usd, lead_investors}`,
`investors[]`, `location{city,region,country}`, `founded_on`, `employee_count_range`,
`revenue_range`, `website`, `contacts{email, linkedin_url, twitter_url}`, `technologies`,
`layoffs`, `news`.

```json
{"count": 100, "location": "Amsterdam", "last_funding_type": "seed",
 "founded_after": 1692403200, "founded_before": 1771459200}
```

Filters that actually work (each verified by inspecting returned rows):
- `location` — city, country **or** continent. Matches Crunchbase's own string exactly:
  `"The Netherlands"` returns 142 companies, `"Netherlands"` returns **0**. A zero here
  is a spelling bug, not a population.
- `last_funding_type` — `pre_seed`, `seed`, `series_a`…
- `industry`, `keywords` — free text, applied to the company profile.
- `founded_after` / `founded_before` — **EPOCH SECONDS**. They are typed as int, so
  `founded_after: 2023` is accepted and silently means 1970. Verified: `1672531200`
  returns only companies founded 2023+, `2023` returns everything.

Two hard limits:
- `count` caps at **100** and there is **no pagination**. `offset`, `page`, `skip`,
  `start`, `from`, `after`, `cursor`, `offset_by`, `next` were all probed: every one
  returns the identical first rows. A slice that comes back with exactly 100 is a
  ceiling, not a population.
- Therefore sizing = slicing. Split `location × last_funding_type × founded window`
  until every slice is under 100, then sum. Working implementation:
  `work/creem/count_crunchbase.py` (recursive window halving, cached per body).
  Measured cost: **$12.45 to size six European cities** (1 045 companies, pre-seed/seed,
  founded 2023-08→2026-02) — versus Dealroom Premium at €12 600/year for the same answer.

`crunchbase/search` is the live search variant: same shape, but no funding block and
billed in blocks of 50 (`amount_charged` 0.1 per block, so requesting 1 costs the same
as 50). Use `db/search` unless you need something only the live index has.

### Get Lead by LinkedIn URL
`POST /api/linkedin/leads/by_link/`

```json
{ "url": "https://www.linkedin.com/in/username/" }
```

Returns full enriched profile for a specific LinkedIn URL.

### Get Company by LinkedIn URL
`POST /api/linkedin/companies/by_link/`

```json
{ "url": "https://www.linkedin.com/company/company-name/" }
```

Returns full company profile for a specific LinkedIn company URL.

### Email Finder (Generate Email)
`POST /api/linkedin/email_finder/`

AI-powered email discovery from name + domain. Generated emails are automatically validated — no additional validation step required.

```json
[
  {
    "first_name": "Jack",
    "last_name": "Kennedy",
    "domain": "platformscience.com"
  }
]
```

**Response fields:**
- `first_name`, `last_name`, `domain` — echoed back from request
- `result` (string) — `"valid"`, `"risky"`, or `"invalid"`
- `exist` (string) — `"yes"`, `"no"`, or `"unknown"` — **primary validity indicator** (does the mailbox actually exist on the server)
- `valid_email` (string) — the generated email address
- `email_format` (string) — detected email pattern, e.g. `"flast"`, `"first.last"`, `"firstl"`
- `catch_all` (bool/string) — whether the domain is catch-all (accepts any address)
- `mx_domain` (string) — mail exchange provider, e.g. `"google.com"`, `"pphosted.com"`, `"outlook.com"`
- `source` (string) — discovery method, e.g. `"name2email"`
- `logs` (string) — validation steps performed (MX lookup, provider checks)
- `error` (string|null) — error message if generation failed

**Interpreting results:**
- `exist: "yes"` → mailbox confirmed, safe to send
- `exist: "no"` → mailbox does not exist, do not send
- `exist: "unknown"` → could not confirm (often catch-all domains); check `catch_all` and `result` for risk level
- `email_format` helps understand the company's email pattern for future lookups
- `mx_domain` reveals the email provider (Google Workspace, Microsoft 365, Proofpoint, etc.)

> **`exist: "yes"` on a catch-all domain proves nothing** — a catch-all accepts any address,
> so the check cannot fail there. Always report two numbers, never one:
> *hard-verified* (`exist=yes` AND `catch_all` false) and *catch-all/unverifiable*.
> Measured 2026-08-19 on 49 US sports contacts: 42 `exist=yes` looks like 86%, but all 8
> catch-all rows were inside those 42 → the honest figure is **34/49 = 69% hard-verified**,
> 8 unverifiable, 6 invalid. Whole industries sit behind one gateway (nba.com, yankees.com,
> bulls.com, heat.com are all Proofpoint), so the catch-all share is segment-specific, not noise.

### Email Validator
`POST /api/linkedin/email_validator/`

Validate existing email addresses for deliverability, including catch-all domain detection.

```json
["jkennedy@platformscience.com"]
```

**Response fields:**
- `email` (string) — the validated email
- `result` (string) — `"valid"`, `"risky"`, or `"invalid"`
- `exist` (string) — `"yes"`, `"no"`, or `"unknown"` — **primary validity indicator**
- `catch_all` (bool/string) — catch-all domain flag
- `mx_domain` (string) — mail exchange provider
- `source` (string) — validation method
- `logs` (string[]) — validation steps performed
- `error` (string|null) — error if validation failed

### Get Transactions
`GET /api/linkedin/transactions/`

Returns list of API usage transactions.

## Usage via curl

```bash
curl -X POST https://api.generect.com/api/linkedin/leads/by_icp/ \
  -H "Authorization: Token $GENERECT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"company_name":"Slack","personas":[["Sales",["sales","business development"],["VP","Director"],[]]],"limit_by":5}'
```

## MCP Server (Alternative)

Generect also provides an MCP server for AI tool integrations:
- Remote: `mcp-remote https://mcp.generect.com/mcp --header "Authorization: Bearer Token API_KEY"`
- Local: `npx -y generect-ultimate-mcp@latest` with env `GENERECT_API_KEY`

Tools: `search_leads`, `search_companies`, `generate_email`, `get_lead_by_url`, `health`

## Tips

- `amount: -1` in response means exact count unavailable; iterate pages until empty
- Leads endpoint is live — each request queries LinkedIn in real-time (may take 5-15s)
- Email finder uses AI permutations + validation; use `exist: "yes"` as primary validity signal, not just `result`
- Combine lead search → email generation for full prospecting pipeline
- Rate limits apply per API key tier
