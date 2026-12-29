---
name: local-deep-research
description: Multi-cycle deep research through the user's own self-hosted LDR (Local Deep Research) web service. Use only when the user explicitly wants research run through their local LDR instance, e.g. "deep research [topic] via LDR", "run an LDR job on [topic]", "literature review using my local LDR", or "detailed cited report via local deep research". Requires a user-controlled LDR service at LDR_BASE_URL. Do NOT use for simple web lookups, quick factual questions, brief summaries, or research that does not need the local LDR service.
version: 1.1.1
homepage: https://github.com/eplt/local-deep-research-skill
allowed-tools:
  - Bash
permissions:
  - shell
  - network
metadata:
  openclaw:
    emoji: "🔬"
    requires:
      bins:
        - curl
        - jq
      env:
        - LDR_BASE_URL
        - LDR_SERVICE_USER
        - LDR_SERVICE_PASSWORD
    primaryEnv: LDR_BASE_URL
    files:
      - "scripts/ldr-research.sh"
      - "references/api.md"
      - "references/examples.md"
---

# Local Deep Research Skill

This skill interfaces with a locally-hosted LDR (Local Deep Research) service to perform multi-cycle, iterative research with full citations and source tracking.

## What to consider before installing

- **Single pinned endpoint, HTTPS outside loopback**: All requests go only to the origin of `LDR_BASE_URL` (default `http://127.0.0.1:5000`). `LDR_LOGIN_URL` is rejected unless it has the *same origin* (scheme + host + port) and redirects are never followed. Plaintext `http://` is accepted **only for a verified loopback address** (`127.0.0.0/8`, `::1`, `localhost`); everything else — including private LAN hosts — must use `https://` with normal certificate verification. `LDR_ALLOW_INSECURE_HTTP=1` is an explicit, warned development override. Only point it at an LDR instance you control.
- **Required binaries**: Ensure `curl` and `jq` are installed on the host where the skill runs.
- **Credentials**: If your LDR instance requires login, set `LDR_SERVICE_USER` and `LDR_SERVICE_PASSWORD` (or `LDR_USERNAME`/`LDR_PASSWORD`) via **environment variables only** (e.g. exported in your shell or provided by the OpenClaw runtime). The script reads no config files and never writes secrets to disk. Use a dedicated, low-privilege LDR account (e.g. `openclaw_service`).
- **Ephemeral auth**: The script performs a form-based login (username/password + CSRF token) to obtain a short-lived login token. The cookie jar is a temp file deleted when the script exits; no auth state persists after the run. The full script is included at `scripts/ldr-research.sh` — read it before use, and run it in an isolated environment (container/VM) with network restricted to your LDR host if you want extra assurance.

## Configuration

### Credentials (sent only to your LDR instance)

LDR uses form-based login with a CSRF token (not HTTP Basic Auth). The script GETs the login page, POSTs credentials once to your LDR origin, and carries the returned short-lived login token on API calls during that run only. Username and password are sent **only** to the origin in `LDR_BASE_URL` — never to ClawHub, GitHub, or any other server, and never re-sent on redirects (redirects are not followed).

**Do not** put credentials in skill config or committed files. Set them via **environment variables only** (e.g. `LDR_SERVICE_USER`, `LDR_SERVICE_PASSWORD`, or `LDR_USERNAME`/`LDR_PASSWORD`). The script reads no config files. Use a dedicated LDR user (e.g. `openclaw_service`) for this skill.

### All configuration options

- `LDR_BASE_URL` — LDR service URL (default: `http://127.0.0.1:5000`). All requests are pinned to this origin.
- `LDR_LOGIN_URL` — Login page URL (default: `$LDR_BASE_URL/auth/login`). Must be same origin as `LDR_BASE_URL`.
- `LDR_ALLOW_INSECURE_HTTP` — Set to `1` to permit plaintext `http://` to a non-loopback host, including LAN (development override with prominent warning; use `https://` instead).
- `LDR_SERVICE_USER` or `LDR_USERNAME` — LDR account username (local auth only)
- `LDR_SERVICE_PASSWORD` or `LDR_PASSWORD` — LDR account password (local auth only)
- `LDR_DEFAULT_MODE` — Default research mode: `quick` (Quick Summary) or `detailed` (Detailed Report) (default: `detailed`)
- `LDR_DEFAULT_LANGUAGE` — Default output language code for report/summary (e.g. `en`, `es`, `fr`, `de`, `zh`, `ja`); empty = LDR default
- `LDR_DEFAULT_SEARCH_TOOL` — Default search tool: `searxng`, `auto`, `local_all` (default: `auto`)
- `LDR_API_STYLE` — Web API layout: `auto` (default), `classic` (LDR ≤ v1.10.x Flask, paths under `/research/api/`), or `v2` (LDR ≥ 2.0 FastAPI, paths under `/api/`). With `auto` the script probes once per run.

