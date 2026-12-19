---
name: ark-media-payg
version: "1.0.0"
description: "Generate/edit images with Seedream and videos with Seedance through Volcengine Ark pay-as-you-go /api/v3; use for 火山/豆包 seedream 生图、seedance 生视频、图生视频."
metadata:
  author: xiaokai
  category: ai/media-generation
  runtime: Python 3.10+ (stdlib only), network access to ark.cn-beijing.volces.com
---

# Ark media generation (pay-as-you-go)

Use this skill for Seedream image generation/editing and Seedance video generation on the
**Ark direct pay-as-you-go** channel. It is intentionally independent of the discontinued
AgentPlan endpoint (`/api/plan/v3`) and of provider plugins.

## Requirements

- API key: `ARK_MODEL_API_KEY`. The script reads it from the environment, then falls back
  to `~/.openclaw/.env` (simple `KEY=VALUE` lines). Never print or persist the key.
- Python 3.10+, standard library only.
- Endpoint: `https://ark.cn-beijing.volces.com/api/v3` (do **not** substitute `/api/plan/v3`).
- `~/.openclaw/.env` fallback is an OpenClaw convention; without OpenClaw, export
  `ARK_MODEL_API_KEY` directly.
- Billing is pay-as-you-go on the Ark account. Check model activation in the Ark console if
  the API returns `ModelNotOpen`.

## Model defaults and discovery

- Image default: `doubao-seedream-5-5-261028`; video default:
  `doubao-seedance-2-5-flash-261115`. These are dated snapshots verified working
  on 2026-12-18 with an activated Ark account.
- Volcengine retires dated model IDs over time and requires per-model activation
  in the Ark console (`ModelNotOpen` means activate, not a bad key). If a call
  returns `NotFound`/retired, run the discovery command below, pick the current
  snapshot, and pass `--model <id>` (update the script default only after a
  smoke test).

Dated model IDs can be retired by Ark. If a model returns `NotFound`/retired, list current
IDs with the command in “Discover models” below and update the default in the script only
after a smoke test.

## Commands

Run from any directory:

```bash
python3 <skill-dir>/scripts/ark_media.py image "画面描述"
python3 <skill-dir>/scripts/ark_media.py image "把背景换成雪地" --image /path/input.png
python3 <skill-dir>/scripts/ark_media.py video "一只猫在草地上走" --duration 5 --ratio 16:9
python3 <skill-dir>/scripts/ark_media.py video "镜头缓缓推进" --image /path/first-frame.png
python3 <skill-dir>/scripts/ark_media.py status cgt-xxxxxxxx
```

Useful options:

- `--model <id>` overrides the default for one call.
- `--size 2K` for images (commonly `1K`, `1.5K`, `2K`; exact values depend on model).
- `--out <dir>` sets the download directory. Default: `$ARK_MEDIA_OUT` if set, otherwise
  `$TMPDIR/ark-media` (OpenClaw injects the calling agent's workspace scratch). Do not
  hardcode one agent's workspace in a shared skill. For cross-agent or gxh-compute handoff,
  pass an explicit shared staging directory such as `~/Hub/...` and clean it after the job.
- `--timeout 600` sets the video polling deadline in seconds.
- `--no-download` returns the provider URL instead of downloading (Ark media URLs are
  short-lived: image URLs commonly expire after 24 hours).

The command prints a JSON summary. When download succeeds, attach/send the file using the
printed `files` paths. **Always download before the URL expires.** For video, wait for
`succeeded`; do not report a submitted task as a completed video.

## Operational notes

- Video is asynchronous: submit → poll `contents/generations/tasks/<id>` → download
  `content.video_url`. Typical completion is 1–3 minutes; the script polls every 5 seconds.
- The video text carries Ark flags such as `--duration` and `--ratio` for compatibility with
  Seedance prompt conventions. Do not duplicate conflicting duration fields.
- Reference images for `--image` may be local files (uploaded as data URLs) or public HTTPS
  URLs. Local files are read and base64-encoded by the script.
- On API error, surface the HTTP status and Ark error code/message to the user; do not switch
  models or providers without consent. `ModelNotOpen` means activate that model in the Ark
  console first, not that the key is invalid.
- Keep generated media out of Git. The default output directory is the calling agent's
  OpenClaw workspace scratch (`.openclaw/tmp/ark-media`); clean up delivered files when no
  longer needed.

## Discover current model IDs

```bash
set -a; . ~/.openclaw/.env; set +a
curl -s https://ark.cn-beijing.volces.com/api/v3/models \
  -H "Authorization: Bearer $ARK_MODEL_API_KEY" \
  | python3 -c 'import sys,json; print("\n".join(sorted(m["id"] for m in json.load(sys.stdin)["data"] if "seedream" in m["id"] or "seedance" in m["id"]))'
```
