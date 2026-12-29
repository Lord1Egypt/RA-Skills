---
name: modeltunnel-video
description: Generate video clips from text, a product photo or reference image with ModelTunnel's async Seedance video API, with a cost estimate before any paid job. Use when the user asks to create, animate or render a video, or asks which video model (Seedance, Kling, Veo, Wan and others) fits a brief or budget.
version: 1.1.0
metadata:
  openclaw:
    requires:
      env:
        - MODELTUNNEL_API_KEY
      bins:
        - node
    primaryEnv: MODELTUNNEL_API_KEY
    envVars:
      - name: MODELTUNNEL_API_KEY
        required: true
        description: ModelTunnel API key (sk-mt-...), created at https://modeltunnel.ai/api. This is a paid service - video and image jobs are billed from the account balance.
      - name: MODELTUNNEL_BASE_URL
        required: false
        description: Optional API base URL override. Defaults to https://modeltunnel.ai/v1.
    homepage: https://modeltunnel.ai
---

# ModelTunnel Video

Generate video clips through ModelTunnel with one API key. The bundled helper submits jobs to the async Seedance task API (`/contents/generations/tasks`), which supports text-to-video and image/reference-to-video with Seedance models (2.0 Mini, 2.0 Fast, 2.0, 2.5 and Flash). The catalog also lists other video models billed per second (Veo, Kling, Wan, MiniMax and others); the helper lists and estimates them by rate × duration, but only submits to the token-billed Seedance task endpoint. Jobs are paid per use, so this skill always estimates cost first and only submits after the user approves.

