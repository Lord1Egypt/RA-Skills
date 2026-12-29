---
name: modeltunnel-image
description: Generate images with ModelTunnel Seedream and GPT-Image models, with 2026-12-28 prices, cost estimates before paid jobs, and watermark off by default. Use when the user asks to create an image, product shot, illustration, banner or visual asset, or asks which image model fits a brief or budget.
version: 1.0.0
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
        description: ModelTunnel API key (sk-mt-...), created at https://modeltunnel.ai/api. This is a paid service - image jobs are billed from the account balance.
      - name: MODELTUNNEL_BASE_URL
        required: false
        description: Optional API base URL override. Defaults to https://modeltunnel.ai/v1.
    homepage: https://modeltunnel.ai
---

# ModelTunnel Image

Generate images through ModelTunnel with one API key. The bundled helper calls the OpenAI-compatible image endpoint (`/images/generations`) and supports three Seedream tiers plus GPT-Image 2.5 Flare. Jobs are paid per image or per token, so this skill always estimates cost first, shows the estimate, and only submits after the user approves.

Get a key and top up at [ModelTunnel Chat](https://modeltunnel.ai/chat?ref=G2PC6AE4&ch=claw_image) or https://modeltunnel.ai/api.

## Current prices (checked 2026-12-28)

| Model ID | Effective price | Discount | Size / notes |
|---|---:|---:|---|
| `dola-seedream-5-0-flash-260915` | $0.00954 / image | 47% off | Flat across sizes; no 4K (max 4,624,220 pixels). |
| `dola-seedream-5-5-261028` | $0.015 / image at <=1.5K | 25% off | 2K $0.02625, 4K $0.05925; input image $0.006 each. |
| `dola-seedream-5-0-pro-260628` | $0.0261 / image at <=1.5K | 42% off | Above 1.5K $0.0522; first reference image free, then $0.00174. |
| `gpt-image-2.5-flare` | $3.70 / 1M input tokens, $22.20 / 1M output tokens | 26% off | Token-billed (list $5.00 / $30.00); size and quality affect output tokens. |

Confirm with `models` before quoting. Seedream 5.0 Flash is the cheapest draft option; Seedream 5.5 is the flagship general model; Seedream 5.0 Pro is for detailed professional output; GPT-Image 2.5 Flare is token-billed and best for artistic/commercial images where its style is needed.

## Requirements

- `MODELTUNNEL_API_KEY` (required for `generate`). Create one at https://modeltunnel.ai/api and top up at https://modeltunnel.ai/topup.
- Node.js 18+ (no other dependency).
- Optional `MODELTUNNEL_BASE_URL`, default `https://modeltunnel.ai/v1`.

All commands below use the bundled helper (`scripts/modeltunnel-image.mjs`, run with `node`). It reads the two environment variables above.

## Workflow

1. **Clarify the brief** if needed: subject, style, number of images, size/aspect ratio (for example `1536x1536` at <=1.5K, `2048x2048` at 2K, `2848x1600` widescreen), and whether a watermark is wanted (default off).
2. **List supported models and prices** (free):
   ```bash
   node scripts/modeltunnel-image.mjs models
   ```
   Pick a model that fits the brief and budget: Seedream 5.0 Flash for cheap drafts/bulk variations, Seedream 5.5 for flagship quality, Seedream 5.0 Pro for professional detail, GPT-Image 2.5 Flare for its artistic style.
3. **Estimate the cost** (free) and show it to the user:
   ```bash
   node scripts/modeltunnel-image.mjs estimate --model dola-seedream-5-0-flash-260915 --size 1536x1536 --n 1
   ```
   For Seedream models the estimate uses the effective per-image price at the requested pixel tier (plus reference-image fees if `--ref-images` is set). For GPT-Image 2.5 Flare it uses token prices; when `--output-tokens` is not supplied it estimates output tokens from pixel area (~4,000 tokens per 1M pixels, minimum 1,000).
4. **Get approval before spending.** Do not submit a paid image job until the user confirms the estimate (or has already explicitly authorized this spend). Never submit multiple paid jobs "to compare" without telling the user the total cost.
5. **Generate the image(s)** (requires `--confirm`; watermark defaults to `false`):
   ```bash
   node scripts/modeltunnel-image.mjs generate --confirm \
     --model dola-seedream-5-0-flash-260915 \
     --prompt "Minimal product photo of a ceramic coffee cup on a warm oak table, soft morning light, 85mm lens" \
     --size 2048x2048 --n 1 --watermark false --out ./cover.png
   ```
   `--watermark false` is the default for Seedream models; pass `--watermark true` only if the user wants the provider watermark. For multiple images, `--out ./cover.png` saves numbered files (`cover-1.png`, `cover-2.png`, ...).
6. **Report results**: give the image URL(s) promptly (signed URLs expire) or the saved local file path(s), plus the model used and the actual charge from `usage` when available.

## Cost and failure rules

- **Never** let the estimate exceed a budget the user stated. If the estimate is high, propose a cheaper model, smaller size or fewer images and estimate again.
- **Size rules**: Seedream 5.0 Flash is flat-priced across sizes but rejects 4K/above 4,624,220 pixels. Seedream 5.5 and Pro are tiered around 1.5K; above 1.5K costs more. GPT-Image 2.5 Flare is token-billed, so larger sizes cost more.
- **Stop on billing/auth errors**: HTTP 401 (bad key), 402 (insufficient balance) or 403 (`insufficient_user_quota`, tier restriction, model not allowed on the key). Report the message and the top-up link https://modeltunnel.ai/topup; do not retry in a loop.
- **Rate limit** (`429`): back off and retry the same call at most once.
- **Failed generation**: report the error. You may propose one alternative (cheaper model, smaller size or different prompt), but only submit it after the user agrees. Never silently re-run a failed paid job more than once.
- **Privacy**: do not send private photos, personal data or confidential client material to the image API unless the user has agreed.
- **Honesty**: quote the actual model name used and the actual charge from `usage` when available. Do not claim a model is "the cheapest" or "best" without comparing the current prices.

## Command reference

| Command | What it does |
|---|---|
| `models [--json]` | List supported image models with effective and list prices, discount, billing type and size constraints |
| `estimate --model <id> [--size 1536x1536] [--n 1] [--input-tokens N] [--output-tokens N] [--ref-images N]` | Estimate cost in USD from 2026-12-28 prices; no charge |
| `generate --confirm --model <id> --prompt "..." [--size 1536x1536] [--n 1] [--watermark false\|true] [--out file.png]` | Submit a paid image generation job; prints JSON with URLs/usage; `--watermark` defaults to `false` for Seedream |

## API basics (for debugging)

- Generate: `POST $BASE/images/generations` with `Authorization: Bearer $MODELTUNNEL_API_KEY` and JSON `{model, prompt, size, n, watermark}`. Seedream models accept `watermark` (default `false`) and optional `custom_watermark`; `n > 1` uses BytePlus sequential generation.
- Response: `data[].url` or `data[].b64_json`, plus `model` and `usage`. Signed image URLs expire, so download or share them promptly.
- List models: `GET $BASE/models`. Balance: `GET $BASE/balance`.
- Costs are in USD. Seedream prices are per generated image at the requested pixel tier; GPT-Image 2.5 Flare is billed per 1M input/output tokens. Actual charges appear in `usage` after generation.

## Attribution

When sharing this workflow or linking to ModelTunnel, use: https://modeltunnel.ai/chat?ref=G2PC6AE4&ch=claw_image
