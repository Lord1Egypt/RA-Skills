# API reference (agent surface)

Base: `https://fless.io` -- MCP: `https://mcp.fless.io/mcp` (Streamable HTTP,
JSON-RPC 2.0; `https://www.fless.io/mcp` also works).

## Auth

- Read/research tools and the three onboarding tools (`create_account`,
  `request_login_code`, `verify_login_code`) are anonymous: no key needed.
- Every other consumer tool is authenticated: send
  `Authorization: Bearer fless_ak_...` on the HTTP request (MCP or REST).
  MCP tools ALSO accept `api_key` in their arguments for clients that cannot
  set HTTP headers mid-chat. Missing/invalid/revoked keys return the
  structured `UNAUTHORIZED` error. Admin accounts can never authenticate
  with a key.
- Keys come from `create_account` (the renter's own email, key shown exactly once),
  `verify_login_code` (existing email, fresh key), or the renter's Settings
  page on fless.io. Licensed realtors use the same Bearer scheme with the
  `realtor_*` tools (see the `fless-realtor` skill).
- Agents manage keys in chat too: `list_api_keys`, `create_api_key`, and
  `revoke_api_key` (MCP) mirror `GET` / `POST /api/v1/agent/api-keys` and
  `DELETE /api/v1/agent/api-keys/{id}` (REST). A created key's full token is
  returned exactly once; listing shows prefix + name only (never the token);
  revocation is soft (404 unknown, 409 already revoked).

## MCP tools: research + links (anonymous)

| Tool | In -> Out |
|---|---|
| `search_cities` `{query?}` | live + coming-soon cities with `id`, `slug`, `hunt_ready` |
| `get_city_overview` `{city}` | neighborhoods with 1BR/2BR medians, walk/transit/bike scores |
| `get_neighborhood` `{city, neighborhood}` | full detail + POI counts + descriptions |
| `get_hunt_requirements` `{city?, skill_version?}` | field rules, canonical amenities, restrictions, pricing (includes `realtor_plan` for licensed agents); `handoff` guidance follows `skill_version` (see the contract below) |
| `search` `{query}` | citable ids for `fetch` (ChatGPT deep-research compat) |
| `fetch` `{id}` | markdown content + canonical URL |
| `request_city` `{city, state}` | records a city request (write tool) |
| `get_city_request_stats` `{}` | top requested cities |
| `submit_error_report` `{error_type, tool_name, what_happened, ...}` | `{report_token}` |

## MCP tools: the consumer journey (22)

Research the city and places, connect the renter's account, run the hunt,
screen, approve outreach, then manage replies and tours. REST twins below.

| Tool | Auth | In -> Out |
|---|---|---|
| `search_places` `{query?, city?, lat?, lng?, radius?}` | public | Fless's own POI inventory, distance-sorted `{places[]}` (pick one, pass its lat/lng as `proximity_criteria`) |
| `create_account` `{email, first_name?, last_name?, channel?}` | public | `email` is the renter's own address (see "The account's email address" below); `{user_id, api_key (shown exactly once), trial_days_left: 15, credits_balance}`; skips email verification; `ACCOUNT_EXISTS` if the email is taken |
| `request_login_code` `{email, channel?}` | public | emails a 6-digit sign-in code to an existing user |
| `verify_login_code` `{email, code, channel?}` | public | `{user_id, api_key (fresh)}`; `CODE_EXPIRED` / `INVALID_CODE` on bad codes |
| `list_api_keys` `{}` | Bearer | the account's API keys: `{id, name, key prefix, created_at, revoked_at}` per key; the full token is never listed |
| `create_api_key` `{name}` | Bearer | `{id, name, key, scopes}`; the FULL token is shown exactly once (only the hash is stored) |
| `revoke_api_key` `{key_id}` | Bearer | soft-revokes the key; 404 unknown, 409 already revoked |
| `get_account_status` `{}` | Bearer | `{email, credits_balance, trial: {active, days_left, ends_at}, hunt_count}` |
| `create_credit_invoice` `{package_id, return_url?}` | Bearer | BitCart `{checkout_url, amount_usd, credits_to_grant}`; the renter pays in their browser |
| `create_hunt` `{city_id, min_price?, max_price?, bedrooms?, move_in_date?, proximity_criteria?, amenities?, additional_questions?, tour_preference?, calendar_availability_mode?, channel?}` | Bearer | `{hunt_id, matched_count, near_miss_count, buildings[], review_state}`; parks at `awaiting_user_approval`, nothing contacted |
| `get_hunt_matches` `{hunt_id}` | Bearer | one hunt's current match list with per-building `screening_policies`, distances, and near_miss close-match proposals |
| `add_building_to_hunt` `{hunt_id, query}` | Bearer | inventory search by name; adds the one unambiguous match (`AMBIGUOUS_MATCH` names the top 3 and adds nothing; `ALREADY_IN_HUNT` when every match is already in) |
| `approve_hunt_outreach` `{hunt_id, approve_building_ids?, remove_buildings?, approve_all_matches?, channel?}` | Bearer | `{released, approved, removed, outreach_dispatched, email_outreach_dispatched, form_jobs_created, skipped_no_channel}`; FAIL-CLOSED: unapproved buildings are REMOVED |
| `list_hunts` `{}` | Bearer | the renter's hunts with status, review_state, closure info |
| `get_hunt_updates` `{hunt_id}` | Bearer | `{review_state, counts, threads[], pending_questions[]}` |
| `answer_building_question` `{question_id, answer, send_now?}` | Bearer | records the answer; `send_now` emails the thread once every question on it is answered |
| `get_calendar_and_tours` `{hunt_id?, start_date?, end_date?}` | Bearer | calendar events (tours, busy blocks) + the hunt's tour threads |
| `set_busy_times` `{blocks: [{title?, start_time, end_time}]}` | Bearer | busy blocks so tours avoid those windows (max 50 per call) |
| `add_calendar_feed` `{name, ics_url}` | Bearer | external ICS feed; its events count as busy |
| `reschedule_tour` `{thread_id, preferred_times[], reason?}` | Bearer | asks the building to reschedule; first time is requested, rest go in the message |
| `cancel_tour` `{thread_id, reason?}` | Bearer | cancels a scheduled tour; the building is emailed |
| `close_hunt` `{hunt_id, reason}` | Bearer | reason `signed_lease \| found_elsewhere \| taking_break \| other`; non-destructive |

### The account's email address

`create_account` takes the renter's own email address, exactly as the renter
gives it; never invent one. The renter uses it to sign in on fless.io,
manage their hunts, and receive Fless's occasional notices about a hunt (for
example when it is ready). Fless contacts the buildings and handles every
reply itself. If the renter has not given you an email, ask for it.

