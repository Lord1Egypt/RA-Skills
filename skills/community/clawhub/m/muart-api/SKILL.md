---
name: muart-api
description: Use for Muart API creative media generation — images, videos, speech, and music — or integrating media generation into apps. Inspect model parameters and price, submit with Idempotency-Key, poll to completion, and save private outputs locally.
---

# Muart API

One key and one non-expiring credit balance for 20+ curated image, video, and audio models. Failed tasks refund automatically and cost $0. Three steps:

1. **Inspect** the model (`models_list` / `GET /v1/models` or `<model>.md`) → read supported `mode`, parameters, and millicredit price.
2. **Generate** (`generation_create` with `idempotency_key` or `POST /v1/generations` with `Idempotency-Key`) → receive a `task.id`.
3. **Deliver** (`task_get` / `GET /v1/tasks/{id}` → `GET /v1/assets/{id}?download=1`) → save finished files into the project, never a bare task ID.

## Start here

| You have | Use |
| --- | --- |
| MCP tools (`models_list`, `prices_get`, `credits_get`, `generation_create`, `task_get`) | Call the MCP tools directly (https://muart.ai/mcp). |
| A shell or HTTP tool (`curl`, `fetch`) | REST at `https://muart.ai/v1`, starting with the zero-cost check below. |
| First-time setup (`set up ...`) or neither configured | Open <https://muart.ai/skill-refs/setup.md> and follow it once. |

```sh
curl -sS "https://muart.ai/v1/credits" -H "Authorization: Bearer $MUART_API_KEY"
```

Every `/v1/*` call requires `Authorization: Bearer <key>`. Configure `MUART_API_KEY` privately in the host’s secret store, shell environment, or gitignored `.env.local`. **Never request a key in chat, print it, pass it inline as a command argument, or put it in a URL, committed file, or tool input.** Disable shell tracing (`set +x`) around secrets. Get a key: <https://muart.ai/keys>.

## Rules that always apply

- **Authorize spend explicitly**: `POST /v1/generations` reserves credits (`1,000` millicredits = `1` credit). The user’s explicit generation request authorizes that task; **never start a paid generation during setup verification**.
- **Flat JSON + `Idempotency-Key`**: Send top-level fields (`model`, `mode`, `prompt`, `asset_ids`, plus model parameters) — never `{ "input": ... }` or `provider` — and always send an 8–128 char ASCII `Idempotency-Key`. Reuse the exact key when retrying a timeout.
- **Upload local reference files first**: Never pass external URLs in generation payloads. Upload local files to `POST /v1/assets` (multipart `file` for PNG/JPEG/WebP; raw binary body for MP4/MOV/MP3/WAV/M4A/FLAC) and pass returned IDs in `"asset_ids"`.
- **Same-key ownership & private outputs**: A key reads only the tasks and result assets it created. Download finished files via `GET /v1/assets/{id}?download=1` into the user’s project (`public/media/` or `assets/`); never embed `/v1/assets/...` directly in frontend HTML.
- **HappyWan official prompt & control rules (`happywan`)**: Supports `duration: 2–45` or `-1` (requires an uploaded ref video or audio track; used for video edit, audio-driven & 3D white-box rerenders), `aspect_ratio` (`16:9`/`4:3`/`1:1`/`3:4`/`9:16`/`21:9`/`adaptive`), `audio`, `return_last_frame`, up to 25,000-char prompts, 0–50 images (8:1 long sheets), 0–10 videos/audio (<=45s each). Write 4-part prompts (Overview → `@Image/@Video/@Audio` keep/ignore → Global + `no subtitles` → Timeline) with `「dialogue」`, `{SFX}`, `「<tone>」`, and `"on-screen text"`.

## Featured models

| Model ID | Type | Modes | Price | Spec |
| --- | --- | --- | --- | --- |
| `gpt-image-2` | image | `text-to-image`, `image-to-image` | from 4.149 credits / image ($0.0395 to $0.0415) | [gpt-image-2.md](https://muart.ai/models/gpt-image-2.md) |
| `nano-banana-3` | image | `text-to-image`, `image-to-image` | from 5.532 credits / image ($0.0527 to $0.0553) | [nano-banana-3.md](https://muart.ai/models/nano-banana-3.md) |
| `nano-banana-pro` | image | `text-to-image`, `image-to-image` | from 12.447 credits / image ($0.1185 to $0.1245) | [nano-banana-pro.md](https://muart.ai/models/nano-banana-pro.md) |
| `happywan` | video | `text-to-video`, `image-to-video`, `reference-to-video`, `video-to-video` | from 4.5 credits / second ($0.0429 to $0.045) | [happywan.md](https://muart.ai/models/happywan.md) |
| `veo-3.1-fast` | video | `text-to-video`, `image-to-video` | from 41.49 credits / 8-second clip ($0.3951 to $0.4149) | [veo-3-1-fast.md](https://muart.ai/models/veo-3-1-fast.md) |
| `seedance-2` | video | `text-to-video`, `image-to-video` | from 9.128 credits / second ($0.0869 to $0.0913) | [seedance-2.md](https://muart.ai/models/seedance-2.md) |

## Read only the page you need

Each page is short and stands alone. Open one when its row applies.

| When | Page |
| --- | --- |
| Connecting a host once (`set up ...`), installing SKILL.md locally, configuring MCP or REST, or verifying a key. | <https://muart.ai/skill-refs/setup.md> |
| Uploading local images/video/audio, submitting with `Idempotency-Key`, polling tasks, running parallel batches, or downloading outputs. | <https://muart.ai/skill-refs/run.md> |
| Handling any 4xx/5xx error, `429 account_limit` or `rate_limited`, `409`, `503`, timeouts, or task failures. | <https://muart.ai/skill-refs/errors.md> |
| Checking balances, reading millicredit quotes, pinning `price_version`, or reporting what a completed task cost. | <https://muart.ai/skill-refs/billing.md> |
| Building or redesigning a website, SaaS landing page, portfolio, or marketing page that needs real custom visuals instead of placeholders. | <https://muart.ai/skill-refs/recipes/landing-page-media.md> |
| Producing product demos, social reels, trailers, or multi-scene explainers with consistent characters, lighting, and framing. | <https://muart.ai/skill-refs/recipes/video-storyboard-pipeline.md> |
| Turning a raw product shot, UI mockup, or brand asset into e-commerce gallery images and social ad creatives. | <https://muart.ai/skill-refs/recipes/product-photo-studio.md> |
| Running an end-to-end keyframe-locked 15–45s video pipeline from Claude Code, Cursor, or Codex over Remote MCP. | <https://muart.ai/skill-refs/recipes/nano-banana-3-happywan-mcp.md> |
| Shipping AI image, video, or audio generation inside a Next.js, Node.js, Python, or Cloudflare Workers application. | <https://muart.ai/skill-refs/recipes/app-backend-integration.md> |

Catalogue & full model specs: <https://muart.ai/llms.txt> · All model Markdown combined: <https://muart.ai/llms-full.txt> · Docs: <https://muart.ai/docs/getting-started>.
