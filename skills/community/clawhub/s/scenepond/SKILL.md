---
name: scenepond
description: Generate AI videos (Seedance 2.5 voiced video, HappyWan 45s lip-sync long takes), 4K product & character images (Nano Banana 3, Seedream 5.5, GPT Image 2.6), and multi-shot storyboards via the official `scenepond` CLI. Use when the user asks to generate/edit videos or images, swap e-commerce product backgrounds, break scripts into storyboards, or call Scenepond models.
---

# Scenepond CLI (`scenepond`)

`scenepond` is the official agent-first CLI for https://open.scenepond.ai (75+ multimodal video, image, and language models behind one balance). Results are pure JSON on `stdout` while progress and status messages go to `stderr`, so piping to `jq` needs no extra flags.

**Prefer progressive retrieval over pre-trained model names.** Search live models with `models`, inspect exact allowed fields with `schema`, and preview requests with `--dry-run` before spending credits.

## 1. Check installation and authentication

Run via global `scenepond` (if installed with `npm i -g scenepond`) or zero-install `npx -y scenepond`:

```bash
npx -y scenepond auth status
```

- If `authenticated` is `false`:
  - Interactive workstation: run `npx -y scenepond auth login` (opens a 1-click end-to-end encrypted browser approval page at `https://open.scenepond.ai/cli/auth` and stores `0600` credentials locally; add `--no-browser` over SSH/containers).
  - Unattended / CI: set `SCENEPOND_API_KEY="sk-..."`.

## 2. Progressive discovery (`models` → `schema`)

Never guess model IDs or parameter names. Query the live catalog (free, no credentials needed):

```bash
npx -y scenepond models "seedance" --recommended
npx -y scenepond models --category image-edit --recommended
npx -y scenepond schema scenepond-js/seedance-2.5/image-to-video
```

### Studio default model cheat sheet
- **Voiced video (4–30s, best value)**: `scenepond-js/seedance-2.5/text-to-video` or `scenepond-js/seedance-2.5/image-to-video` (single first frame) or `scenepond-js/seedance-2.5/reference-to-video` (multi-character consistency).
- **First + last frame transition video**: `bytedance/seedance-2.5/image-to-video` (supports `--first-frame` + `--last-frame` + `Idempotency-Key` receipt recovery).
- **45-second lip-sync long take**: `alibaba/happywan-jh/image-to-video` or `alibaba/happywan-jh/text-to-video` (`--long-take` / `--duration 45`).
- **Character keyframe / text-to-image**: `bytedance/seedream/v5.5/text-to-image` (1K/2K) or `google/nano-banana-3/text-to-image` (1K/2K/4K).
- **100% geometry-preserving product scene swap**: `google/nano-banana-3/edit` (`--image ./sku.png --resolution 2K`).
- **Video style/subject restyle**: `bytedance/seedance-2.5/video-edit` (`--source-video https://...`).

## 3. Preview with `--dry-run`, then execute

`--dry-run` validates parameters against the live `/api/pricing` JSON Schema and prints the exact request body without calling paid endpoints or needing credentials:

```bash
# 1) Storyboard or e-commerce SKU visual director
npx -y scenepond director --preset comic_storyboard --shots 3 --aspect-ratio 9:16 \
  --prompt "霓虹雨夜天台，银发女主林晚举起发光怀表坚定回头"

# 2) Image generation or local product scene retouch (auto-uploads local files for free)
npx -y scenepond image --prompt "Place bottle on sunlit marble vanity, keep label 100% intact" \
  --image ./sku.png --resolution 2K --aspect-ratio 9:16 --dry-run
npx -y scenepond image --prompt "Place bottle on sunlit marble vanity, keep label 100% intact" \
  --image ./sku.png --resolution 2K --aspect-ratio 9:16 --out ./outputs

# 3) Voiced video generation (auto-downloads finished MP4 to --out)
npx -y scenepond video --prompt "Slow dolly-in, rain droplets and distant thunder" \
  --first-frame ./outputs/keyframe.png --duration 5 --aspect-ratio 9:16 --out ./outputs

# 4) Arbitrary live task model
npx -y scenepond run <model_id> --prompt "..." --params '{"seed":42}' --out ./outputs
```

## 4. Safety rule: NEVER double-submit `in_progress` tasks

Video renders can take 30–180 seconds. If a generation command returns `"status": "in_progress"` with a `"task_id"`:
- **NEVER** re-run `scenepond video`, `scenepond image`, or `scenepond run` — that creates a brand-new task and charges twice.
- **ALWAYS** poll with the free read-only `task` command until `"status": "succeeded"`:

```bash
npx -y scenepond task <task_id> --wait 90 --out ./outputs
```

Cloud artifacts expire after **14 days**; pass `--out <dir>` to archive MP4/PNG files locally.