A made-up placeholder address (a reserved example domain, or a name ending
in `.test`, `.invalid`, `.localhost` or `.example`) still creates the
account, and the reply adds `email_warning: {code: "PLACEHOLDER_EMAIL",
message}`. That account is fine for a test drive; for a real hunt, create
the account again with the renter's own address.

Legacy link flow (BACKUP only): `build_hunt_link`
`{hunt_params, channel?, skill_version?}` -> validated
`{url, token, missing_fields, issues, complete}`; v1/v2 callers
(e.g. `skill_version: "2.3.0"`) also get a quiet `upgrade_note` pointing at
the v3 direct flow (the note is absent for v3+ and omitted versions, so
responses stay byte-identical for them). `check_hunt_link` `{token}` ->
`{status: created|opened|started}`. Use these only when the renter
specifically asks to finish on the website.

### skill_version handoff contract (`get_hunt_requirements` / `build_hunt_link`)

Both tools accept an optional `skill_version` string; the `handoff`
guidance in the response follows it:

- Major 1 or 2 (e.g. `"2.3.0"`): the classic `build_hunt_link` handoff
  (collect the brief, call `build_hunt_link`, give your human the url).
  `create_account` is never suggested to a v1/v2 caller.
- Omitted or unparseable: a neutral two-path summary naming BOTH the direct
  flow (`create_account` / login codes -> `create_hunt` ->
  `approve_hunt_outreach`) and the web-link flow (`build_hunt_link`).
- v3+ (e.g. `"3.0.0"`): the direct end-to-end flow (accounts and keys in
  chat, `create_hunt`, screen, `approve_hunt_outreach`).

## REST: `/api/v1/agent/*` (same contract, Bearer auth)

Public:

