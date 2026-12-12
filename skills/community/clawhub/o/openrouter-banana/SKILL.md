---
name: openrouter-banana
description: Generate and edit images via OpenRouter's unified Images API, defaulting to Google Nano Banana 3 (google/gemini-nano-banana-3) with configurable model override. Supports text-to-image, multi-reference editing (up to 14 images), 1K/2K/4K resolution, aspect ratios, and transparent PNG output.
metadata:
  openclaw:
    requires:
      env:
        - OPENROUTER_API_KEY
      bins:
        - python3
    optionalEnv:
      - OPENROUTER_KEY
      - OPENROUTER_IMAGE_MODEL
    network:
      allowedHosts:
        - openrouter.ai
      endpoints:
        - https://openrouter.ai/api/v1/images
        - https://openrouter.ai/api/v1/images/models
    filesystem:
      writeScope: output_images/
      overwriteByDefault: false
---

# OpenRouter Banana Image Generation & Editing

Generate new images or edit existing ones using OpenRouter's unified Images API (`POST https://openrouter.ai/api/v1/images`).

- **Default model:** `google/gemini-nano-banana-3` (Google Nano Banana 3)
- **Model flexibility:** Override at any time with `--model <provider/slug>` or `OPENROUTER_IMAGE_MODEL` (supports future Nano Banana releases and any image model exposed by OpenRouter)

## Privacy & Data Scope

- **External data transmission:** Text prompts, any `--input-image` reference files you attach, and generation parameters are transmitted over HTTPS to OpenRouter (`https://openrouter.ai/api/v1/images`) and routed to the upstream model provider (by default Google Vertex for `google/gemini-nano-banana-3`).
- **Sensitive data warning:** Do not submit confidential, proprietary, personal, or regulated text or images unless you explicitly approve sharing them with OpenRouter and the selected upstream provider under their retention and privacy terms.
- **Credential handling:** Authentication is read **only** from environment variables (`OPENROUTER_API_KEY`, with fallback to `OPENROUTER_KEY`). Never pass API keys in chat messages, prompts, or command-line flags.

## Permissions & Least-Privilege Scope

This skill is intentionally constrained to the minimum capabilities needed for image generation:

- **Executable script:** Only `scripts/generate_image.py` (invoked with `python3` or `uv run`; no subprocess execution or install hooks).
- **Environment variables:** Reads `OPENROUTER_API_KEY` (preferred), `OPENROUTER_KEY` (legacy fallback), and optional `OPENROUTER_IMAGE_MODEL`. Does not read `.env` files or credential files from disk.
- **Network access:** Only fixed HTTPS endpoints `https://openrouter.ai/api/v1/images` and `https://openrouter.ai/api/v1/images/models` with HTTP redirects disabled (`allow_redirects=False`) and inline `b64_json` responses (never downloads arbitrary external URLs).
- **Filesystem access:** Reads only the user-specified `--input-image` files; writes generated images **exclusively** inside `<skill_dir>/output_images/` (or an explicit safe relative `--subdir` inside `output_images/`). Path traversal, symlink targets, and accidental overwrites are blocked by default.

## Usage

Run `scripts/generate_image.py` using its absolute path (works with `uv run` or `python3` when `requests` and `Pillow` are installed):

**Generate a new image (default model `google/gemini-nano-banana-3`):**
```bash
uv run /path/to/this/skill/scripts/generate_image.py \
  --prompt "A serene Japanese garden with cherry blossoms at sunrise" \
  --resolution 1K \
  --aspect-ratio 16:9
```

**Edit an existing image (or combine up to 14 reference images):**
```bash
uv run /path/to/this/skill/scripts/generate_image.py \
  --prompt "Make the sky more dramatic with golden sunset clouds while preserving the subject" \
  --input-image "/path/to/photo.jpg" \
  --resolution 2K
```

**Multi-reference image editing:**
```bash
uv run /path/to/this/skill/scripts/generate_image.py \
  --prompt "Place the product from the first image onto the studio table from the second image" \
  --input-image "/path/to/product.png" \
  --input-image "/path/to/table.jpg" \
  --resolution 2K \
  --aspect-ratio 4:3
```

**Save into a relative subfolder inside `output_images/` with a custom plain filename:**
```bash
uv run /path/to/this/skill/scripts/generate_image.py \
  --prompt "Minimalist studio icon on a transparent background" \
  --subdir "icons" \
  --filename "2026-12-09-studio-icon.png" \
  --background transparent
```

**Switch models or inspect available OpenRouter image models:**
```bash
# Discover current Banana / Google image models on OpenRouter (no API key required)
uv run /path/to/this/skill/scripts/generate_image.py --list-models --filter banana

# Override model for a single run
uv run /path/to/this/skill/scripts/generate_image.py \
  --model "google/gemini-nano-banana-2.1" \
  --prompt "Isometric cozy coffee shop illustration" \
  --resolution 1K
```

