---
name: pixmind-video
description: "Generate videos from text or a reference image with Pixmind. Choose the model, duration, aspect ratio and resolution, then track the result."
metadata: {"openclaw":{"requires":{"env":["PIXMIND_API_KEY"],"bins":["node"]},"primaryEnv":"PIXMIND_API_KEY"}}
---

# Pixmind Video Generator

Use this for new clips or animating a still image. Editing an existing video requires a video editing workflow.

## Prepare the shot

1. Preserve the user's prompt, chosen model, reference image, framing, motion and output settings. Resolve missing details in one pass. Describe the action and camera motion over the requested duration.
2. Use the model catalog available to the host. On an external host, run the helper with --models to check current options. Check the chosen model's supported mode, aspect ratios, resolutions and durations. Avoid substituting a model after approval.
3. Summarize the final prompt, source image, model, duration, aspect ratio, resolution and estimated cost when available. Obtain approval before spending credits. If the host has already collected approval for that configuration, proceed once.

## Pixmind Builder

Use `pixmind_video_generate` with `prompt`, `model`, `duration`, `aspectRatio` and supported `resolution`. Use `generateType: "text2video"` for a text prompt. Set `image` to the reference image and `generateType: "img2video"` when animating a still. The native tool accepts an image URL, asset URI or local path. Respect selected model and output parameters.

Use the saved Pixmind provider credential. Do not request a key, read environment variables, or invoke the CLI when native tools are available. Pass the returned task ID to `pixmind_task_status` with `wait: true`. Return the actual video attachment or URL, cover when available, and task ID.

## External hosts

Use Node.js 22.13+ with PIXMIND_API_KEY in the host environment. Resolve {baseDir} to the installed skill directory. The local preview sends no request. Defaults are seedance-2.0-pro, 5 seconds and 1080p for that model. An explicit alternative model receives only requested resolution settings. For image input add --image with a public URL.

```sh
node "{baseDir}/video-generate.js" --prompt "A stationary camera watches clouds pass over a valley" --duration 5 --aspect-ratio 16:9
node "{baseDir}/video-generate.js" --prompt "A stationary camera watches clouds pass over a valley" --duration 5 --aspect-ratio 16:9 --yes
node "{baseDir}/task-status.js" --task-id 12345 --poll
```

Use the real numeric task ID. Polling defaults to 3-second intervals and a 30-minute deadline. A timeout, cancellation or failure never authorizes another submission. If the response is ambiguous check task history. For validation errors check the live catalog, for authentication errors update the host credential, and for insufficient credits stop.