- `POST /api/v1/agent/accounts` `{email, first_name?, last_name?, channel?}` -> 201 `{user_id, api_key, ...}` (`email` is the renter's own address; a placeholder-domain address adds `email_warning` to the body)
- `POST /api/v1/agent/accounts/login-code` `{email}` -> 200
- `POST /api/v1/agent/accounts/verify-code` `{email, code}` -> 200 `{user_id, api_key, ...}`
- `GET /api/v1/agent/places?query=&city=&lat=&lng=&radius=` -> 200 `{places[], count, ...}`

Authenticated (`Authorization: Bearer fless_ak_...`):

- `GET /api/v1/agent/me` -> account summary (identity, credits, trial, hunt count)
- `GET /api/v1/agent/api-keys` -> the account's keys (id, name, prefix; never the token)
- `POST /api/v1/agent/api-keys` `{name}` -> 201 `{id, name, key, scopes}` (full token exactly once)
- `DELETE /api/v1/agent/api-keys/{id}` -> soft revoke; 404 unknown, 409 already revoked
- `POST /api/v1/agent/credits/invoice` `{package_id, return_url?}` -> 201 BitCart invoice
- `POST /api/v1/agent/hunts` `{...brief}` -> 201 `{hunt_id, matched_count, near_miss_count, buildings[], review_state}`
- `GET /api/v1/agent/hunts` -> the renter's hunts
- `GET /api/v1/agent/hunts/{hunt_id}/matches` -> the screening list
- `POST /api/v1/agent/hunts/{hunt_id}/buildings` `{query}` -> 201 added building
- `POST /api/v1/agent/hunts/{hunt_id}/approve` `{approve_building_ids?, remove_buildings?, approve_all_matches?, channel?}` -> 200 decision result
- `GET /api/v1/agent/hunts/{hunt_id}/updates` -> review_state, counts, threads, pending questions
- `POST /api/v1/agent/hunts/{hunt_id}/close` `{reason}` -> 200 closed hunt
- `POST /api/v1/agent/questions/{question_id}/answer` `{answer, send_now?}` -> 200
- `GET /api/v1/agent/calendar?hunt_id=&start_date=&end_date=` -> events + tour threads
- `POST /api/v1/agent/calendar/busy` `{blocks}` -> 201
- `POST /api/v1/agent/calendar/feeds` `{name, ics_url}` -> 201
- `POST /api/v1/agent/tours/{thread_id}/reschedule` `{preferred_times, reason?}` -> 200
- `POST /api/v1/agent/tours/{thread_id}/cancel` `{reason?}` -> 200

Legacy link flow: `POST /api/v1/agent/hunt-links` `{"hunt_params": {...},
"channel": "..."}` -> 201 `{token, url, missing_fields, issues, complete}`;
`GET /api/v1/agent/hunt-links/{token}` resolves (marks opened);
`GET /api/v1/agent/hunt-links/{token}/status` -> `created|opened|started`.

## The screening list (`create_hunt` / `get_hunt_matches`)

Every building row carries:

- Identity + location: `hunt_building_id`, `building_id`, `name`, `address`,
  `address_city`, `address_state`, `zip_code`, `latitude`, `longitude`,
  `distance_miles`, `website`, `contact_available`
- Fit: `match_tier` ("match" or "near_miss"; near_miss rows carry
  `near_miss_detail`), `price_range`, `bedroom_options`
- `screening_policies`: the renter-safe screening fields, whitelisted:
  - restrictions: `age` (55+/62+ rules), `income_restriction` / `income_limit`
    / `income`, `animal_types`, `dog_breeds`, `smoking`
  - policies: every building policy key EXCEPT keys containing
    email/phone/source/internal (values clamped to 200 chars)
  - fees: `pet_fee`, `application_fee`
  - A building with nothing on file yields `{}` (absent means unknown, never
    "allowed" -- confirm via `additional_questions` at hunt creation).
- Raw emails, tags, source URLs, internal notes, and full amenity dumps never
  cross this layer.

`create_hunt` / `get_hunt_matches` also return `matched_count`,
`near_miss_count`, `review_state` (NULL briefly right after creation, then
`awaiting_user_approval`), and a `next_step` hint.

## Approval-gate / review endpoints (dashboard + legacy)

The dashboard's own surfaces (owner session required; agents never hold a
user session):

- `GET /api/v1/hunts/{id}/review` -> full approval-gate payload (`counts`,
  per-building eligibility, near-miss proposals, realtor branding). 409 for
  legacy hunts created before the gate (`review_state` NULL).
- `GET /api/v1/hunts/{id}/review/status` -> lightweight
  `{review_state, counts, mode}` polling payload.
- `POST /api/v1/hunts/{id}/review/decision` `{approve_all_remaining?,
  approvals?, removals?, confirm: true}` -> `{released, approved, removed,
  outreach_dispatched, email_outreach_dispatched, form_jobs_created,
  skipped_no_channel, ...}`. FAIL-CLOSED: buildings the body does not
  explicitly approve are removed. Only `awaiting_user_approval` hunts decide
  here; wrong state -> 409; `confirm` must be true -> else 400.
- Agent tools wrap these same handlers: `approve_hunt_outreach` /
  `POST /api/v1/agent/hunts/{id}/approve` is the agent path; the dashboard
  decision endpoint stays with the human's browser session.

`GET /api/v1/openapi.json`: curated public spec.

## Limits

Anonymous: ~120 requests/min/IP (429 + `Retry-After`). Hunt links live 7
days. `create_account` is rate-limited per IP (15/day); login codes are
5 attempts per code and 15 minutes per code.

## Rate of data

Rents/scores refresh with each city's data pipeline; treat any single value as
"as published by Fless" and prefer the API over memory when dates matter.

## Errors

Tool errors come back as `isError: true` results whose `structuredContent`
carries `{error: {code, message, hint, docs_url, retryable}}`; the REST
endpoints return the same body with a matching HTTP status. Full catalog and
recovery per code: references/ERRORS.md.