## Output Location & Safety Rules

- **Fixed output root:** Every generated file is saved strictly inside `<skill_dir>/output_images/`.
- **Optional `--subdir`:** Accepts only safe relative directory names under `<skill_dir>/output_images/` (no absolute paths, drive letters, `..`, or symlinks).
- **Optional `--filename`:** Must be a plain filename without path separators. If omitted, the script generates `{yyyy-mm-dd-hh-mm-ss}-{prompt-slug}.{ext}` automatically.
- **No silent overwrites:** If the target file already exists inside `output_images/`, the script refuses to overwrite it unless `--overwrite` is explicitly passed.
- **Transparency preserved:** PNG and WebP outputs preserve native alpha channels (RGBA) from Nano Banana 3 rather than flattening onto a white background.
- **Output lines:** On success, the script prints both `Image saved: <absolute_path>` and `MEDIA: <absolute_path>`. Do not read the generated image back into context unless the user specifically asks to inspect it.

## Model Parameters (Nano Banana 3 & Compatible Models)

### Resolution (`--resolution`)
- `google/gemini-nano-banana-3` supports **`1K`**, **`2K`**, and **`4K`**.
- Text-to-image defaults to **`1K`**.
- Image editing automatically selects `1K`, `2K`, or `4K` from the first input image's longest edge when neither `--resolution` nor `--size` is specified.
- Map user intent to resolution tiers:
  - Draft / preview / unspecified → `1K`
  - Medium / balanced / 2048px → `2K`
  - Final / high-res / 4K / ultra → `4K`
- Other OpenRouter models may also accept `512`, `768`, `1.5K`, `2.5K`, `3.5K`, `8K`, or explicit pixel `--size WIDTHxHEIGHT` (do not combine `--size` with `--resolution` or `--aspect-ratio`).

### Aspect Ratio (`--aspect-ratio`)
`google/gemini-nano-banana-3` supports:
`1:1`, `1:4`, `1:8`, `2:3`, `3:2`, `3:4`, `4:1`, `4:3`, `4:5`, `5:4`, `8:1`, `9:16`, `16:9`, `21:9` (plus `auto`).

### Reference Images (`--input-image`)
- Repeat `--input-image` up to **14 times** for editing, style transfer, or multi-image composition.
- Local images are validated and encoded with their actual MIME type (`PNG`, `JPEG`, `WEBP`, `GIF`).

### Format & Background
- `--output-format`: `png` (default, alpha-capable), `jpeg`, or `webp`.
- `--background`: optional `auto`, `transparent`, or `opaque` (when requesting transparent assets, keep `--output-format png` or `webp`).
- `--seed`: optional integer seed for models that support deterministic generation.

## Default Workflow (Draft → Iterate → Final)

1. **Draft (`1K`):** Fast iteration while tuning composition and wording.
2. **Iterate:** Make targeted prompt edits and keep a new filename per run (or omit `--filename` for automatic timestamped names). When editing, keep the same `--input-image` across iterations.
3. **Final (`2K` or `4K`):** Render high-resolution output once the prompt is finalized.

## Filename Pattern

When supplying `--filename`, use `{yyyy-mm-dd-hh-mm-ss}-{short-slug}.png` (plain filename only):
- `"A serene Japanese garden"` → `2026-12-09-14-23-05-japanese-garden.png`
- `"sunset over mountains"` → `2026-12-09-15-30-12-sunset-mountains.png`
- Generic or untitled request → `2026-12-09-17-12-48-generated.png`

## Prompt Templates

- **Generation:** `"Create an image of: <subject>. Style: <style>. Composition: <camera/shot>. Lighting: <lighting>. Background: <background>. Color palette: <palette>. Avoid: <list>."`
- **Targeted editing:** `"Change ONLY: <single change>. Keep identical: subject, composition/crop, pose, lighting, color palette, background, text, and overall style. Do not add new objects."`

## Preflight & Common Failures

- **Preflight checks:**
  - Verify runtime: `command -v uv` or `command -v python3`
  - Verify env var is set (without printing its value): `test -n "$OPENROUTER_API_KEY" || test -n "$OPENROUTER_KEY"`
  - Verify reference files exist when editing: `test -f "/path/to/input.png"`
- **Common errors:**
  - `No OpenRouter API key found in environment` → export `OPENROUTER_API_KEY` in the shell/environment (do not paste keys into chat).
  - `Refusing to overwrite existing file` → omit `--filename`, pick a new name, or pass `--overwrite`.
  - `HTTP 402` (`openrouter_in_flight_budget` / `openrouter_credits`) or `HTTP 403` (`openrouter_key_limit`) → wait for transient budget release, top up credits, or check the key spending cap in OpenRouter.