Get a key and top up at [ModelTunnel Chat](https://modeltunnel.ai/chat?ref=G2PC6AE4&ch=claw_video) or https://modeltunnel.ai/api.

## Current live prices (checked 2026-12-28)

| Model ID | Effective price | Discount | Notes |
|---|---:|---:|---|
| `dreamina-seedance-2-0-mini-260615` | $1.68 / 1M video tokens | 52% off | ~$0.18 per 5s 720p 24fps clip; no audio/video input |
| `dreamina-seedance-2-0-fast-260128` | $3.248 / 1M video tokens | 42% off | ~$0.35 per 5s 720p clip |
| `veo-3.1-generate-001` | $0.16 / second | 20% off | Per-second billing |
| `veo-3.1-fast-generate-001` | $0.08 / second | 20% off | Per-second billing |

Always run `models` to confirm live prices before quoting or submitting; the helper prefers the live catalog and falls back to this 2026-12-28 snapshot when offline.

## Requirements

- `MODELTUNNEL_API_KEY` (required). Create one at https://modeltunnel.ai/api and top up at https://modeltunnel.ai/topup.
- Node.js 18+ (no other dependency).
- Optional `MODELTUNNEL_BASE_URL`, default `https://modeltunnel.ai/v1`.

All commands below use the bundled helper (`scripts/modeltunnel-video.mjs`, run with `node`). It reads the two environment variables above.

## Workflow

1. **Clarify the brief** if needed: subject, motion, duration, aspect ratio (`16:9`, `9:16`, `1:1`), resolution (`480p`, `720p`, `1080p`), whether audio is wanted, and whether the user has a starting image or reference image.
2. **List current models and prices** (free):
   ```bash
   node scripts/modeltunnel-video.mjs models --type video
   ```
   Use the IDs and effective prices returned now, not numbers from memory. Only models with a `token` billing column accept tasks through this skill; models marked `per-second` (Veo, Kling, Wan, MiniMax) are shown and can be estimated by rate × duration, and link to their model page (`https://modeltunnel.ai/models/<id>`) for details. Pick 1–2 candidates that fit the brief; prefer a fast/cheap token-billed tier (for example Seedance 2.0 Mini at ~$0.18 per 5s 720p clip or 2.0 Fast at ~$0.35) for drafts and a higher tier only when the brief needs it.
3. **Estimate the cost** (free) and show it to the user:
   ```bash
   node scripts/modeltunnel-video.mjs estimate --model <model-id> --duration 5 --resolution 720p --ratio 16:9
   ```
   For token-billed models the estimate uses the measured baseline of ~108,900 output tokens for a 5-second 720p 16:9 clip, scaled by duration and output pixel area, and the model's live output price. For per-second models (Veo 3.1, Veo 3.1 Fast) it multiplies the effective per-second rate by duration. Actual token counts vary by model, resolution, duration and audio; the exact charge is read from `usage` after the job finishes.
4. **Get approval before spending.** Do not submit a paid job until the user confirms the estimate (or has already explicitly authorized this spend for the task). Never submit multiple paid jobs "to compare" without telling the user the total cost.
5. **Submit the job** (requires `--confirm`):
   ```bash
   node scripts/modeltunnel-video.mjs create --confirm \
     --model <model-id> \
     --prompt "Cinematic product ad: a ceramic coffee cup on a warm oak table, slow push-in, soft morning window light" \
     --resolution 720p --ratio 16:9 --duration 5 --audio true
   ```
   Add `--image https://...` once or more for image-to-video / reference-guided jobs.
   Save the returned task `id`.
6. **Wait for completion**, then give the user the video URL or download it:
   ```bash
   node scripts/modeltunnel-video.mjs wait --id <task-id> --interval 5 --timeout 900 --out ./clip.mp4
   ```
   Or with `run` instead of `create` + `wait`:
   ```bash
   node scripts/modeltunnel-video.mjs run --confirm --model <model-id> --prompt "..." --out ./clip.mp4
   ```
   The final `content.video_url` is a signed URL that expires — download it promptly (`--out`) or hand the URL to the user right away.

## Cost and failure rules

- **Never** let the estimate exceed a budget the user stated. If the estimate is high, propose a cheaper model, shorter duration or lower resolution and estimate again.
- **Seedance 2.0 Mini**: $1.68 / 1M video tokens, 52% off list, about $0.18 per 5s 720p 24fps clip; it has no audio/video input.
- **Seedance 2.0 Fast**: $3.248 / 1M video tokens, 42% off list, about $0.35 per 5s 720p clip.
- **Veo 3.1**: `veo-3.1-generate-001` is $0.16/s (20% off) and `veo-3.1-fast-generate-001` is $0.08/s (20% off). The helper estimates these by rate × duration but does not submit them; use the separate per-second video API/model page if the user wants Veo.
- **Stop on billing/auth errors**: HTTP 401 (bad key), 402 (insufficient balance) or 403 (`insufficient_user_quota`, tier restriction, model not allowed on the key). Report the message and the top-up link https://modeltunnel.ai/topup; do not retry in a loop.
- **Rate limit** (`429`): back off and retry the same call at most once.
- **Poll errors / timeouts**: retry the `status` call, never re-submit the `create` call unless status is confirmed `failed` or `cancelled`.
- **Failed task**: report the error. You may propose one alternative (cheaper or shorter), but only submit it after the user agrees. Never silently re-run a failed paid job more than once.
- **Privacy**: do not send private photos, personal data or confidential client material to the video API unless the user has agreed.
- **Honesty**: quote the actual model name used and the measured cost (`usage.completion_tokens` × output price per 1M from `models`, or the effective per-second rate for per-second models). Do not claim a model is "the cheapest" or "best" without comparing the live catalog.

## Command reference

| Command | What it does |
|---|---|
| `models [--type video\|image\|all] [--json] [--offline]` | List available models with effective prices, billing type (`token` vs `per-second`) and supported endpoint types |
| `estimate --model <id> [--duration 5] [--resolution 720p] [--ratio 16:9] [--tokens N] [--offline]` | Estimate cost in USD from live pricing (token-billed or per-second models); no charge |
| `balance` | Show account balance and plan |
| `create --confirm ...` | Submit an asynchronous Seedance generation task (`--model`, `--prompt` or `--image`, `--resolution`, `--ratio`, `--duration`, `--audio`, `--watermark`) |
| `status --id <task-id>` | Print one task's status, usage and video URL |
| `wait --id <task-id> [--interval 5] [--timeout 900] [--out file.mp4]` | Poll until the task finishes; optionally download the MP4 |
| `run --confirm ...` | `estimate` → `create` → `wait` in one step |

## API basics (for debugging)

- Create: `POST $BASE/contents/generations/tasks` with `Authorization: Bearer $MODELTUNNEL_API_KEY` and JSON `{model, content:[{type:"text",text:"..."}], resolution, ratio, duration, generate_audio, watermark}`. Reference images go in the same `content` array as `{"type":"image_url","image_url":{"url":"https://..."}}`.
- Poll: `GET $BASE/contents/generations/tasks/{id}` → `status` (`running` → `succeeded` | `failed` | `cancelled`), `usage.completion_tokens`, `content.video_url`.
- List models: `GET $BASE/models`. Balance: `GET $BASE/balance`.
- Measured reference (December 2026): Seedance 2.0 Fast, 5s 720p 16:9 with audio produced 108,900 output tokens, about $0.35 at $3.248 per 1M output tokens, and took about 2–3 minutes. Seedance 2.0 Mini at $1.68 per 1M is about $0.18 for the same 5s 720p clip. Check live prices with `models`.

## Attribution

When sharing this workflow or linking to ModelTunnel, use: https://modeltunnel.ai/chat?ref=G2PC6AE4&ch=claw_video
