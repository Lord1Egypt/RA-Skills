# Setup: keys, scopes, requests and errors

## Get a site API key

The user does this in their site's admin, not you:

1. Open the site admin and go to **Settings > API Keys > Create API Key**.
2. Name the key after the tool that will use it, for example "Claude Code".
3. Tick only the permissions the job needs (table below), or pick one of the two "AI assistant" presets. The presets tick a sensible set and expire after 90 days.
4. Optionally set an expiry date.
5. Copy the key. It is shown **once** and cannot be shown again.

Keys are per site. There is no account-level key, and the API cannot create keys.

The user stores the key themselves, outside the project, for example in their own terminal before starting the agent:

```bash
export FRESHSTORE_SITE_URL="https://example.com"
export FRESHSTORE_API_KEY="..."   # the user pastes the key here, in their terminal, never in the chat
```

The key value stays with the user. The agent does not request it, write it to a file or print it; it only checks that the variable is set. If the user keeps it in a `.env` file, they edit that file themselves; check that the file is listed in `.gitignore` and tell them if it is not.

## Base URL

`https://{site-domain}/api`, using the address the site answers on. Each site has its own API, its own keys and its own rate limit.

## Auth and headers

```
Authorization: Bearer YOUR_API_KEY
User-Agent: FreshStoreAgentSkill/1.0
Content-Type: application/json
```

A bad, missing or expired key returns **403** `{"error":"Forbidden"}`, not 401.

The site sits behind a CDN that blocks common HTTP library User-Agents (for example `python-requests`, `curl/`, `axios/`, `node-fetch/`, `Go-http-client/`) on site pages, with an HTML "403 Forbidden" page. API calls that carry a key are let through, but always send a named User-Agent anyway: the public `GET /api/store/status` call carries no key and rejects a library or empty User-Agent.

## Scopes

A key holds broad abilities (`read`, `write`, or Full Access) and optional per-resource abilities such as `products:read` or `articles:write`. `GET` needs read; `POST`, `PATCH`, `PUT` and `DELETE` need write. If a key holds any per-resource ability, every call must match one for its path.

| Path starts with | Resource ability |
|---|---|
| `/products`, `/tags`, `/feeds` | `products` |
| `/offers` | `offers` |
| `/categories`, `/populators` | `categories` |
| `/brands` | `brands` |
| `/articles`, `/images` | `articles` |
| `/article-categories` | `article-categories` |
| `/pages`, `/zones` | `pages` |
| `/analytics` | `analytics` |
| `/settings`, `/launch-plan`, `/redirects` | `settings` |
| `/store`, `/tools`, `/recommendations` | `store` |
| `/users` | `users` |

Things that catch people out:

- The admin offers `store:read` but no `store:write`. So the `POST /api/store/...` calls (Retire Catalogue, Clean, Clear Cache, Rebuild Sitemap, template switch) need a Full Access key, or the broad Write box with no per-resource boxes.
- The AI assistant presets leave out `settings`, so they cannot list or change redirects.
- A missing ability returns `403` with a message such as `{"message": "This token does not have access to products."}`. Tell the user which box to tick; do not look for another way round.

Narrowest key per job:

| Job | Key needs |
|---|---|
| Read products, articles or analytics | `products:read`, `articles:read`, `analytics:read` |
| Add or edit products and offers | `products:read` and `:write`, `offers:read` and `:write`, `categories:read` |
| Write and schedule articles | `articles:read` and `:write`, plus `article-categories:read` to find category ids |
| Fix redirects | `settings:read` and `settings:write` |
| Clean the catalog, retire an old catalog | Full Access (they write across many resources and `store`) |
| Product feeds | `products:read` and `:write`, `categories:read` |

A `write` ability does not cover reads on a scoped key: "read before you write" needs the matching `read` box too.

## Rate limit

60 requests a minute, per key, per site. Responses carry `X-RateLimit-Limit` and `X-RateLimit-Remaining`. Over the limit: `429 {"error":"Too Many Requests"}`. Wait for the minute to roll over. Prefer bulk endpoints (bulk redirects, Amazon link import, CSV import) over one call per row.

## Response shape

Success: `{"data": ...}`. Lists add Laravel pagination:

```json
{
  "data": [],
  "links": { "next": "...?page=2" },
  "meta": { "current_page": 1, "last_page": 10, "per_page": 15, "total": 150 }
}
```

`page` (default 1) and `per_page` (default 15, max 100). `GET /api/redirects` defaults to 50 a page and returns only `meta.total`, `meta.per_page` and `meta.current_page`.

Booleans on write: JSON `true`/`false`, or the strings `"true"`, `"false"`, `"1"`, `"0"`.

## Errors

| Status | Meaning | What to do |
|---|---|---|
| 402 | `not_enough_chips`: no AI chips left | Stop. Tell the user. |
| 403 JSON `{"error":"Forbidden"}` | Bad, expired or wrong-site key | Ask the user to check the key and site URL |
| 403 JSON with `message` | Key lacks a scope | Name the scope to add |
| 403 HTML page | Blocked at the CDN | Set a named User-Agent |
| 404 | Unknown route or id | Re-read the list; do not guess ids |
| 409 | Site upgrading (retry once after a minute), or a feed run already going (do not retry; wait for the run) | See message |
| 422 | Validation or a business rule refused it | Read `message` and `errors`, fix the input |
| 429 | Rate limit | Wait for the next minute |
| 503 `installing` | Site still being built | Wait `Retry-After` seconds |
| 503 `ai_generation_failed` | An AI call failed | Retry later, or tell the user |

## Public status check (no key)

```bash
curl -sS -A "FreshStoreAgentSkill/1.0" "$FRESHSTORE_SITE_URL/api/store/status"
```

Returns `{"data":{"up":true}}`, or `up: false` with a `reason`.
