# LDR API Reference

This document describes the Local Deep Research (LDR) API endpoints used by this skill.

> **Two API generations.** LDR's web layer moved from Flask to FastAPI in the
> 2.0 series, changing both paths and some field names:
>
> | Action | LDR ≤ v1.10.x (`classic`) | LDR ≥ 2.0 (`v2`) |
> |---|---|---|
> | Start research | `POST /research/api/start` | `POST /api/start_research` |
> | Status | `GET /research/api/status/{id}` | `GET /api/research/{id}/status` |
> | Report | `GET /research/api/report/{id}` | `GET /api/report/{id}` |
> | Terminate | `POST /research/api/terminate/{id}` | `POST /api/terminate/{id}` |
> | History list | `GET /research/api/history` | `GET /api/history` |
>
> The skill script auto-detects the layout (probe on `GET /api/queue/status`,
> which only exists on ≥ 2.0) or honors `LDR_API_STYLE=classic|v2`. The
> endpoint details below are shown once; they apply to both generations at
> the mapped paths. v2 ignores unknown body keys, so `language` (classic-era)
> is simply not applied there.

## Base URL

Default: `http://127.0.0.1:5000`  
Configurable via `LDR_BASE_URL` environment variable.
Note: on recent macOS, port 5000 may be occupied by AirPlay Receiver — bind
LDR to another port (and set `LDR_BASE_URL`) if requests return HTTP 403 with
`Server: AirTunes/...`.

## Authentication (login + CSRF)

LDR uses **form-based login with a CSRF token**; it does **not** use HTTP Basic Auth. A proper login flow is required before calling the research API:

1. **GET** the login page (e.g. `/auth/login`) to obtain the login cookie and CSRF token (e.g. from a hidden form field `csrf_token` or `_csrf`).
2. **POST** the login form with `username`, `password`, and the CSRF token (typically `application/x-www-form-urlencoded`).
3. Use the resulting login cookie for subsequent requests. For state-changing **POST** requests (e.g. `/research/api/start`), include the CSRF token in a header (e.g. `X-CSRFToken`) if the server expects it.

The skill script keeps this auth state only in a temporary cookie jar for the duration of its run and deletes it on exit. Credentials are for **your LDR instance only** and must be provided via environment variables (never in committed config). All requests, including login, stay on the origin configured in `LDR_BASE_URL`. The skill script implements this flow automatically.

| Env var | Purpose |
|--------|---------|
| `LDR_SERVICE_USER` / `LDR_USERNAME` | LDR account username |
| `LDR_SERVICE_PASSWORD` / `LDR_PASSWORD` | LDR account password |
| `LDR_LOGIN_URL` | Login page URL (default: `$LDR_BASE_URL/auth/login`; same origin as `LDR_BASE_URL` required) |

---

## Endpoints

### POST {start} — `/research/api/start` or `/api/start_research`

Start a new research job. Requires authentication (login flow above) and the CSRF token for POST.

**Request Body:**
```json
{
  "query": "string (required)",
  "mode": "quick|detailed (optional, default: detailed)",
  "language": "string (optional)",
  "search_tool": "searxng|auto|local_all (optional, default: auto)",
  "iterations": "number (optional)",
  "questions_per_iteration": "number (optional)",
  "max_results": "number (optional)"
}
```

**`mode`** — Research output type:
- **`quick`** — Quick Summary: fewer cycles, shorter output, faster run.
- **`detailed`** — Detailed Report: full multi-cycle research, full markdown report and citations.

**`language`** — Output language for the report/summary. ISO 639-1 code (e.g. `en`, `es`, `fr`, `de`, `zh`, `ja`). Omit or leave empty for LDR default (often English).

**Response (200 OK):**
```json
{
  "research_id": "uuid-string",
  "mode": "detailed",
  "search_tool": "auto",
  "submitted_at": "2026-03-10T08:00:00Z",
  "status": "queued",
  "estimated_duration_seconds": 300
}
```

**Error Responses:**  
`400` Bad Request, `401` Unauthorized / login required, `500` Internal Server Error.

---

### GET {status} — `/research/api/status/{research_id}` or `/api/research/{research_id}/status`

Check the status of a research job. Requires authentication.

**Path Parameters:** `research_id` — research job UUID.

**Response (200 OK):**
```json
{
  "research_id": "uuid-string",
  "state": "pending|running|completed|failed|timeout",
  "progress": 45,
  "message": "Synthesizing sources from iteration 2...",
  "last_milestone": "...",
  "current_iteration": 2,
  "total_iterations": 3,
  "sources_found": 24,
  "questions_generated": 12,
  "started_at": "...",
  "updated_at": "..."
}
```

**Error Responses:** `401` Unauthorized, `404` Not Found.

---

### GET {report} — `/research/api/report/{research_id}` or `/api/report/{research_id}`

Fetch the complete research report. Requires authentication.

---

### POST {terminate} — `/research/api/terminate/{research_id}` or `/api/terminate/{research_id}`

Request cancellation of a queued or running research job. Requires authentication.

**Response (200 OK):**
```json
{"status": "success", "research_id": "uuid-string", "message": "..."}
```

Already-terminal jobs return success with a message like "Research already completed".

---

### GET {history} — `/research/api/history` or `/api/history`

List recent research jobs, newest first. Requires authentication.

**Query Parameters:** `limit` (default 200, capped server-side), `offset`.

**Response (200 OK):** JSON array (classic and `/api/history` return a raw list; the newer `GET /history/api` wraps it as `{"status":"success","items":[...]}`). Each item includes `id`, `title`, `query`, `mode`, `status`, `created_at`, `completed_at`.

**Path Parameters:** `research_id` — research job UUID.

**Response (200 OK):**
```json
{
  "research_id": "uuid-string",
  "query": "original research query",
  "mode": "detailed",
  "summary": "Executive summary...",
  "report_markdown": "# Full Report\n\n...",
  "sources": [{"id": 1, "title": "...", "url": "...", "snippet": "...", "type": "web|local_doc", ...}],
  "iterations": 3,
  "total_questions": 24,
  "total_sources": 48,
  "created_at": "...",
  "completed_at": "...",
  "execution_time_seconds": 900
}
```

**Error Responses:** `400` Not yet completed, `401` Unauthorized, `404` Not Found.

---

## Health Check

**GET /health** — Check if the LDR service is running. No auth required for typical setups.

```json
{"status": "healthy", "version": "1.0.0", "uptime_seconds": 86400, "active_jobs": 3, "queued_jobs": 1}
```

---

## Error Codes

| Code | Meaning | Handling |
|------|---------|----------|
| 400 | Bad Request | Fix request parameters |
| 401 | Unauthorized | Log in again |
| 404 | Not Found | Verify research_id or path |
| 429 | Too Many Requests | Retry after delay |
| 500 | Internal Error | Retry with backoff |

---

## Testing auth (login + CSRF)

Do **not** use `curl -u user:pass` (Basic Auth). Instead:

1. Set `LDR_SERVICE_USER` and `LDR_SERVICE_PASSWORD` (or `LDR_USERNAME`/`LDR_PASSWORD`).
2. Run the skill script: `scripts/ldr-research.sh start_research --query "test"` and look for "Login successful".
3. Or open `LDR_LOGIN_URL` in a browser and sign in to confirm LDR’s login page and credentials.