## Research modes (Quick Summary vs Detailed Report)

- **`quick`** — **Quick Summary**: fewer cycles, shorter output, faster. Use when the user wants a concise summary or a quick overview.
- **`detailed`** — **Detailed Report**: full multi-cycle research, full markdown report, full citations and sources. Use when the user wants comprehensive analysis, literature review, or in-depth coverage.

## Actions

### start_research

Fire-and-forget: submit a query to LDR and return a research ID immediately.

**Inputs:**
- `query` (required) — The research question or topic
- `mode` (optional) — `quick` (Quick Summary) or `detailed` (Detailed Report) (default from config)
- `language` (optional) — Output language for the report/summary, e.g. `en`, `es`, `fr`, `de`, `zh`, `ja` (default from config or LDR default)
- `search_tool` (optional) — `searxng`, `auto`, `local_all` (default from config)
- `iterations` (optional) — Number of research cycles (default: LDR's default)
- `questions_per_iteration` (optional) — Questions to generate per cycle

**Returns:**
```json
{
  "research_id": "uuid-string",
  "mode": "detailed",
  "search_tool": "auto",
  "submitted_at": "2026-03-10T08:00:00Z",
  "status": "queued"
}
```

**Usage:**
```bash
# Quick Summary (faster, shorter)
scripts/ldr-research.sh start_research --query "Solid-state battery advances" --mode quick

# Detailed Report with output in Spanish
scripts/ldr-research.sh start_research \
  --query "What are the latest developments in solid-state batteries?" \
  --mode detailed \
  --language es \
  --search_tool searxng
```

### get_status

Check the status of a research job.

**Inputs:**
- `research_id` (required) — The research job ID from start_research

**Returns:**
```json
{
  "research_id": "uuid-string",
  "state": "pending|running|completed|failed|timeout",
  "progress": 45,
  "message": "Synthesizing sources from iteration 2...",
  "last_milestone": "Generated 12 questions from 8 sources"
}
```

**Usage:**
```bash
scripts/ldr-research.sh get_status --research_id <uuid>
```

### get_result

Fetch the complete research report once finished.

**Inputs:**
- `research_id` (required) — The research job ID

**Returns:**
```json
{
  "research_id": "uuid-string",
  "query": "original query",
  "mode": "detailed",
  "summary": "executive summary text",
  "report_markdown": "full markdown report",
  "sources": [
    {
      "id": 1,
      "title": "Source Title",
      "url": "https://example.com",
      "snippet": "relevant excerpt",
      "type": "web|local_doc"
    }
  ],
  "iterations": 3,
  "created_at": "2026-03-10T08:00:00Z",
  "completed_at": "2026-03-10T08:15:00Z"
}
```

**Usage:**
```bash
scripts/ldr-research.sh get_result --research_id <uuid>
```

### cancel_research

Request cancellation of an in-progress (or queued) research job. LDR marks the
job terminated; a worker that has not started yet still aborts at its first
checkpoint.

**Inputs:**
- `research_id` (required) — The research job ID

**Returns:**
```json
{
  "status": "success",
  "research_id": "uuid-string",
  "message": "..."
}
```

**Usage:**
```bash
scripts/ldr-research.sh cancel_research --research_id <uuid>
```

### list_research

List recent research jobs from LDR history (newest first).

**Inputs:**
- `limit` (optional) — Max jobs to return (server caps apply; default server-side 200)

**Returns:** JSON array of job summaries (`id`, `title`, `query`, `mode`, `status`, `created_at`, …).

**Usage:**
```bash
scripts/ldr-research.sh list_research --limit 10
```

## API generation compatibility

LDR moved its web API when the web layer migrated from Flask to FastAPI:

| Action | LDR ≤ v1.10.x (`classic`) | LDR ≥ v2.0 (`v2`) |
|---|---|---|
| start | `POST /research/api/start` | `POST /api/start_research` |
| status | `GET /research/api/status/{id}` | `GET /api/research/{id}/status` |
| report | `GET /research/api/report/{id}` | `GET /api/report/{id}` |
| terminate | `POST /research/api/terminate/{id}` | `POST /api/terminate/{id}` |
| history | `GET /research/api/history` | `GET /api/history` |

With `LDR_API_STYLE=auto` (default) the script probes `GET /api/queue/status`
(v2-only route) after login and selects the layout; on 404 it uses `classic`.
Response field names can also vary between generations; `poll_until_complete`
reads `.state` and tolerates unknown values by continuing to poll. The
`language` payload key is honored on classic-era servers; current v2 ignores
unknown body keys (language then falls back to LDR settings).

## Orchestration Pattern

### Before starting a job (authorization)

Only call `start_research` when the user has **explicitly** asked for
LDR/deep research (see the trigger scope above). Jobs run for minutes and can
consume LLM + search provider capacity on the user's LDR instance. If the
request is ambiguous ("look into X", "what's new in Y"), ask first whether
they want a full LDR deep-research run or a quick lookup, and wait for a
clear yes before submitting. Listing this skill as available is not consent.

### One-shot (wait for completion)

For interactive sessions where the user can wait:

1. Call `start_research`
2. Poll `get_status` every 10-30 seconds
3. When `state == "completed"`, call `get_result`
4. Present the report to the user

### Async (fire-and-forget with follow-up)

For background processing:

1. Call `start_research`, return the `research_id` to the user
2. User can check status later with `get_status --research_id <id>`
3. When ready, call `get_result` to fetch the complete report

### Chained workflows

After research completes:

1. Call `get_result` to get sources
2. Pass sources to other skills (e.g., `markdown-converter`, `summarize`)
3. Build RAG indexes or knowledge bases from the sources

## Error Handling

### start_research failures

- **HTTP/network errors** — Retry with exponential backoff (3 attempts)
- **LDR validation errors** — Return error to user (bad query, invalid params)
- **Auth failures** — Check credentials, return clear error

### get_status / get_result failures

- **Temporarily unavailable** — Retry 2-3 times before surfacing error
- **Research not found** — Return "unknown research_id" error
- **Timeout** — Return state with timeout reason

## Timeouts

- **Per HTTP request** — 30-60 seconds (configurable)
- **Total research duration** — No client-side limit (LDR manages this)
- **Status polling interval** — 10-30 seconds recommended

## Example Session

```
User: "Run a deep research job on quantum computing via my local LDR"

Assistant: That will use your LDR instance for ~5-10 minutes and may consume
LLM/search capacity. Proceeding with a Detailed Report — say stop anytime.
→ start_research(query="latest developments in quantum computing", mode="detailed")
→ Returns: research_id="abc-123", status="queued"

Assistant: Research started (ID: abc-123). Polling progress now.

[After polling...]

Assistant: Research complete! Here's what I found:

## Summary
[summary from get_result]

## Full Report
[report_markdown from get_result]

## Sources (12 found)
1. [Source 1 title](url)
2. [Source 2 title](url)
...
```

## Related Skills

- **academic-deep-research** — Alternative for academic-focused research with APA 7th citations
- **deep-research-pro** — Web-based deep research (no local LDR required)
- **tavily** / **searxng** — Simple web search for quick lookups
- **summarize** — Process LDR output for additional summarization

## Troubleshooting

### LDR service not responding

1. Check `LDR_BASE_URL` is correct
2. Verify LDR service is running: `curl http://127.0.0.1:5000/health`
3. Check LDR logs for errors

### Authentication failures

1. Ensure credentials are set via **environment variables** (e.g. `LDR_SERVICE_USER`, `LDR_SERVICE_PASSWORD`), not in committed config.
2. LDR uses form login with a CSRF token (not Basic Auth). The script GETs the login page, extracts the CSRF token, then POSTs the login form. If LDR uses a different login path or field names, set `LDR_LOGIN_URL` to that path — it must stay on the same origin (scheme + host + port) as `LDR_BASE_URL`.
3. Test: run the script with credentials set and check for "Login successful"; or open `LDR_LOGIN_URL` in a browser and sign in there to verify LDR is up.

### Research stuck in "running" state

1. Check LDR service health
2. Review LDR logs for stuck jobs
3. Consider timeout and restart if >30 minutes with no progress
