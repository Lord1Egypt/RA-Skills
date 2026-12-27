---
name: lumiying
description: Generate AI images and videos with LumiYing (Seedance 2.6, Kling 4.5 Preview, Wan 3.0, HappyWan, MAGI-2, Nano Banana 3, Seedream 5.5, GPT Image 2.6) via Remote MCP (OAuth 2.1) or REST API. Use when the user asks to generate images, videos, keyframes, storyboards, UI assets, or animate images using LumiYing.
---

# LumiYing AI Video & Image Generation Skill

Use [LumiYing](https://lumiying.com) ([LumiYing AI Video Generator](https://lumiying.com/tools/ai-video-generator) & [AI Image Generator](https://lumiying.com/tools/ai-image-generator)) to generate images and videos across 30+ leading models under one credit balance.

## Connection & Auth

Prefer the connected [LumiYing MCP](https://lumiying.com/mcp) remote server (`https://lumiying.com/api/mcp`, authenticated via **OAuth 2.1** with your LumiYing account — no API key required) whenever MCP tools are available. If MCP is not configured in the current environment, fall back to direct [LumiYing REST API](https://lumiying.com/api) calls against `https://lumiying.com/api/v1` using `$LUMIYING_API_KEY`:

- **MCP Setup Guide**: [LumiYing MCP](https://lumiying.com/mcp) — remote endpoint `https://lumiying.com/api/mcp` (OAuth 2.1 sign-in, no API key needed)
- **REST API Overview**: [LumiYing API](https://lumiying.com/api) — base URL `https://lumiying.com/api/v1` (`Authorization: Bearer $LUMIYING_API_KEY`)
- **Interactive Reference**: [API Docs](https://lumiying.com/api/docs) (OpenAPI 3.1)
- **Keys & Connections**: [Account Settings](https://lumiying.com/account?tab=api-keys)

> Note: Both MCP and the REST API are available on **Pro** and **Ultra** plans (as well as legacy paid accounts); Free and Lite accounts are not eligible. If a call returns `402 PAYMENT_REQUIRED`, direct the user to upgrade on [Pricing](https://lumiying.com/pricing).

## Recommended Workflow

1. **Inspect balance and exact model specs first** (especially before expensive 1080p/4K or long video renders):
   - MCP: call `get_balance` and `list_models` (`mode: "image"` or `"video"`).
   - REST: `GET /api/v1/credits` and `GET /api/v1/models`.
2. **Pick the right model for the job** (verify exact IDs/limits via `list_models`):
   - **Fast/photorealistic images & text rendering**: `nano-banana-3` (1k–8k, supports up to 14 reference images) or `seedream-5-5` (1k–2k).
   - **Transparent UI assets, GIFs, SVGs, or exact instruction following**: `gpt-image-2-6` (`background: "transparent"`, `outputFormat: "png" | "gif" | "svg"`).
   - **Stylized art & 4-up exploration**: `midjourney` (returns 4 images per call).
   - **Cinematic 1080p video / first-last frame (up to 45s)**: `kling-4-5-preview`.
   - **Multi-reference / audio-guided / editing / extension**: `seedance-2-6` (flagship 4K up to 30s, 50 refs), `seedance-2-6-flash` (fast/cost-effective 480p–1080p), `seedance-2-5`, `wan-3-0` / `wan-3-0-prime`, `happywan` (2–45s), or `magi-2` (fixed 1080p).
   - **Automatic video modes**: Omit mode flags for text-to-video, first/last frame (`startImageUrl`/`endImageUrl`), or multimodal references (`referenceImages`/`referenceVideos`/`referenceAudios`). Use `task` (`"edit"`, `"extend"`, or `"motion"`) together with `videoUrl` for source-video operations, and `enableAudio` for toggleable audio.
   - **Best quality pipeline for complex scenes**: Generate a clean keyframe with `nano-banana-3` or `gpt-image-2-6` first, inspect it, then pass its `outputUrl` (`https://cdn.lumiying.com/...`) as `startImageUrl` to `generate_video`.
3. **Upload local files before passing media URLs**:
   - All media inputs (`startImageUrl`, `endImageUrl`, `videoUrl`, `referenceImages`, `referenceVideos`, `referenceAudios`) MUST be hosted on `https://cdn.lumiying.com`.
   - Over MCP: call `create_upload_url` (passing required `contentType` and exact `sizeBytes`), `PUT` the exact bytes to the returned `uploadUrl`, then pass `publicUrl`.
   - Over REST API: run `npx -y github:lumiying/mcp upload <file>` or call `POST /api/v1/uploads`. Uploads require a positive credit balance and unreferenced uploads auto-expire after 7 days.
   - Outputs from previous LumiYing generations are already on `https://cdn.lumiying.com` and can be chained directly without re-uploading.
4. **Submit asynchronously and poll cleanly**:
   - Images: poll `get_generation` (`GET /api/v1/generations/{id}`) every **5 seconds**.
   - Videos: poll every **15–20 seconds** (video rendering takes 1–10+ minutes; never tight-loop!).
   - Stop once `status` is `"completed"` or `"failed"`, and return the final `items[].outputUrl` links to the user.

## Direct REST Fallback (`curl`)

```bash
# Check credits
curl -s https://lumiying.com/api/v1/credits \
  -H "Authorization: Bearer $LUMIYING_API_KEY"

# Submit generation
curl -s -X POST https://lumiying.com/api/v1/generations \
  -H "Authorization: Bearer $LUMIYING_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "nano-banana-3",
    "prompt": "Minimalist studio shot of a matte black espresso machine on warm travertine",
    "resolution": "2k",
    "aspectRatio": "16:9"
  }'

# Poll status
curl -s https://lumiying.com/api/v1/generations/<generation_id> \
  -H "Authorization: Bearer $LUMIYING_API_KEY"
```

## Guardrails

- Never print or commit `$LUMIYING_API_KEY`.
- Never fire parallel loops without confirming total credit cost with the user first (e.g., 30s 1080p video can cost hundreds of credits).
- Always respect `CONCURRENCY_LIMIT` and `RATE_LIMITED` responses by waiting before retrying.
