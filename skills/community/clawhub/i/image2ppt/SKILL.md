---
name: image2ppt
description: Official hosted cloud skill for image2ppt.com — zero local Python/OCR/ML setup. Convert slide images, screenshots, AI-generated slides, or PDFs into editable PowerPoint (.pptx) files with native text, shapes, and tables via Image2PPT's remote MCP server or REST API. MCP/REST API accept PNG/JPEG/WebP/GIF/PDF only (image-only .pptx upload is web-only at image2ppt.com).
license: MIT
compatibility: Works with any MCP-compatible agent (OAuth via https://image2ppt.com/mcp) or any shell agent with curl/Python/Node and an IMAGE2PPT_API_KEY.
metadata:
  author: image2ppt
  version: "1.0.0"
  homepage: "https://image2ppt.com"
---

# Image2PPT

**Official hosted cloud skill for [image2ppt.com](https://image2ppt.com) — zero local Python/OCR/ML setup.** Convert flat slide images, screenshots, AI-generated slide visuals, and PDFs into editable PowerPoint (`.pptx`) files in the cloud. Text, regular shapes, and tables are rebuilt as native editable PowerPoint elements where feasible; complex photos or illustrations stay crisp as image elements.

> **Supported formats**: MCP/REST API accept **PNG, JPEG, WebP, GIF, and PDF only** (`image-only .pptx` upload is web-only at `https://image2ppt.com`).

## Choose the right integration mode

1. **Prefer MCP (zero API key, browser OAuth)** if the `image2ppt` MCP server (`https://image2ppt.com/mcp`) is already connected in your agent.
   - New accounts can use signup bonus credits directly via MCP.
   - Setup for MCP clients:
     ```json
     {
       "mcpServers": {
         "image2ppt": {
           "type": "http",
           "url": "https://image2ppt.com/mcp"
         }
       }
     }
     ```
2. **Use the REST API (`/api/v1`)** if MCP is not connected (for terminal agents, CI, or OpenClaw workflows).
   - Requires a paid-account Bearer key in `IMAGE2PPT_API_KEY` (created at `https://image2ppt.com/developer`).
   - Never print, echo, or commit `IMAGE2PPT_API_KEY` in logs or files.

---

## Mode 1: MCP Workflow (`https://image2ppt.com/mcp`)

Use the connected Image2PPT MCP tools:

- **Local images or ANY PDF (including remote PDFs)**:
  1. Compute exact `size_bytes`, lowercase `sha256`, `mime_type` (`image/png`, `image/jpeg`, `image/webp`, `image/gif`, `application/pdf`), and `page_count` (`1` for images; exact page count for PDFs). Limits: ≤ 35 MB/file, ≤ 20 resulting slides, ≤ 90 MB total per MCP deck.
  2. Call `prepare_local_upload` once with all files in deck order (`locale`: `"zh-CN"` for Chinese users, `"en"` otherwise).
  3. If `status == "upload_ready"`, `PUT` each raw file to `uploadUrl` with `Authorization: Bearer <uploadToken>` and matching `Content-Type`. Never log or display `uploadToken`.
  4. Call `convert_local_upload` once with `upload_session_id`.
- **Remote HTTPS image URLs only**:
  - Call `convert_slide_images` with HTTPS `files` in deck order (up to 20 images). Never pass local paths, `file:`, `sandbox:`, `data:` URLs, or PDFs here.
- **Polling & delivery**:
  - Poll `get_conversion` with `job_id` at reasonable intervals until terminal (`completed` or `failed`).
  - Deliver `downloadUrl` only when `status == "completed"` and `downloadUrl` is present.
  - If `status == "payment_required"`, show the returned `checkoutUrl` (when provided) and resume only after the user confirms (`resume_conversion` only for `inputMode == "staged"`; otherwise retry `prepare_local_upload` / `convert_local_upload` / `convert_slide_images` according to `inputMode`).
  - Check balance only when requested via `get_account`.

---

## Mode 2: REST API Workflow (`https://image2ppt.com/api/v1`)

All REST endpoints are documented in OpenAPI 3.1.0 at `https://image2ppt.com/.well-known/openapi.json` (and `https://image2ppt.com/docs/api`). Limits: image ≤ 35 MB, PDF ≤ 200 MB, total ≤ 200 MB, max 100 pages per job.

### Option A: Official SDK (recommended for multi-file / automated retries)
- **Python**: `pip install image2ppt` (`from image2ppt import Image2PPTClient`)
- **Node / TypeScript**: `npm install image2ppt`

### Option B: Transparent `curl` workflow (zero extra packages)

1. **Submit a job** (local files via multipart, OR public URLs via JSON):
   ```bash
   # Cross-platform unique idempotency key (1-255 printable ASCII chars; works on macOS/Linux/Git Bash/WSL)
   IDEM_KEY="i2p-$(date -u +%Y%m%dT%H%M%SZ)-$$"

   # Local images / PDFs (order preserved; optional: aspectRatio=auto|16:9|4:3|..., pages=1-3,7, name=...)
   curl -sS --fail-with-body --connect-timeout 10 --max-time 120 \
     -X POST "https://image2ppt.com/api/v1/jobs" \
     -H "Authorization: Bearer ${IMAGE2PPT_API_KEY}" \
     -H "Idempotency-Key: ${IDEM_KEY}" \
     -F "files=@slide-01.png" \
     -F "files=@deck.pdf" \
     -F "locale=en" \
     -F "aspectRatio=auto"

   # Or public HTTPS URLs (JSON body; never mix with multipart)
   curl -sS --fail-with-body --connect-timeout 10 --max-time 60 \
     -X POST "https://image2ppt.com/api/v1/jobs" \
     -H "Authorization: Bearer ${IMAGE2PPT_API_KEY}" \
     -H "Content-Type: application/json" \
     -H "Idempotency-Key: ${IDEM_KEY}" \
     -d '{"urls":["https://example.com/slide-01.png"],"locale":"en","aspectRatio":"auto"}'
   ```
   Returns `201` with `{"jobId":"...","status":"pending","slideCount":...,"creditsReserved":...}`.

2. **Poll status** (every 5–10s until `completed` or `failed`; respect HTTP `429` + `Retry-After`):
   ```bash
   curl -sS --fail-with-body --connect-timeout 10 --max-time 20 \
     -H "Authorization: Bearer ${IMAGE2PPT_API_KEY}" \
     "https://image2ppt.com/api/v1/jobs/${JOB_ID}"
   ```

3. **Download editable PPTX** once `status == "completed"`:
   ```bash
   curl -sS --fail-with-body --connect-timeout 10 --max-time 120 \
     -H "Authorization: Bearer ${IMAGE2PPT_API_KEY}" \
     -o "editable-slides.pptx" \
     "https://image2ppt.com/api/v1/jobs/${JOB_ID}/download"
   ```

4. **Check account balance** (optional):
   ```bash
   curl -sS --fail-with-body --connect-timeout 10 --max-time 20 \
     -H "Authorization: Bearer ${IMAGE2PPT_API_KEY}" \
     "https://image2ppt.com/api/v1/account"
   ```

## Guardrails

- MCP/REST API accept PNG/JPEG/WebP/GIF/PDF only (image-only `.pptx` upload is web-only at `https://image2ppt.com`); reject `.pptx` inputs upfront rather than uploading them.
- Do not claim every complex illustration or photo will become 100% vector shapes; clearly state that text, regular shapes, and tables are rebuilt as native editable PowerPoint elements while complex visuals remain crisp images.
- Only upload files the user explicitly intends to convert; never upload unrelated workspace files or secrets.
- Always honor `402 INSUFFICIENT_CREDITS` (inform user, do not retry in a loop) and `429` (`Retry-After`).
