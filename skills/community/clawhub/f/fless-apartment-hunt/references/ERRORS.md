# Error catalog and recovery

Every Fless agent surface returns the same error shape:

```json
{"error": {"code": "...", "message": "...", "hint": "...", "docs_url": "https://fless.io/hunt-how-to.md", "retryable": false}}
```

MCP tools surface it as an `isError: true` result with this body in
`structuredContent`; REST endpoints return the same body with a matching HTTP
status (401/402/403/404/409/429 per code below).

## Account + auth codes

| Code | HTTP | Meaning | Recovery |
|---|---|---|---|
| `UNAUTHORIZED` | 401 | Missing, invalid, or revoked API key on an authenticated tool (consumer or `realtor_*`) | Call `create_account` for a new user, `request_login_code` then `verify_login_code` for an existing user, or use the renter's saved key from Settings. Send `Authorization: Bearer fless_ak_...` (or the `api_key` argument). Admin accounts can NEVER authenticate with a key |
| `ACCOUNT_EXISTS` | 409 | `create_account` with an email that already has an account | Do NOT retry create: switch to `request_login_code` + `verify_login_code`, or ask the renter for their saved API key |
| `CODE_EXPIRED` | 400 | No active login code for that email, or it expired (15-minute TTL) | Call `request_login_code` again for a fresh 6-digit code |
| `INVALID_CODE` | 400 | The 6-digit code does not match (5 attempts per code, then it is discarded) | Re-read the code with the renter; after 5 attempts request a new one |
| `FORBIDDEN` | 403 | Admin accounts cannot use the agent account/login-code flows | Use the admin's normal dashboard sign-in; agents never act for admin accounts |
| `NOT_FOUND` | 404 | Unknown hunt/question/thread id, OR a record that exists but is not yours (no existence leak: both look identical) | Check `hunt_id` / `question_id` / `thread_id`; `list_hunts` shows your hunts. `search_places` uses it for an unmatched city |
| `INSUFFICIENT_CREDITS` | 402 | The action needs more credits than the balance | `create_credit_invoice` (or the renter's Billing page) for a BitCart checkout URL; credits grant automatically when payment confirms. Trial accounts have hunts covered |

## Hunt + state codes

`get_hunt_matches` (and the `create_hunt` response) carry each building's
`screening_policies`; the whitelisted fields are cataloged in
references/API.md. Field-level error codes:

| Code | HTTP | Meaning | Recovery |
|---|---|---|---|
| `INVALID_STATE` | 409 | Wrong lifecycle state: approving a released/closed hunt, acting before the gate is set (a just-created hunt may report `review_state: null` for a moment), rescheduling/cancelling a tour no longer in a schedulable state | Re-read with `get_hunt_matches` / `get_hunt_updates`, then act on the actual state |
| `ALREADY_IN_HUNT` | 409 | `add_building_to_hunt`: every inventory match for the query is already in the hunt (top 3 named) | `get_hunt_matches` to see the current list |
| `AMBIGUOUS_MATCH` | 409 | `add_building_to_hunt`: several buildings match the query; NOTHING was added (top 3 named with building_ids) | Re-call with a more specific name fragment |
| `RATE_LIMITED` | 429 | Too many requests | Wait for `Retry-After` seconds, then retry |
| `SUBSCRIPTION_REQUIRED` (402 class) | 402 | Realtor trial expired while advancing the funnel | Realtors subscribe under Billing at fless.io/realtor ($49.99/mo flat, 15-day free trial). Reads and curation edits stay ungated |

## Brief + data codes

| Code | Meaning | Recovery |
|---|---|---|
| `CITY_NOT_FOUND` | Unknown city id/slug/name | List cities (`search_cities` / cities listing) and retry |
| `COMING_SOON_CITY` | City hasn't launched | Offer the waitlist page `https://fless.io/city/{slug}` instead of a hunt |
| `INVALID_MOVE_IN_DATE_PAST` | move_in_date not future | Ask for a later date |
| `PRICE_RANGE_INVALID` | min >= max | Ask for a corrected budget |
| `INVALID_REQUEST` | Bad enum/format/value (message names the field) | Read `message`, fix, retry |
| `MISSING_FIELDS` | Tool argument absent | Supply the named field |
| `INVALID_AMENITIES` (issue, soft) | amenities not in the expected shape | `create_hunt` wants an ARRAY of names; `build_hunt_link` wants `{name: true}` |
| `NOT_FOUND` / `CITY_NOT_FOUND` / `NEIGHBORHOOD_NOT_FOUND` / `POST_NOT_FOUND` / `ARTICLE_NOT_FOUND` (markdown) | No rendition at that URL | Use the listed alternates |
| `LINK_EXPIRED` | Hunt link older than 7 days or unknown | Rebuild via `build_hunt_link` |

## Approval-gate 409 semantics (2.0.0)

- `GET /hunts/{id}/review` on a LEGACY hunt (created before the gate,
  `review_state` NULL) returns 409: those hunts were ungated and outreach was
  dispatched by the old workflow at creation time, so there is nothing to
  review. Only hunts created after the gate carry a `review_state`.
- `GET /hunts/{id}/review/status` on a legacy hunt is NOT an error: it reports
  `review_state: null` so polling after creation stays stable.
- `POST /hunts/{id}/review/decision` on anything other than
  `awaiting_user_approval` (or the client deciding a realtor hunt at
  `awaiting_client_approval`) returns 409 naming the current state.
- Outreach is gated by `OutreachGatedError` semantics: outreach (email or contact form) may
  ONLY be released for legacy hunts (review_state NULL) or hunts explicitly
  released via the decision endpoint (agent twin: `approve_hunt_outreach`).
  Every other gate value blocks outreach; fail-closed. The backend enforces
  this in the workflow, all outreach tasks, and the send service.

Agent-driven error reporting: every failed validation is logged by Fless with
the field and code, so fixing your brief per the `hint` also improves the
published docs. When a fix contradicts this skill's reference files, trust the
live `hint` and re-read `https://fless.io/hunt-how-to.md` (it is regenerated
from the same source of truth).
