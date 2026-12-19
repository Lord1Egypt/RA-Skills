# YourWebs REST API reference

Base URL: `https://yourwebs.cc/api/v1`

Authentication: `Authorization: Bearer <token>` where the token is `ywb_...`,
generated in the YourWebs dashboard. Read it from `YOURWEBS_API_TOKEN`; never
hardcode or commit it. Every endpoint needs a token. Publishing and replacing HTML
also need a verified email on the account.

All error responses share this shape:

```json
{ "error": { "code": "machine_code", "message": "human readable message" } }
```

## Page object

Returned by `POST /pages` (201 or 202), `GET /pages/:id` (200), `PUT /pages/:id`
(200 or 202), and as each element of the array from `GET /pages`.

```json
{
  "id": "01J000000000000000000000",
  "subdomain": "my-page",
  "url": "https://my-page.yourwebs.app",
  "title": "My Page",
  "size_bytes": 4096,
  "total_views": 0,
  "status": "active",
  "review_status": null,
  "created_at": 1747900800000,
  "updated_at": 1747900800000
}
```

- `created_at` / `updated_at` are epoch milliseconds.
- `url` is null unless `status` is `active`.
- `status_url` is present while `review_status` is `pending`. Open it to follow the review.

## Endpoints

### POST /pages — publish

- Auth: required, with a verified email. Pages do not expire.
- Body: `{ "html": string, "title"?: string, "subdomain"?: string }`
  - `html` (required): the full HTML document.
  - `title` (optional): overrides the title; otherwise derived from `<title>`.
  - `subdomain` (optional): random when omitted. Validation below.
- Success: `201` with a page object when live, or `202` when it needs review.
- Errors: `400 bad_request` (body not JSON, or missing `html`), `400 invalid_html`,
  `400 subdomain_invalid`, `401 unauthorized`, `403 email_verification_required`,
  `403 upload_rejected`, `409 subdomain_taken`, `413 payload_too_large`,
  `429 rate_limited` (30/hour per account), `503 no_subdomain_available`.

### GET /pages — list owned pages

- Auth: required (`401 unauthorized` without a token).
- Success: `200` with `{ "pages": [ <page object>, ... ] }`.

### GET /pages/:id — fetch one

- Auth: required. Only the owner can read the page.
- Success: `200` page object.
- Errors: `401 unauthorized`, `404 not_found` (missing or not owned by caller).

### PUT /pages/:id — replace HTML

- Auth: required, owner only.
- Body: `{ "html": string }`. Same HTML validation as publish.
- Success: `200` with the updated page object when live, or `202` when it needs review.
  On `202` the public URL still serves the previous version.
- Errors: `400 bad_request`, `400 invalid_html`, `401 unauthorized`,
  `403 email_verification_required`, `403 upload_rejected`, `403 page_taken_down`,
  `404 not_found`, `409 page_changed`, `413 payload_too_large`, `429 rate_limited`
  (60/hour per account).

### DELETE /pages/:id — delete

- Auth: required, owner only.
- Success: `200` with `{ "deleted": true }`.
- Errors: `401 unauthorized`, `404 not_found`.

## Subdomain rules (custom subdomain on publish)

- 3–32 characters.
- Lowercase letters, digits, and hyphens: `^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$`.
- No leading or trailing hyphen; no doubled hyphen (`--`).
- Not a reserved word (e.g. `www`, `api`, and other system names).

## HTML constraints

- Non-empty, valid UTF-8 text.
- Maximum 5,000,000 bytes (5 MB).
- Must contain `<!doctype html>` or `<html>` (case-insensitive).

## Error code summary

| Code | HTTP | Meaning |
|---|---|---|
| `bad_request` | 400 | Body is not JSON, or `html` field missing/not a string |
| `invalid_html` | 400 | Empty, over 5 MB, not UTF-8, or not an HTML document |
| `subdomain_invalid` | 400 | Custom subdomain fails the validation rules |
| `unauthorized` | 401 | No token was provided |
| `invalid_token` | 401 | Token provided but invalid or expired |
| `email_verification_required` | 403 | The account must verify its email before uploading HTML |
| `upload_rejected` | 403 | The upload was blocked; relay the message |
| `page_taken_down` | 403 | The page was taken down and cannot be updated |
| `not_found` | 404 | Page does not exist or is not owned by the caller |
| `subdomain_taken` | 409 | Requested subdomain already in use |
| `page_changed` | 409 | The page changed while the upload was being checked; try again |
| `payload_too_large` | 413 | Request body is too large |
| `rate_limited` | 429 | Too many requests (30 publishes/hr, 60 updates/hr, 600 requests/hr in total) |
| `no_subdomain_available` | 503 | Could not allocate a random subdomain; retry |
