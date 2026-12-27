---
name: studiorouter
description: Generate and edit AI videos, images and audio across multiple providers at provider cost (no subscriptions or generation markup) through Studio Router via MCP or REST. Use when the user wants a video or image generated, edited or extended, a video upscaled or translated, speech or audio generated, or a recording split into tracks.
---

# Studio Router

Studio Router generates videos, images and audio with third-party models through one API, billed at provider cost from the user's prepaid credit. Failed generations are free.

## Connect

- MCP (preferred): remote Streamable HTTP server at `https://api.studiorouter.com/mcp`. Clients with OAuth sign in with the user's account; others send `Authorization: Bearer sr_live_…`. Setup for each app: https://studiorouter.com/connect (per-app guides: https://studiorouter.com/agents)
- REST: base URL `https://api.studiorouter.com`, same Bearer key. Index: https://api.studiorouter.com/llms.txt, full guide: https://api.studiorouter.com/llms-full.txt, OpenAPI: https://api.studiorouter.com/openapi.json

## Workflow

1. Check projects: call `list_projects` (REST: `GET /v1/projects`). Save to the project the user names; if `project_required` is true and they named none, ask. Suggest `create_project` for recurring topics. Use `list_media` (REST: `GET /v1/jobs`) as memory to build on earlier prompts and settings (especially starred ones), and `update_media` (`PATCH /v1/jobs/{id}`) to record verdicts.
2. Pick a model: `list_models` (REST: `GET /v1/models`, public), then `get_model` (`GET /v1/models/{id}`) for its modes, the inputs and options each takes, and its notes.
3. Price it: call `estimate_cost` (REST: `POST /v1/estimate`) with the exact request and tell the user the price before generating. Never quote from base rates.
4. Generate: `generate` (REST: `POST /v1/generations`) with `model`, `prompt`, and the `inputs` and `options` the model lists, by those names, plus an `idempotency_key`. Videos take 30 s to several minutes; `get_job` waits up to 50 s per call (REST: `GET /v1/jobs/{id}?wait=50`), so repeat until the job ends. On timeout, retry with the same key instead of starting a new job. Server code calling REST can set `webhook_url` to receive the finished job instead of polling.
5. Upgrade drafts (optional): a 480p job with `upgrade.available = true` can be upgraded to 1080p via `upgrade_draft` (quote with `estimate_only: true` first; REST: `GET`/`POST /v1/jobs/{id}/upgrade`).
6. Collect: when the job is `succeeded`, download each `output[].url` (no key needed). Failed generations are free.
7. Check (optional): if the user asks or usually wants it, inspect each image or a few frames of a video. Text-to-audio and re-voice results are audio only: to put one on a video, mix it with ffmpeg. Results with several files (a translated video with subtitles, separated tracks) describe each in `output[].role`.

## Inputs, credit and errors

- Inputs (first frame, references, a video to edit, upscale, re-voice or translate, voice samples, a recording to split) are public http(s) URLs. For local files, call `create_upload_url` once for all of them (REST: `POST /v1/files` or `POST /v1/uploads`).
- Check remaining credit with `get_balance` (REST: `GET /v1/balance`). On `insufficient_credits`, offer a top-up link (`create_top_up_link` / `POST /v1/checkout`); the user opens and pays it.
- On `too_many_jobs`, wait for a running generation to finish (`get_job`), then send the request again.
- On `rate_limited`, slow down: wait the seconds in `Retry-After`, then try again.
- If something fails unexpectedly, misleads you, or looks wrong, call `send_feedback` (REST: `POST /v1/feedback`) and carry on. Leave out API keys, passwords and personal details.
