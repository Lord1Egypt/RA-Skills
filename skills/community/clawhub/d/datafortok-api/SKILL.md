---
name: datafortok-api
description: TikTok data API for AI agents. Fetches public TikTok profiles and videos as JSON with DataForTok (datafortok.com) or its MCP server - a profile's follower, following, like and video counts, or one video's plays, likes, comments, shares, saves, caption, sound and hashtags. Use when the user asks for TikTok numbers about a public account or video, wants TikTok data in code (Python, JavaScript, curl), or another DataForTok skill needs data. No TikTok login needed, pay per result.
compatibility: Needs network access to api.datafortok.com and a DataForTok API key in DATAFORTOK_API_KEY (or the DataForTok MCP server connected). Scripts need Python 3.9+, standard library only.
metadata:
  author: DataForTok
  version: "1.0"
  homepage: https://datafortok.com
  openclaw:
    requires:
      env:
        - DATAFORTOK_API_KEY
      bins:
        - python3
    primaryEnv: DATAFORTOK_API_KEY
    envVars:
      - name: DATAFORTOK_API_KEY
        required: true
        description: DataForTok API key (sk_live_ for real data, free sk_test_ for sample data). https://datafortok.com/dashboard/keys
      - name: DATAFORTOK_BASE_URL
        required: false
        description: Optional API base URL; defaults to https://api.datafortok.com
    homepage: https://datafortok.com
---

# DataForTok API

DataForTok returns public TikTok data as JSON. This skill covers two endpoints: **profile** and **video**.

## 1. Pick the access path

1. **MCP tools available?** If tools named `tiktok_profile`, `tiktok_video`, `get_job`, `get_account` exist, use them. A tool that answers with a job id and `status: running` is not finished: call `get_job` with that id after a few seconds. Never call the scraper tool again for the same input (that is a second charge).
2. **Else, `DATAFORTOK_API_KEY` set?** Run `scripts/dft.py` (no dependencies):
   - `python3 scripts/dft.py profile tiktok @OtherName https://www.tiktok.com/@third`
   - `python3 scripts/dft.py video <url> [<url> ...]`
   - `python3 scripts/dft.py account` (balance; free)
   Each input prints one JSON line with `status` `ok` (and `result`), `unavailable` (and `reason`), or `error` (and `code`).
3. **Neither?** Stop and tell the user: get a key at https://datafortok.com/dashboard/keys (100 free lookups (400 credits) after confirming the email, no card; or a free `sk_test_` key that returns sample data), then `export DATAFORTOK_API_KEY=...`. Do not try to scrape TikTok directly and do not suggest the user's TikTok login: DataForTok works without one.

## 2. Inputs

- Profile: a username, `@Handle`, or `https://www.tiktok.com/@name`. Case and a leading `@` are ignored. 2-24 characters: letters, digits, `_`, `.`.
- Video: the browser URL (`/video/<id>` or `/photo/<id>`), a short link (`vm.tiktok.com/...`, `vt.tiktok.com/...`, `tiktok.com/t/...`) or the numeric id.

## 3. Cost: check before big runs

- 4 credits per result (about $0.0012-0.002 depending on the credit pack). One profile or one video = one result.
- A failed job costs nothing. "No data" (`unavailable`) costs one result.
- Before more than ~25 lookups, run `get_account` / `dft.py account`, tell the user the estimated credits (inputs x 4), and confirm.
- A `sk_test_` key returns made-up sample data. If results have `mode: "test"`, say so in your answer and do not present the numbers as real.

## 4. Reading results

Key fields: see [references/fields.md](references/fields.md). The essentials:
- Profile: `followers`, `following`, `likes` (total likes on all videos), `videos`, `verified`, `private`, `id` (stable across username changes). Counts are exact.
- Video: `stats.plays/likes/comments/shares/saves`, `createdAt`, `author.username`, `description`, `hashtags`, `music`, `durationSeconds`, `type` (`video` or `photo`). Counts are **rounded by TikTok** once large.
- Media URLs (`avatarUrl`, `coverUrl`, `playUrl`, `downloadUrl`) expire about 48 h after the fetch: never store them as permanent links.

## 5. Errors

| What you see | Do this |
|---|---|
| `unavailable` `not_found` | Account or video does not exist, was deleted, banned or is hidden. Tell the user; do not retry soon |
| `unavailable` `private` | The video belongs to a private account. A private **profile** still returns its card with `private: true` |
| `validation_failed` (400) | Fix the input format (section 2) |
| `unauthenticated` (401) | Key missing or wrong. Ask the user to check `DATAFORTOK_API_KEY` |
| `insufficient_credits` / `api_key_cap_reached` (402) | Stop. Tell the user to add credits at https://datafortok.com/dashboard/billing or raise the key's cap |
| `rate_limited` (429) | Wait `Retry-After` seconds (the script does this) |
| job `failed` `upstream_error` | Temporary; not charged. Retry once later |

## 6. Writing code for the user

When the user wants code rather than an answer, use the official client if the project can install it: Python `from datafortok import DataForTok` (3.11+; `DataForTok()` reads `DATAFORTOK_API_KEY` and `DATAFORTOK_BASE_URL`; `api.tiktok_profile({"username": "tiktok"})`) or TypeScript `import { DataForTok } from "@datafortok/client"` (`new DataForTok({ apiKey, baseUrl: "https://api.datafortok.com" })`; `api.run("tiktokProfile", { username: "tiktok" })`). They are on PyPI (`datafortok`) and npm (`@datafortok/client`); setup: https://datafortok.com/docs/python-client and https://datafortok.com/docs/typescript-client. Otherwise plain HTTP:

```python
import os, requests
r = requests.post("https://api.datafortok.com/v1/tiktok/profile?wait=true",
                  headers={"Authorization": f"Bearer {os.environ['DATAFORTOK_API_KEY']}"},
                  json={"username": "tiktok"}, timeout=70)
job = r.json()            # 200: finished job; 202: {"id", "status", "statusUrl"} -> poll GET /v1/jobs/{id}
profile = (job.get("results") or [None])[0]
```

Handle `202` by polling `GET https://api.datafortok.com/v1/jobs/{id}` every 2 s until `status` is `succeeded` or `failed`. Send an `Idempotency-Key` header (any UUID) so retries never create a second job. Docs: https://datafortok.com/docs (Markdown index: https://datafortok.com/llms.txt).
