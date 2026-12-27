# ExhibitView tool reference

The server at https://mcp.exhibitview.net/ lists these seven read-only tools. The server's own `tools/list` response is the final word on arguments; this page mirrors it for planning calls. Dates use `YYYY-MM-DD`. Text filters are case- and accent-insensitive.

## Fields every result shares

- `dataset_version`: the research version the answer came from.
- `coverage`: the date range the data covers, and `exhaustive: false`.
- `verification_notice`: what "reviewed" means for this dataset.
- `next_steps`: which tool takes each returned ID or name.
- `how_to_cite`: the citation line to put at the end of an answer.
- List results also return `total_matches`, `offset` and `next_offset` for paging, and `pending_records_hidden` when pending records match but are not shown.

## search_transactions

Find funding rounds, acquisitions and related deals.

| Argument | Type | Notes |
|---|---|---|
| `query` | string | Keywords or a short question ("AI contract review startups acquired"). Words such as acquired, raised, contracts or IP also filter by type or category. |
| `company` | string | Name, domain or URL (`harvey.ai`, `https://www.legora.com/`). Matches the company as target or buyer. |
| `buyer` | string | Acquirer name ("Legora", "Thomson Reuters"). |
| `investor` | string | Investor name ("Sequoia"). |
| `type` | enum | `funding`, `debt_financing`, `acquisition`, `merger`, `majority_investment`, `asset_purchase`, `funding_disclosure` (historical totals, only when asked), `unresolved` (pending leads). |
| `category` | string | `contracts`, `litigation_and_discovery`, `intellectual_property`, `legal_research`, `legal_operations`, `billing`, `courts`, `immigration`, `other_legaltech`, `unclassified`. Aliases such as `ediscovery`, `IP` and `legal ops` work. |
| `round` | string | `Pre-seed`, `Seed`, `Pre-Series A`, `Series A` to `Series E`, `Growth`, `Strategic`. "Series A" includes "Series A-1". |
| `start_date`, `end_date` | date | Date range. |
| `date_basis` | enum | `announcement` (default), `activity` (announcements and extensions) or `completion` (closing dates). |
| `include_pending` | boolean | Default `false`. Pending records stay labeled. |
| `limit`, `offset` | integer | Default 20 per page, up to 100. |

Examples:

```json
{"start_date": "2026-12-01", "end_date": "2026-12-22", "type": "funding"}
{"buyer": "Legora", "type": "acquisition"}
{"investor": "Sequoia"}
{"query": "AI contract review startups acquired"}
{"round": "Series B", "category": "legal_research", "start_date": "2026-01-01", "end_date": "2026-12-31"}
```

Each transaction has `id`, `company`, `website`, `type`, `category`, `announcement_date`, `buyer`, `investors`, `round`, `review_status`, `milestones` (dates, amounts with currency, evidence level), `sources` (label and URL) and `notes`.

## resolve_company

Turn a name, alias, domain or URL into the exact company name and deal IDs.

| Argument | Type | Notes |
|---|---|---|
| `name` | string, required | Name, alias, domain or URL. |

Example: `{"name": "harvey.ai"}`

Returns `status` (`match`, `candidates` or `none`) and `matches`, each with `company`, `roles` (target, buyer, investor), `ids` with their `review_status`, and `website`. Pending IDs are unconfirmed.

## get_company_history

All recorded funding and acquisition history for one company, as buyer or target.

| Argument | Type | Notes |
|---|---|---|
| `company` | string, required | Use the exact name from `resolve_company`. |
| `include_pending` | boolean | Default `false`. |

Example: `{"company": "Harvey"}`

## get_transaction

One deal with every milestone, source link, original report excerpt and noted conflict.

| Argument | Type | Notes |
|---|---|---|
| `transaction_id` | string, required | An ID from `search_transactions`, `resolve_company` or `get_company_history`. |

Example: `{"transaction_id": "harvey-2026-09-09-funding"}`

## summarize_activity

Counts unique deals and dated milestones, and adds up disclosed amounts per currency. Takes the same filters as `search_transactions`. Paging does not limit the calculation.

Example: `{"start_date": "2026-07-01", "end_date": "2026-09-30", "type": "funding", "category": "contracts"}`

Returns `unique_transactions`, `by_type`, `by_month`, `disclosed_amount_subtotals` (one per currency), `omitted_from_subtotals` (with reasons, such as undisclosed amounts) and `transaction_ids` for follow-up calls. It does not claim global market totals.

## search_events

Find upcoming legal and legaltech conferences.

| Argument | Type | Notes |
|---|---|---|
| `query` | string | Keywords or a short question ("legaltech conferences in New York"). |
| `country` | string | Name or alias (USA, US, UK, England, Swiss). |
| `city` | string | Name or alias (NYC, Zurich). |
| `category` | string | For example `dedicated_legaltech`, `broader_legal_industry`, `legal_operations`, `litigation_ediscovery`, `bar_association`, `technology_law`, `in_house_counsel`. |
| `attendance_format` | enum | `in-person`, `hybrid`, `virtual`. |
| `year` | integer | Edition year. |
| `start_date`, `end_date` | date | Matches events whose dates overlap the range. |
| `as_of` | date | Hides events before this date. Defaults to today. |
| `include_dates_pending` | boolean | Default `false`. Shows editions without confirmed dates. |
| `limit`, `offset` | integer | Default 25 per page. |

Examples:

```json
{"country": "UK", "year": 2027}
{"query": "legal operations", "start_date": "2027-01-01", "end_date": "2027-06-30"}
{"city": "NYC", "attendance_format": "in-person"}
```

Each event has `id`, `name`, `start_date`, `end_date`, `city`, `country`, `venue`, `attendance_format`, `organizer`, `topics`, `audience`, `source_urls`, `official_website`, `registration_url`, `review_status`, `conflicts` and `notes`.

## get_event

One event with organizer links, dates, conflicts and research notes.

| Argument | Type | Notes |
|---|---|---|
| `event_id` | string, required | An ID from `search_events`. |

Example: `{"event_id": "cloc-europe-summit-2027"}`

## Prompts and resources

The server also offers prompts (`legaltech_deal_brief`, `market_roundup`, `acquirer_activity`, `category_landscape`, `event_shortlist`) and the resource `exhibitview://reference`, which lists valid filter values with live counts, the methodology and the research reports. Clients that support prompts and resources can use them; the tools alone are enough for every question above.
