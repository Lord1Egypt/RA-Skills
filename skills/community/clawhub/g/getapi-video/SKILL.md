---
name: getapi-video
description: Compare GetAPI video models, estimate duration USD cost, submit async AI video jobs (Seedance, Kling, Wan, MiniMax H3), poll MP4 output, and audit receipts.
license: MIT
metadata:
  author: getapi-pro
  version: "1.0.0"
  homepage: https://getapi.pro/skills/getapi-video
---

# GetAPI Async AI Video Generation

Create and retrieve async AI videos via `getapi-mcp-server` with live catalog selection, pre-flight USD estimation, non-blocking task submission so clients never time out, MP4 download, and receipt auditing.

## When to Use

- The user wants to generate text-to-video or image-to-video clips using GetAPI models (such as `bytedance/seedance-2.6`, `bytedance/seedance-2.6-flash`, `kuaishou/kling-4.5-preview`, `alibaba/wan-3.0-prime`, or `minimax/minimax-h3`).
- The user wants to check the status of an existing async video job, download the finished MP4, or audit its settled USD charge.
- Do not trigger for still image generation (use `getapi-image`), pure non-video pricing lookups (use `getapi-pricing`), or video-only analysis tasks that do not call GetAPI.
- If the user only asks for a storyboard, shot list, or prompt draft, write it directly without calling generation tools.

## Prerequisites

- MCP server `getapi-mcp-server` configured via `npx -y getapi-mcp-server`.
- **Keyless steps**: `getapi_list_models` and `getapi_compare_pricing` work without an API key.
- **Billable steps**: `getapi_generate_video`, `getapi_get_video_status`, and `getapi_get_generation_receipt` require `GETAPI_API_KEY` set in the MCP server environment (`https://getapi.pro/keys`). Never ask the user to paste an API key into chat, logs, or tool arguments.
- For image-to-video, pass only a local opening-frame file path or public HTTPS URL explicitly authorized by the user.

## Workflow

1. **List available video models** with `getapi_list_models({ kind: "video", limit: 50 })`. Keep exact model IDs with provider prefixes. If the user did not specify a model, suggest up to three options from the live catalog and ask them to pick.
2. **Estimate cost before submitting** with `getapi_compare_pricing({ model_ids: [selected_model], usage: { seconds: duration } })`. Report the model, resolution, duration, ratio, opening frame (if any), exact live USD rate, and estimated cost. Note that resolution tiers and audio settings can change the final settled charge.
3. **Wait for explicit user confirmation** before calling `getapi_generate_video`. Stop after step 2 if the user only asked for a quote or storyboard.
4. **Submit non-blocking by default** (`wait_for_completion: false`) so MCP clients do not hit request timeouts:
   - `model`: exact live video model ID
   - `prompt`: non-empty motion, subject, camera, and audio prompt
   - `resolution`: optional string matching the model (for example `"480p"`, `"720p"`, `"1080p"`, `"1080P"`, `"768P"`, or `"2K"`)
   - `duration`: integer seconds from `4` to `15` (default `5`)
   - `ratio`: optional aspect ratio string (for example `"16:9"` or `"9:16"`)
   - `first_frame_image_path` or `first_frame_image_url`: optional opening frame for image-to-video
   - `wait_for_completion`: keep `false` unless the user explicitly wants blocking polling within `timeout_seconds` (`10` to `900`)
5. **Save and report the task handle immediately**. Tell the user both `engine` (`"seedance" | "dashscope" | "minimax"`) and `taskId`. Treat an accepted task as in progress, never as finished video.
6. **Poll and download the finished MP4** using `getapi_get_video_status`:
   - `engine`: exact `engine` returned in step 5
   - `task_id`: exact `taskId` returned in step 5
   - `output_path`: optional local `.mp4` path to save once status reaches terminal success
7. **Handle timeouts safely and audit billing**. If submission times out or returns an uncertain response, do not resubmit the job; ask the user to inspect their saved `taskId` or console history first. To verify settled USD billing for a `generation_id`, call `getapi_get_generation_receipt({ generation_id })`.

## Examples

### Non-blocking text-to-video submission

```text
User request: Generate a 5-second 1080p clip of morning fog rolling over coastal cliffs using bytedance/seedance-2.6. Quote first, then submit asynchronously.
Step 1: getapi_compare_pricing({ model_ids: ["bytedance/seedance-2.6"], usage: { seconds: 5 } })
Step 2: Share the live USD estimate and wait for user approval.
Step 3 (after approval): getapi_generate_video({
  model: "bytedance/seedance-2.6",
  prompt: "Slow aerial push-in as morning fog drifts across dark coastal cliffs above calm ocean waves, natural overcast light",
  resolution: "1080p",
  duration: 5,
  wait_for_completion: false
})
Expected output: engine and taskId returned immediately so the client does not time out.
```

### Image-to-video with opening frame

```text
User request: Animate ./assets/product-hero.png into a 5-second 16:9 shot using bytedance/seedance-2.6-flash.
Step 1: Quote with getapi_compare_pricing and confirm the local file path.
Step 2 (after approval): getapi_generate_video({
  model: "bytedance/seedance-2.6-flash",
  prompt: "Gentle camera orbit around the product while soft sunlight shifts across the surface, preserve product shape and label",
  resolution: "1080p",
  duration: 5,
  first_frame_image_path: "./assets/product-hero.png",
  wait_for_completion: false
})
```

### Poll status and save MP4

```text
User request: Check task vid_12345 on engine seedance and save to ./out/coast.mp4 when ready.
Tool call: getapi_get_video_status({
  engine: "seedance",
  task_id: "vid_12345",
  output_path: "./out/coast.mp4"
})
Expected output: Task status, videoUrl when complete, savedPath, and sizeBytes.
```

## Limitations

- Remote video files expire after 24 hours by default once finished; pass `output_path` and advise the user to back up finished MP4 files promptly.
- Never resubmit a video task after a timeout, disconnect, or ambiguous response; doing so can double-bill the user.
- Never claim a clip is finished until `getapi_get_video_status` reports terminal success and returns a verified `videoUrl` or `savedPath`. Never substitute still frames for video.
- In `getapi-mcp-server@0.2.1`, duration accepts integers from `4` to `15` seconds and opening frames support `first_frame_image_path` / `first_frame_image_url`.
- `getapi_list_models` and `getapi_compare_pricing` cover all live video flagships (including `kuaishou/kling-4.5-preview`). In `getapi-mcp-server@0.2.1`, `getapi_generate_video` routes directly through the `seedance`, `dashscope` (`wan-3.0*`, `happywan*`, `kling-4.0-omni`), and `minimax` engines.
- Never hardcode video prices from memory; always read live USD rates from `getapi_compare_pricing`.
