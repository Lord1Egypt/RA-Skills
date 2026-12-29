# Phosor AI API Reference

**Privacy before submitting.** Phosor is an external service. Direct calls send the selected prompt, messages, photos, voice, video, reference URLs or training files to https://phosor.ai for processing. With New API, the selected relay also receives the request. Check each service's privacy and retention terms first. Use only material the user has permission to share, including permission from people depicted or recorded. Never send an entire conversation, unrelated files, private links or credentials as input. If the recipient, scope, consent or cost is unclear, ask before uploading or submitting. For advice or examples, keep data local and do not run a paid request.

For the MiniMax H3 official video format, see [H3 v2](#minimax-h3-v2). Use the v2 Bearer header and task ID throughout that workflow.

Prices and examples use 1000 credits = 1 USD. MiniMax H3 billing returns credits in this unit directly; do not convert them again. For pricing configuration and other model families, follow their endpoint-specific amount contract rather than applying H3 billing assumptions. Historical charges retain their original economic value.

## Contents

- [Endpoints](#endpoints)
- [Video Inference Submit Parameters](#video-inference-submit-parameters)
- [S2V Inference Submit Parameters](#s2v-inference-submit-parameters)
- [Animate Inference Submit Parameters](#animate-inference-submit-parameters)
- [Image Inference Submit Parameters](#image-inference-submit-parameters)
- [Supported Video Resolutions](#supported-video-resolutions)
- [Supported S2V / Animate Resolutions](#supported-s2v--animate-resolutions)
- [Supported Image Resolutions](#supported-image-resolutions)
- [Pricing](#pricing)
- [Concurrency Limits](#concurrency-limits)
- [Limits & Quotas](#limits--quotas)
- [Response Formats](#response-formats)
- [Chat Completions (LLM)](#chat-completions-llm)
- [MiniMax H3 prompt and dialogue preparation](#minimax-h3-prompt-and-dialogue-preparation)
- [MiniMax H3 Image pricing](#minimax-h3-image-pricing)

Base URL: `https://phosor.ai`

All endpoints require `X-API-Key` header unless noted otherwise.

## Endpoints

### Models

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/v1/models` | None | List available models |

### Inference

MiniMax H3 / H3 Turbo video and H3 Image task queries expose top-level `usage` and `billing`. Other models retain their existing contracts. New video usage reports the billed whole seconds for input, output and their sum, plus input image count. Earlier requests keep their original usage. Supplied reference audio adds input_audio_seconds. Image usage uses generated_images. Usage is null before success; unknown measured values are null, and missing audio input omits its field. Billing contains items (item, quantity, unit, unit_price, amount), currency, subtotal (saved submission price), refunded_amount, and total (actual net charge), alongside existing credit fields. H3 billing always uses 1000 credits/USD with two-decimal exact credit strings and no internal credit-version field. Input quantities use the line unit: images, video seconds or audio input files. Reference audio retains its per-input pricing unit, with price zero currently; measured audio seconds belong to usage. See https://phosor.ai/docs/api/model-api#field-dictionary for all field definitions. The signed USD rounding_adjustment reconciles the saved subtotal with the actual ledger charge: subtotal + rounding_adjustment - refunded_amount = total when all evidence is available. Billing is a Phosor extension. Do not synthesize Tokens or reprice historical requests. Query only requests owned by the API key's account.

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/inference/submit` | Submit video or image generation job |
| GET | `/api/v1/inference/status/{request_id}` | Get job status + progress |
| GET | `/api/v1/inference/result/{request_id}` | Get completed result (video or image URL) |
| GET | `/api/v1/inference/details/{request_id}` | Get task parameters and recorded output dimensions |
| GET | `/api/v1/inference/history` | Get user's job history |

### Chat (LLM)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/chat/completions` | OpenAI-compatible chat completions for `qwen4-35b-a3b` (alias `/v1/chat/completions`). Synchronous or SSE streaming — no `request_id` polling |

### Storage — Image / Audio

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/storage/image/upload` | Multipart image or audio upload (images: jpg/png/webp; audio for S2V: mp3/wav/flac/aac/ogg/m4a) |
| POST | `/api/v1/storage/image/import` | Import from public URL |

### Storage — LoRA

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/storage/lora/upload` | Upload two .safetensors files (video LoRA: high_noise + low_noise) |
| POST | `/api/v1/storage/lora/import` | Import from HTTPS URLs (video: two files, image: single file) |

### LoRA Management

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/loras` | List LoRA models |
| GET | `/api/v1/loras/{lora_id}` | Get single LoRA details |
| GET | `/api/v1/loras/{lora_id}/status` | Get processing status |
| POST | `/api/v1/loras/{lora_id}/save` | Activate a LoRA (extend expiry to 7 days) |
| DELETE | `/api/v1/loras/{lora_id}` | Soft delete |

### Image Studio (product & model photography — separate product surface)

All paths below are relative to `/api/v1/image-studio` (e.g. the full path for `/product/suite` is `/api/v1/image-studio/product/suite`). **Every path requires `X-API-Key`, including `GET /pricing`** — there is no unauthenticated Image Studio endpoint.

All generation/analyze endpoints are async: POST returns `{"request_id": "...", "status": "pending"}` immediately; poll `GET /jobs/{request_id}` until `status` is `"done"`, `"error"` or `"cancelled"`.

> Use the returned `request_id` with the Image Studio status endpoint. Image Studio IDs and inference IDs belong to separate namespaces.

| Method | Path | Description |
|--------|------|-------------|
| POST | `/agent/analyze` | AI-analyze an image for the Agent-image workflow (freemium) |
| POST | `/product/analyze` | AI-analyze a product image ahead of `product/suite` (freemium) |
| POST | `/model/analyze` | AI-analyze a garment image ahead of `model/clothing-suite` (freemium) |
| POST | `/product/reference/analyze` | Analyze a reference product page/image for style-matching (free) |
| POST | `/product/suite` | Generate a product image suite (multiple layout types) |
| POST | `/product/scene-compose` | Composite a product into a reference scene |
| POST | `/product/scene-variation` | Generate scene/background variations of a product photo |
| POST | `/product/remove-bg` | Remove background (transparent) |
| POST | `/product/replace` | Replace/refresh the product in an existing scene composite |
| POST | `/product/inpaint` | Masked region fill |
| POST | `/product/erase` | Masked region removal |
| POST | `/product/handheld` | Generate a hand-holding-product shot |
| POST | `/product/translate` | Translate on-image text to other language(s) |
| POST | `/product/outpaint` | Expand canvas beyond original image bounds |
| POST | `/product/recolor` | Recolor product or region |
| POST | `/product/enhance` | AI enhancement/upgrade pass |
| POST | `/product/upscale` | Upscale to 1024×1024 |
| POST | `/model/clothing-suite` | Generate a full garment/model image suite (model shots, selling points, size chart, A+ modules) |
| POST | `/model/real-model-swap` | Swap in a real human model wearing the garment |
| POST | `/model/mannequin-swap` | Swap in a mannequin wearing the garment |
| POST | `/model/model-scene-swap` | Swap the scene/background behind an existing model photo |
| POST | `/model/ai-outfit` | Dress a described model in the garment |
| POST | `/model/ai-wearable` | Generate a model wearing/using an accessory |
| POST | `/model/pose-variation` | Generate pose variations from a source model photo |
| GET | `/jobs/{request_id}` | Poll job status/result (Image Studio's own async namespace) |
| GET | `/pricing` | Live pricing: `per_image_credits`, `per_analyze_credits`, `analyze_daily_free_quota` |
| GET | `/my-works` | List past Image Studio generations (paginated) |
| GET | `/my-works/{request_id}` | One past generation with its inputs and outputs |
| GET | `/my-works/{request_id}/download` | Download the generated images (single file or archive) |
| DELETE | `/my-works/{request_id}` | Soft-delete a past generation |
| POST | `/jobs/{request_id}/cancel` | Cancel a running generation. See "Cancelling" below |
| POST | `/tasks/{task_id}/review` | Submit a per-image review (thumbs) for a finished task |
| GET | `/tasks/{task_id}/review` | Read the review already submitted for a task |
| POST | `/feedback` | Send feedback about a generation |

#### Common parameters

| Parameter | Applies to | Notes |
|-----------|-----------|-------|
| `image_url` | analyze + most edit endpoints | S3 key or URL of the source image; some endpoints alias this as `product_image_url` |
| `model` | all generation endpoints | Optional. Accepted values: `openai:gpt-image-2` and `phosor:phosor-model-api` (Phosor's image model). Analyze endpoints do not take this parameter |
| `aspect_ratio` | most generation endpoints | One of `1:1`, `3:4`, `4:3`, `9:16`, `16:9` (default varies per endpoint, e.g. `3:4` for clothing-suite, `1:1` for most product tools) |
| `count` | most single-image-in-single-image-out endpoints | How many output images to generate, typically clamped 1–20 (varies per endpoint) |
| `prompt` | analyze + most edit endpoints | Free-text hint appended to the service template — not a full prompt replacement |
| `same_style_reference` | `product/suite`, `model/clothing-suite` | Object from a prior `product/reference/analyze` call, used to match layout/style to a reference image |
| `model_attrs` | model-photography endpoints (`real-model-swap`, `mannequin-swap`, `ai-outfit`, `ai-wearable`) | `{gender, age_group, ethnicity, skin_tone, hair_color}` — **required for accurate results**, not reliably inferred from the source image alone |

#### `POST /product/suite` body

| Field | Required | Notes |
|-------|----------|-------|
| `product_image_url` | Yes | (or `image_url`) |
| `layout_types` | No | list[str] of layout type ids |
| `count_per_type` | No | int, default 1 |
| `custom_suggestions` | No | list |
| `product_info` | No | free-text product description/facts (authoritative over what the AI guesses from the image) |
| `same_style_reference` | No | dict from `product/reference/analyze` |
| `brand_config` | No | dict — brand color/font/platform/tone settings |
| `aspect_ratio` | No | `1:1`\|`3:4`\|`4:3`\|`9:16`\|`16:9` |
| `gen_language` | No | language for any on-image text |
| `model` | No | see Common parameters |

Billed count = `len(layout_types) * count_per_type + len(custom_suggestions)` (min 1).

#### `POST /model/clothing-suite` body

| Field | Required | Notes |
|-------|----------|-------|
| `clothing_image_urls` | Yes | list[str], up to 5 used for generation |
| `main_image_types` | No | dict of `{model_shot\|grass_shot\|selling_point\|size_chart: count}` |
| `aplus_types` | No | dict of `{standard_aplus\|mobile_aplus\|basic_aplus\|custom_ratio: count}` |
| `product_info` | No | free-text |
| `brand_config` | No | dict |
| `same_style_reference` | No | dict |
| `aspect_ratio` | No | default `3:4` |
| `gen_language` | No | |
| `model` | No | |

Billed count = sum of all `main_image_types`/`aplus_types` counts (min 1). At least one image type must be selected, or a 400 is returned. Job result includes `grouped_images: [{label, url}]` with a display label per image type (model photo, lifestyle, selling point, size chart, premium A+, mobile A+, standard A+, custom ratio; labels are returned in Chinese), plus `failed_labels` for any type that failed to generate (partial success is normal, not an error state).

#### `GET /jobs/{request_id}` response shape

- `status: "pending"` — includes `partial_images: [{url, label}]` for images completed so far (useful for progressive UIs).
- `status: "done"` — includes `result` (shape varies by feature; generation results always have `images`, `expected_count`, `success_count`; `clothing-suite` also has `grouped_images`/`failed_labels`; analyze results include the AI's structured findings plus `remaining_free_quota`, `daily_free_quota`, `is_free`).
- `status: "error"` — includes a user-facing `error` string (never a raw provider error).

## Video Inference Submit Parameters

| Parameter | Type | Required | Default | Range |
|-----------|------|----------|---------|-------|
| `prompt` | string | Yes | — | Model-specific input and processing limits apply |
| `model` | string | No | `wan/v2.2-a14b/text-to-video` | See supported models |
| `width` | int | No | 854 | See video resolutions |
| `height` | int | No | 480 | See video resolutions |
| `num_frames` | int | No | 81 | Auto-aligned to 1+4k |
| `frames_per_second` | int | No | 16 | 4–60 |
| `num_inference_steps` | int | No | Model-dependent | Consult the selected model contract |
| `guidance_scale` | float | No | Model-dependent | Consult the selected model contract |
| `seed` | int | No | random | — |
| `negative_prompt` | string | No | "" | Not supported by `minimax/h3/*` models; omit this field |
| `image_url` | string | No | — | S3 key from upload-image (required for I2V) |
| `lora_id` | string | No | — | Single LoRA |
| `lora_scale` | float | No | 1.0 | 0.0–1.0 |
| `loras` | array | No | — | Multiple LoRAs: `[{"lora_id":"...","lora_scale":1.0}]` |

## S2V Inference Submit Parameters

Uses the same `/api/v1/inference/submit` endpoint. Set `model` to `wan/v2.2-a14b/speech-to-video`.

| Parameter | Type | Required | Default | Range |
|-----------|------|----------|---------|-------|
| `prompt` | string | Yes | — | Model-specific input and processing limits apply |
| `model` | string | Yes | — | `wan/v2.2-a14b/speech-to-video` |
| `image_url` | string | Yes | — | S3 key from upload-image (reference face image) |
| `audio_url` | string | Yes | — | S3 key from `/api/v1/storage/image/upload` (accepts mp3, wav, flac, aac, ogg, m4a) |
| `width` | int | No | 854 | See S2V/Animate resolutions |
| `height` | int | No | 480 | See S2V/Animate resolutions |
| `num_frames` | int | No | 81 | Auto-aligned to 1+4k |
| `frames_per_second` | int | No | 16 | 4–60 |
| `num_inference_steps` | int | No | Model-dependent | Consult the selected model contract |
| `guidance_scale` | float | No | Model-dependent | Consult the selected model contract |
| `seed` | int | No | random | — |
| `negative_prompt` | string | No | "" | — |

## Animate Inference Submit Parameters

Uses the same `/api/v1/inference/submit` endpoint. Set `model` to `wan/v2.2-a14b/animate`.

| Parameter | Type | Required | Default | Range |
|-----------|------|----------|---------|-------|
| `prompt` | string | Yes | — | Model-specific input and processing limits apply |
| `model` | string | Yes | — | `wan/v2.2-a14b/animate` |
| `image_url` | string | Yes | — | S3 key from upload-image (reference character image) |
| `video_url` | string | Yes | — | URL to motion/pose reference video |
| `width` | int | No | 854 | See S2V/Animate resolutions |
| `height` | int | No | 480 | See S2V/Animate resolutions |
| `num_frames` | int | No | 81 | Auto-aligned to 1+4k |
| `frames_per_second` | int | No | 16 | 4–60 |
| `num_inference_steps` | int | No | Model-dependent | Consult the selected model contract |
| `guidance_scale` | float | No | Model-dependent | Consult the selected model contract |
| `seed` | int | No | random | — |
| `negative_prompt` | string | No | "" | — |

## Image Inference Submit Parameters

Uses the same `/api/v1/inference/submit` endpoint. Set `model` to an image model ID.

| Parameter | Type | Required | Default | Range |
|-----------|------|----------|---------|-------|
| `prompt` | string | Yes | — | Model-specific input and processing limits apply |
| `model` | string | Yes | — | Must be an image model ID (see below) |
| `width` | int | No | 1024 | See image resolutions |
| `height` | int | No | 1024 | See image resolutions |
| `num_images` | int | No | 1 | 1–4 |
| `num_inference_steps` | int | No | varies | 1–8 (z-image turbo), 1–40 (qwen-image) |
| `guidance_scale` | float | No | varies | 1.0–20.0 |
| `seed` | int | No | random | — |
| `negative_prompt` | string | No | "" | — |
| `image_url` | string | No | — | S3 key from upload-image (required for I2I) |
| `strength` | float | No | — | 0.0–1.0 (I2I only: transformation strength) |
| `output_format` | string | No | "png" | "png" or "jpeg" |
| `lora_id` | string | No | — | Single LoRA |
| `lora_scale` | float | No | 1.0 | 0.0–1.0 |
| `loras` | array | No | — | Multiple LoRAs: `[{"lora_id":"...","lora_scale":1.0}]` |

### Wan Video Model IDs

| Model ID | Description |
|----------|-------------|
| `wan/v2.2-a14b/text-to-video` | Wan 2.2 T2V 14B — standard quality (`num_inference_steps`, `guidance_scale` apply) |
| `wan/v2.2-a14b/text-to-video/turbo` | Wan 2.2 T2V turbo — service-selected settings, ~3x cheaper per frame |
| `wan/v2.2-a14b/image-to-video` | Wan 2.2 I2V 14B — standard quality |
| `wan/v2.2-a14b/image-to-video/turbo` | Wan 2.2 I2V turbo |

> Turbo variants ignore `num_inference_steps` / `guidance_scale`. Standard mode caps
> 1080p at 81 frames; turbo allows 153.

### LTX-Video Model IDs

| Model ID | Type | Required inputs |
|----------|------|-----------------|
| `ltx-video/v2.3/image-audio-to-video` | Image(+Audio)-to-Video | `prompt`, `image_url`; `audio_url` optional |

Frame-based. `resolution_tier` + `aspect_ratio` (`480p`/`720p`/`1080p` × `16:9`/`9:16`/`1:1`)
or explicit `width`/`height` from: 854×480, 1280×720, 1920×1080, 480×854, 720×1280, 1080×1920,
480×480, 720×720, 1080×1080. Default 1280×720, fps 24, duration 5s
(`num_frames` = `duration × fps + 1`). Max frames: 480p 481, 720p 241, 1080p 121 —
**not** subject to the Wan `1+4k` alignment.

Pricing reference checked 2026-11-04: 480p USD 0.0008/frame; 720p USD 0.0012/frame.
Use supported size presets only. Confirm current prices before quoting 1080p. A 121-frame 720p request estimates USD 0.1452.

### MiniMax H3 Model IDs

Duration-based (ignores `num_frames` / `frames_per_second`; output is fixed 24fps).

| Model ID | Type | Required inputs |
|----------|------|-----------------|
| `minimax/h3/text-to-video` | Text-to-Video | `prompt`
| `minimax/h3/text-to-video/turbo` | Text-to-Video Turbo | `prompt` |
| `minimax/h3/image-to-video` | Image-to-Video | `prompt`, `image_url`
| `minimax/h3/image-to-video/turbo` | Image-to-Video Turbo | `prompt`, `image_url` (optional `end_image_url`) |
| `minimax/h3/reference-to-video` | Reference-to-Video | `prompt`, plus at least one of `reference_image_urls` / `reference_video_urls` |
| `minimax/h3/reference-to-video/turbo` | Reference-to-Video Turbo | `prompt`, plus at least one of `reference_image_urls` / `reference_video_urls` |

| Parameter | Default | Allowed values |
|-----------|---------|----------------|
| `resolution_tier` | `480p` | H3 video: `480p`, `768p` and `2k` when published for the selected mode. Check [live rates](https://phosor.ai/api/v1/pricing/config). |
| `aspect_ratio` | `16:9` | `16:9`, `4:3`, `1:1`, `3:4`, `9:16` |
| `duration` | `5` | 4–15 seconds |
| `reference_audio_urls` | — | array; Ref2VA only |
| `reference_image_labels` | — | array, same order as `reference_image_urls`; what each picture shows (e.g. `["Shen Yu - character", "A Man - character", "coop - scene"]`) |
| `reference_video_labels` | — | array, same order as `reference_video_urls` |
| `reference_audio_labels` | — | array, same order as `reference_audio_urls` |
| `use_ref_video_audio` | `false` | also use each reference video's own soundtrack |

Frame sizes: 480p → 832×480 (16:9), 640×480 (4:3), 480×480 (1:1), 480×640 (3:4), 480×832 (9:16).
768p → 1344×768, 1024×768, 768×768, 768×1024, 768×1344.
2K → 2560×1440, 1920×1440, 1440×1440, 1440×1920, 1440×2560 in the same aspect ratio order.

For H3 2K, task details give `sampling_width` and `sampling_height` for generation and `expected_output_size` for delivery. Read `output_size` for the measured MP4 dimensions once available. Size arrays use `[width, height]`. A null or missing `output_size` means there is no recorded measurement for the task.

```bash
python3 scripts/phosor_client.py submit "Gentle ocean waves at sunrise" \
  --model minimax/h3/text-to-video --resolution-tier 2k --aspect 16:9 --duration 4
```

**Naming your references.** Uploaded files are stored under generated ids, so a prompt
that says "Shen Yu reaches into the coop" cannot be matched to a picture by name on its own.
Pass `reference_image_labels` alongside `reference_image_urls` (same order) and the platform
binds each name in your prompt to the right picture while building the model prompt.
With reference labels, write names naturally. Without labels, positional picture references can identify the assets.

**Ref2VA reference caps** — differ per tier and per variant, and the image cap is
higher when sending images only:

`minimax/h3/reference-to-video`

| Limit | 480p | 768p and 2K |
|-------|------|------|
| Reference images (with videos/audio) | 5 | 5 |
| Reference images (images only) | 9 | 9 |
| Reference videos | 3 | 3 |
| Reference audios | 3 | 3 |

Total reference video length 15.1s (all videos combined), reference video FPS ≤ 24,
reference audio ≤ 10s each, reference image longest edge ≤ 2048px, aspect ratio ≤ 4.0.

### Audio Model IDs

| Model ID | Description |
|----------|-------------|
| `qwen3-tts/text-to-speech/1.7b` | Qwen3-TTS CustomVoice — takes `text` (≤500 chars), not `prompt` |

Parameters: `text` (required), `speaker` (default `Sohee`), `language` (default `Chinese`),
`seed`, `temperature` (0.0–2.0, default 0.9), `top_p` (default 1.0), `top_k` (1–200, default 50),
`repetition_penalty` (1.0–2.0, default 1.05).

### S2V / Animate Model IDs

| Model ID | Description |
|----------|-------------|
| `wan/v2.2-a14b/speech-to-video` | Wan 2.2 Speech-to-Video 14B (lip-sync from audio + face image) |
| `wan/v2.2-a14b/animate` | Wan 2.2 Animate 14B (motion transfer from video + character image) |

### Image Model IDs

| Model ID | Description |
|----------|-------------|
| `openai/gpt-image-2/text-to-image` | GPT Image 2 Text-to-Image — 5 sizes: **1024×1024**, **1920×1072** / **1072×1920** (1080p), **2560×1440** / **1440×2560** (2K). Always 1 image; ignores `num_inference_steps` / `guidance_scale` / `output_format` |
| `flux2/dev/text-to-image` | FLUX.2-dev Text-to-Image — own resolution whitelist, always 1 image |
| `flux2/dev/image-edit` | FLUX.2-dev Image Edit |
| `qwen-image/v2512/text-to-image` | Qwen Image 2512 Text-to-Image |
| `qwen-image/v2512/text-to-image/lora` | Qwen Image 2512 T2I with LoRA |
| `qwen-image/v2511/image-edit` | Qwen Image Edit 2511 — multi-image reference editing |
| `z-image/turbo/text-to-image` | Z-Image Turbo Text-to-Image |
| `z-image/turbo/text-to-image/lora` | Z-Image Turbo T2I with LoRA |
| `z-image/turbo/image-to-image` | Z-Image Turbo Image-to-Image |
| `z-image/turbo/image-to-image/lora` | Z-Image Turbo I2I with LoRA |

## Supported Video Resolutions

| Preset | Width | Height | Max Frames (turbo) | Max Frames (standard) |
|--------|-------|--------|-------------------|----------------------|
| 480p landscape | 854 | 480 | 161 | 161 |
| 480p portrait | 480 | 854 | 161 | 161 |
| 720p landscape | 1280 | 720 | 161 | 161 |
| 720p portrait | 720 | 1280 | 161 | 161 |
| 1080p landscape | 1920 | 1080 | 153 | 81 |
| 1080p portrait | 1080 | 1920 | 153 | 81 |

Only these exact pairs are accepted. Frame alignment: `valid_frames = 1 + 4*k` where `k >= 1`.

> Standard (non-turbo) model: 1080p max is 81 frames due to generation time constraints.

## Supported S2V / Animate Resolutions

| Preset | Width | Height | Max Frames |
|--------|-------|--------|------------|
| 480p landscape | 854 | 480 | 161 |
| 480p portrait | 480 | 854 | 161 |
| 512p square | 512 | 512 | 161 |
| 720p landscape | 1280 | 720 | 161 |
| 720p portrait | 720 | 1280 | 161 |

Only these exact pairs are accepted. Frame alignment: `valid_frames = 1 + 4*k` where `k >= 1`.

## Supported Image Resolutions

| Preset | Width | Height |
|--------|-------|--------|
| Square small | 512 | 512 |
| Square | 1024 | 1024 |
| Landscape | 1024 | 768 |
| Portrait | 768 | 1024 |
| Wide landscape | 1280 | 768 |
| Tall portrait | 768 | 1280 |

Only these exact pairs are accepted.

## Pricing

> Video/image inference pricing below is a static reference and can drift — verify against support before relying on it for billing-sensitive integrations. Image Studio has its own pricing surface with a live endpoint (`GET /api/v1/image-studio/pricing`) — always prefer that over any static table for Image Studio.

### Video Inference (1000 credits = $1 USD)

| Resolution | Per-Frame (USD) | Per-Frame (Credits) |
|-----------|----------------|-------------------|
| 480p | $0.0009375 | 0.9375 |
| 720p | $0.001875 | 1.875 |
| 1080p | $0.0025 | 2.5 |

LoRA multiplier: 1.2x (applied when any LoRA is specified).

### MiniMax H3 (per output second)

MiniMax H3 charges per output second. Confirm currently effective rates with [GET /api/v1/pricing/config](https://phosor.ai/api/v1/pricing/config).

1000 credits = USD 1. Prices and billing are in USD.

| Model | 480p USD/sec | 768p USD/sec | 480p credits/sec | 768p credits/sec |
|---|---:|---:|---:|---:|
| `text-to-video`, `image-to-video` | $0.0045 | $0.012 | 4.5 | 12 |
| `text-to-video/turbo`, `image-to-video/turbo` | $0.006 | $0.012 | 6 | 12 |
| `reference-to-video` | $0.0045 | $0.012 | 4.5 | 12 |
| `reference-to-video/turbo` | $0.006 | $0.012 | 6 | 12 |

Standard and Turbo 2K output each cost $0.024 per second (24 credits) for T2V, I2V and R2V when available. Turbo 2K charges twice the corresponding Turbo 768p rate for output and reference video.

Reference-to-video adds reference inputs to the output charge:

| Model | Tier | Output USD/sec | Reference images | Reference audio USD/clip | Reference video USD/sec |
|---|---|---:|---|---:|---:|
| `reference-to-video` | 480p | $0.0045 | first 5 free, then $0.0075 each | $0 | $0.0045 |
| `reference-to-video` | 768p | $0.012 | first 5 free, then $0.0075 each | $0 | $0.012 |
| `reference-to-video` | 2K | $0.024 | first 5 free, then $0.0075 each | $0 | $0.024 |
| `reference-to-video/turbo` | 480p | $0.006 | first 5 free, then $0.0025 each | $0 | $0.006 |
| `reference-to-video/turbo` | 768p | $0.012 | first 5 free, then $0.0025 each | $0 | $0.012 |
| `reference-to-video/turbo` | 2K | $0.024 | first 5 free, then $0.0025 each | $0 | $0.024 |

```text
input_billable_seconds = decimal_half_up(sum(actual_reference_video_seconds), 0)
output_billable_seconds = decimal_half_up(requested_output_seconds, 0)
inputs_usd = round(max(image_count - free_image_count, 0) * image_rate
                   + audio_count * audio_rate
                   + input_billable_seconds * reference_video_rate, 6)
total_usd = output_billable_seconds * output_rate + inputs_usd
total_credits = decimal_half_up(total_usd * 1000, 2)
```

For new H3 and H3 Turbo videos, sum the measured reference durations before rounding once. Round the requested output separately. Both use whole seconds with 0.5 rounded up. Reference duration can exceed output duration. Encoded file length does not change the bill. Successful usage reports these same input and output seconds. Reference audio remains free. Final credits use decimal ROUND_HALF_UP to two places.

Turbo 768p example: 5 output seconds + 9 images + 14.75 reference-video seconds (15 billed) + 3 audio clips = USD 0.25.

Existing task charges remain as recorded; current rates do not reprice past tasks.

### S2V Inference (1000 credits = $1 USD)

| Resolution | Per-Frame (USD) | Per-Frame (Credits) |
|-----------|----------------|-------------------|
| 480p | $0.0009375 | 0.9375 |
| 512p | $0.0013125 | 1.3125 |
| 720p | $0.001875 | 1.875 |

### Animate Inference (1000 credits = $1 USD)

| Resolution | Per-Frame (USD) | Per-Frame (Credits) |
|-----------|----------------|-------------------|
| 480p | $0.00125 | 1.25 |
| 512p | $0.00175 | 1.75 |
| 720p | $0.0025 | 2.5 |

### Image Inference (1000 credits = $1 USD)

| Model | Per Image (USD) | Per Image (Credits) |
|-------|----------------|-------------------|
| GPT Image 2 T2I | $0.03 | 30 |
| FLUX.2-dev T2I | $0.006 | 6 |
| FLUX.2-dev Image Edit | $0.012 | 12 |
| qwen-image T2I | $0.015 | 15 |
| qwen-image T2I + LoRA | $0.018 | 18 |
| qwen-image-edit | $0.003 | 3 |
| z-image turbo | $0.0025 | 2.5 |
| z-image turbo + LoRA | $0.003 | 3 |

GPT Image 2 and FLUX.2-dev are fixed at one image per request. For batch-capable models, total cost = per-image price x accepted `num_images` (1-4). LoRA pricing is built into the model-specific rate (no separate multiplier).

### LLM chat (per 1M tokens, 1000 credits = $1 USD)

| Model | Input | Output | Input credits | Output credits |
|-------|-------|--------|---------------|----------------|
| `qwen4-35b-a3b` | $0.03 | $0.18 | 30 | 180 |
| `qwen4-35b-a3b-uncensored` | $0.03 | $0.18 | 30 | 180 |

Reported cache hits (`usage.prompt_tokens_details.cached_tokens`) cost $0.0015 per 1M tokens (1.5 credits) for both models. Other input uses the regular input rate. Thinking tokens count as output. See `usage.credits_charged`. A reservation for estimated input + `max_tokens` is placed when the request starts and settled to actual `usage` when it ends. Each response reports `usage.credits_charged`.

### Audio (1000 credits = $1 USD)

| Item | Cost |
|------|------|
| Qwen3-TTS | $0.00003 per character |
| Minimum charge | $0.003 per request |

### Image Studio Pricing

Image Studio (see below) charges a **flat per-image rate for every generation endpoint**, and a **freemium daily-quota rate for analyze endpoints**. Both numbers are computed live server-side — call `GET /api/v1/image-studio/pricing` (or `phosor_client.py studio-pricing`) to get the current `per_image_credits`, `per_analyze_credits`, and `analyze_daily_free_quota`. Partial success (e.g. 3 of 5 images generated) bills only the successes; the rest is auto-refunded.

## Concurrency Limits

Model API inference jobs run concurrently up to a per-account cap; going over returns `429`.

| Tier | Plan | Concurrent Model API jobs |
|------|------|---------------------------|
| Free | — | 1 |
| 1 | Starter | 2 |
| 2 | Standard | 4 |
| 3 | Pro | 8 |

> Image Studio runs on its own pool and does not consume this quota.

## Limits & Quotas

| Resource | Limit |
|----------|-------|
| Rate limit | 1000 requests / 60 seconds per API key |
| Concurrent jobs | Tier-based: Free=1, Starter=2, Standard=4, Pro=8 |
| Max API keys per user | 10 |
| Max LoRAs per user (total) | 20 |
| LoRA file format | `.safetensors` only (video: two files high_noise + low_noise; image: single file) |
| Max LoRA file size | 2048 MB |
| Uploaded LoRA expiry | 1 day (auto-cleaned) |
| Saved LoRA expiry | 7 days from save (auto-cleaned) |
| Max image file size | 20 MB |
| Max video file size | 50 MB |
| Image formats | JPEG, PNG, WebP |
| Queue timeout | 3000s (auto-refund) |
| Execution timeout | 2400s inference (auto-refund) |

## Response Formats

### Models Response
```json
{"models": [{"model_id": "wan/v2.2-a14b/text-to-video", "description": "Wan 2.2 Text-to-Video 14B", "model_type": "video", "model_mode": "text-to-video", "metadata": {}}]}
```

### Submit Response
```json
{"request_id": "<request_id>", "status": "queued"}
```

### Status Response
```json
{"request_id": "...", "status": "queued|processing|completed|failed", "progress": 0-100}
```

### Result Response (Video)
```json
{"data": {"video": {"url": "..."}, "seed": 12345}, "request_id": "..."}
```

### Result Response (Image)
```json
{"data": {"image": {"url": "..."}, "images": [{"url": "..."}, ...], "seed": 12345}, "request_id": "..."}
```

`data.images` is an array of all generated images. `data.image` is the first image (backward-compatible).

### Error Codes
| Code | Meaning |
|------|---------|
| 400 | Validation error |
| 401 | Invalid API key or email not verified |
| 402 | Insufficient credits |
| 404 | Job not found |
| 429 | Rate limit or concurrency limit exceeded |
| 503 | Temporary unavailability, including maintenance when identified by its error code |

Error diagnostics are English and do not change with the website language or
`Accept-Language`. UI clients and agents may translate their explanation locally.
Preserve HTTP statuses, codes and request identifiers; do not depend on message wording.

During maintenance, new submissions return HTTP 503 with `Retry-After: 600`:

```json
{
  "error": "maintenance",
  "code": "SYSTEM_UPGRADING",
  "message": "The system is being upgraded. Your request was not accepted. Please try again after maintenance ends.",
  "retry_after": 600
}
```

No task is created by this rejection. Wait until maintenance ends before submitting
again; do not automatically resubmit. The public `GET /api/v1/system/status`
returns `{"maintenance":true}` or `{"maintenance":false}` (additional fields may
be present). Retry advice is not an upgrade completion estimate. Ordinary 503
responses without the maintenance marker do not prove an upgrade is in progress.
For HTTP 429, distinguish `capacity`, `quota` and `queue-depth` using
`reject_reason` / `X-Reject-Reason` when provided, and follow `Retry-After`.


## Chat Completions (LLM)

`POST https://phosor.ai/api/v1/chat/completions` — OpenAI Chat Completions format. OpenAI SDKs: `base_url="https://phosor.ai/api/v1"`, `api_key=<Phosor key>`, `model="qwen4-35b-a3b"`.

**Auth:** `X-API-Key: <key>` or `Authorization: Bearer <key>`. The account email must be verified.

**Model:** `qwen4-35b-a3b` (Qwen4-35B-A3B) — official unquantized BF16 weights, text + up to 2 images in, text out; 64K-token context; `max_tokens` 1–8192 (default 1024).

**Accepted fields (anything else → 400 `invalid_request`):**

| Field | Notes |
|-------|-------|
| `model` | required, `qwen4-35b-a3b` |
| `messages` | required; roles `system` / `user` / `assistant` / `tool`; `content` is a string or parts `[{"type":"text","text":...}, {"type":"image_url","image_url":{"url":...}}]` |
| `max_tokens` | 1–8192, default 1024; `max_completion_tokens` is an alias |
| `temperature`, `top_p`, `seed`, `presence_penalty`, `frequency_penalty`, `user` | standard |
| `stop` | string or up to 4 strings |
| `stream`, `stream_options` | SSE when `stream: true`; the final usage chunk is always sent |
| `response_format` | `{"type":"json_object"}` (JSON mode) or `{"type":"text"}` |
| `tools`, `tool_choice` | OpenAI function-tool format |
| `enable_thinking` | Phosor extension, default `false`; reasoning returned in `message.reasoning_content` (stream: `delta.reasoning_content`) |
| `n` | `1` only |

**Images:** at most 2 per request across all messages; `https://` URL or `data:image/(png|jpeg|webp);base64,...`; 4 MB or smaller each.

**Response:** OpenAI `chat.completion`; `id` = `chatcmpl-<request_id>`; `usage` = `{prompt_tokens, completion_tokens, total_tokens, credits_charged}`.

**Streaming:** `data: {chat.completion.chunk}` events, then `data: [DONE]`. The last data chunk before `[DONE]` carries `usage` incl. `credits_charged` (its `choices` may be empty). A stream without `[DONE]` is incomplete.

**Errors** — `{"error": {"message", "type", "code"}}`:

| HTTP | `code` | Action |
|------|--------|--------|
| 400 | `invalid_request` | Fix the body (unknown field, model, images, `max_tokens`, `n`); do not retry unchanged |
| 401 | `invalid_api_key` | Check the key |
| 402 | `insufficient_credits` | Lower `max_tokens` or add credits |
| 403 | `email_not_verified` | Verify the account email |
| 429 | `rate_limited` | 60 requests/min per key exceeded; wait `Retry-After` / back off |
| 429 | `capacity_busy` | Model at capacity (not queued); wait `Retry-After` seconds |
| 503 | `service_unavailable` | Temporarily unavailable, not charged; retry later |

**Rate limit:** 60 chat requests/min per API key. Chat does not use the per-account concurrent job slots of `/api/v1/inference/submit`.

```bash
curl https://phosor.ai/api/v1/chat/completions \
  -H "X-API-Key: $PHOSOR_API_KEY" -H "Content-Type: application/json" \
  -d '{"model":"qwen4-35b-a3b","messages":[{"role":"user","content":"Hello"}],"max_tokens":256}'
```

## MiniMax H3 prompt and dialogue preparation

Read [h3-prompt-guide.md](h3-prompt-guide.md) for reference binding, actual spoken words, silence and enhancement. POST `/api/v1/inference/prompt/enhance` previews text without creating a video job; check `enhanced` and `reason`.

## MiniMax H3 Image pricing

Text-to-image: `minimax/h3/text-to-image`. Fixed price per generated image:

| Resolution tier | USD/image | credits/image |
|---|---:|---:|
| 1K | 0.0175 | 17.5 |
| 1.5K | 0.0180 | 18 |
| 2K | 0.0187 | 18.7 |
| 3K | 0.0338 | 33.8 |
| 4K | 0.0550 | 55 |

1 USD = 1000 credits. Credit amounts use two decimal places; USD rates retain their published precision. Billing uses the supported width/height preset's pixel-area tier; do not infer a tier from the longest edge or invent custom sizes. PNG/JPEG/WebP and aspect ratio do not add a surcharge within a tier. One image per request. Check the target environment's `/api/v1/pricing/config` for effective prices before submission; availability follows that environment's model catalog. Prompt processing runs automatically and is not a configurable API parameter.

## MiniMax H3 v2

H3 v2 API applies only to H3. Direct Phosor requests accept any ASCII letter case for model names. Responses use the names shown here. With the native New API Hailuo plugin v1.0.0-rc.52, use exactly `MiniMax-H3`. Use Phosor directly for Turbo.

Use the MiniMax H3 video format with a Phosor API key and [Phosor pricing](https://phosor.ai/pricing). Only the options below are supported. Start at `https://phosor.ai/v2`. Omit the v1 prefix and send `Authorization: Bearer $PHOSOR_API_KEY` on each API request.

### Submit a video

Run both blocks in one Bash script with curl and jq. The first block submits one billable task. Save its ID.

Standard MiniMax-H3 supports 480P on Phosor and in the official API. For 480P use Phosor directly. With New API rc.52, choose 768P to avoid a 2K estimate for 480P.

Billing uses requested seconds. Encoded duration may differ slightly (a 4 s request can yield 4.46 s). Read seconds and image counts from usage. Token counts are unavailable.

`POST /v2/video_generation`

```bash
set -eo pipefail
: "${PHOSOR_API_KEY:?Set PHOSOR_API_KEY}"
base=https://phosor.ai/v2
auth="Authorization: Bearer $PHOSOR_API_KEY"
task_id=$(curl -fsS --max-time 120 "$base/video_generation" \
  -H "$auth" -H 'Content-Type: application/json' \
  -d '{
    "model": "MiniMax-H3",
    "content": [
      {"type":"text","text":"An orange cube rests on a light gray table. The camera slowly moves closer."}
    ],
    "duration": 4,
    "resolution": "768P",
    "ratio": "1:1"
  }' | jq -er '.task_id')
printf 'task_id=%s\n' "$task_id"
```

`HTTP 200` → `{"task_id":"<uuid>"}`

### Check status and download

Repeat only the GET request if polling times out. Download the temporary URL promptly without the API key. Keep keys and signed URLs private.

`GET /v2/query/video_generation/{task_id}`

```bash
for attempt in {1..720}; do
  result=$(curl -fsS --max-time 30 -H "$auth" \
    "$base/query/video_generation/$task_id")
  case "$(jq -er '.task.status' <<<"$result")" in
    queued|running) sleep 5 ;;
    succeeded)
      url=$(jq -er '.task.content.url' <<<"$result")
      curl -fsS --proto '=https' "$url" -o "$task_id.mp4"
      jq '.task.usage' <<<"$result"
      break ;;
    failed|cancelled) jq '.task.error' <<<"$result" >&2; exit 1 ;;
    *) exit 1 ;;
  esac
  if (( attempt == 720 )); then echo "Timeout: $task_id" >&2; exit 2; fi
done
```

**Success response (selected fields)**

```json
{
  "task": {
    "status": "succeeded",
    "content": {"url": "https://example.com/video.mp4"},
    "usage": {"output_seconds": 4, "input_seconds": 0, "input_image_count": 0, "total_seconds": 4}
  }
}
```

By default, read `task.status`, then `task.content.url` and `task.usage` on success. To read `status`, `content.url` and `usage` at the top level, set `"response_format":"flat"` at submission and adjust the polling code.

### Choose inputs

- `model` → `MiniMax-H3` (Standard) / `MiniMax-H3-Turbo` (Phosor)
- `duration` → 4–15 s (default 5 s)
- `resolution` → `480P`, `768P` (default), `2K` when available for the selected mode
- `ratio` → `16:9`, `9:16`, `4:3`, `3:4`, `1:1`

Use 1–32 items in `content`. Include nonblank text (≤7,000 characters per item, ≤100,000 combined including joining newlines). Text alone defaults to 16:9. To animate an image, append this item and replace the example URL with your own accessible URL.

```json
{"type":"image_url","role":"first_frame","image_url":{"url":"https://example.com/start.jpg"}}
```

Use each of `first_frame` and `last_frame` at most once. The first frame (otherwise the last) determines the shape even with a fixed ratio. For 2K the resulting shape must match a preset. For references, replace the entire `content` array instead. Never mix frames and references.

```json
[
  {"type":"text","text":"The dancer in the photo follows the rhythm of the music."},
  {"type":"image_url","role":"reference_image","image_url":{"url":"https://example.com/dancer.jpg"}},
  {"type":"audio_url","role":"reference_audio","audio_url":{"url":"https://example.com/music.mp3"}}
]
```

Use up to 9 reference images, or 5 with video or audio. Up to 3 videos (`video_url`, role `reference_video`) and 3 audio clips are allowed. Use reachable HTTP(S) or supported base64 data URLs, not `mm_file://`. The JSON body limit is 64 MiB.

Media defaults to `adaptive`. Specify a fixed ratio for reference video or any 2K reference task. Adaptive references without video use 16:9 at 480P and 768P.

Unsupported video options include `21:9`, `720P`, Max, `generate_audio:false`, `callback_url`, `aigc_watermark:true`, standalone prompt enhancement and video regeneration.

### Manage tasks and handle errors

- `GET /v2/query/video_generation?page_num=1&page_size=20&filter.status=succeeded` — Last 7 days. The response contains `items` and `total`. Page size 1–100. Also filter by `filter.model`, `filter.task_type=generation` or repeated `filter.task_ids` (up to 100).
- `DELETE /v2/video_generation/{task_id}` — Cancels a queued task or removes a succeeded or failed record without refunding it. Running tasks cannot be cancelled.

For HTTP errors read `error.message`. Keep `request_id` for support. Only `task_id` identifies a video. Check credentials for 401 and inputs for 400/422. If submission is uncertain, check the list before retrying to avoid duplicate charges.

### Phosor extensions

**MiniMax-H3-Turbo**

Use the video example above with `MiniMax-H3-Turbo` for text, frame or reference inputs. Choose `480P`, `768P`, or `2K` when the mode's 2K rate is listed in the [live pricing API](https://phosor.ai/api/v1/pricing/config). For 2K R2V, specify a fixed ratio and check the separate reference video rate.

## H3 Image v1

Read the Phosor bill in `task.billing` alongside `task.usage`. Flat responses use `billing`. List entries use `items[i].billing`. JSON responses and final SSE events include Phosor `billing`. For batches, match `billing.images[i].request_id` to each native job. Check `billing.credits_exact` for net credits and `billing.refunded_credits_exact` for refunds. Missing amounts are unknown. The batch ID is not a native job ID. Use `billing.images[i].billing` for each charge. Generation usage follows native Phosor v1. Images report successful image count. Videos report seconds and reference image count, with audio seconds when supplied. Read charges from `billing`. For example, 10 successful 1K images at 17.50 credits each give `billing.credits_exact = "175.00"` and `usage.generated_images = 10`. Use the actual ledger for partial batches.

Choose one route per generation. Phosor v1 submits one asynchronous job per image. `POST /api/v1/inference/submit` · `minimax/h3/text-to-image`

H3-compatible v1 · `MiniMax-H3-Image` · `n=1–10`

The default is one image. A batch may run in groups. Failed submissions are refunded individually. Check every item before retrying.

`usage.generated_images` · `data[i].url` / `data[i].error`

Use `n` (1–10). Each image is billed separately. Default output is 4K JPEG with automatic aspect ratio. Read `data[0].url` and `data[0].size`, checking each item for `error`. Set `response_format` to `url` or `b64_json`. SSE (`stream=true`) requires URL output. A timeout may still incur charges. Disable automatic retries.

Use an exact `size` from the 75 presets or combine `area` (1K, 2K, 4K) with `aspect_ratio` (auto or a supported ratio). At 2K, 16:9 gives 2752×1536. Unsupported sizes return 400 before submission. JPEG quality is fixed at 95. Omit `output_compression` for lossless WebP. PNG ignores valid quality values.

Use `POST /v1/h3_image_context_ir` with `model` and `prompt` for text-only enhancement. To reuse `revised_prompt`, set `disable_prompt_enhanced=true` with an explicit size or ratio.

`POST /v1/images/generations`

```bash
curl --max-time 620 https://phosor.ai/v1/images/generations \
  -H "Authorization: Bearer $PHOSOR_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"model":"MiniMax-H3-Image","prompt":"An orange cat on a windowsill","size":"2752x1536","n":1,"response_format":"url"}'
```

## New API Hailuo

Use the native Hailuo route in New API v1.0.0-rc.52. Submission, polling and download were verified for 4-second 768P text-to-video at 1:1. Other adapters and formats may differ.

1. **Administrator** — Create a Hailuo task channel. Set the plugin to `hailuo`, upstream type to `vendor`, Base URL to `https://phosor.ai` and model to `MiniMax-H3`. Keep the Phosor key in the channel. Do not append a path or select `new_api`, which adds `/hailuo`. Enable the model for the client's group and configure pricing and quota.
2. **Client** — In the submission example above, replace the three lines starting with `: "${PHOSOR_API_KEY:?Set PHOSOR_API_KEY}"` through `auth=` with the block below. Set `NEW_API_ORIGIN` to your trusted New API HTTPS origin without a path or trailing slash. Use a New API token. Keep the same JSON and default response format.
3. **Result** — Send `POST /v2/video_generation` and `GET /v2/query/video_generation/{task_id}` to the same New API instance. Poll with the ID returned by that instance. Read `task.content.url` on success and download without a token. Never reuse this ID on the direct API.

For 480P, the standard converter rejects this model's setting and the native route may estimate charges at the 2K rate. Check New API pricing and final charges separately. Use direct Phosor access if needed.

```bash
: "${NEW_API_ORIGIN:?Set NEW_API_ORIGIN}"
: "${NEW_API_TOKEN:?Set NEW_API_TOKEN}"
base="$NEW_API_ORIGIN/v2"
auth="Authorization: Bearer $NEW_API_TOKEN"
```
