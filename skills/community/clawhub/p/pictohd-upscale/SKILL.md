---
name: pictohd
description: Upscale images 2x, 4x, or 8x (up to 64 MP) with automatic halo-free transparent PNG alpha preservation, rebuild blurry faces, or restore old photos via PicToHD Remote MCP and REST API.
---

# PicToHD Image Upscaler & Photo Restoration Skill

Use PicToHD (`https://pictohd.com`) to upscale low-resolution images, transparent PNG graphics, UI assets, product cutouts, or restore damaged/blurry photos via Remote MCP or REST.

## Setup

1. Create an API key (`pic_live_...`) at `https://pictohd.com/app/api-keys`.
2. Add a one-time credit pack at `https://pictohd.com/pricing?via=mcp` ($5.99/150 credits up to $49.99/3,000 credits; no subscription, credits never expire).
3. Connect Remote MCP (`mcp.json`) or set `PICTOHD_API_KEY` for the included curl helper (`scripts/upscale.sh`).

## Remote MCP Configuration

```json
{
  "mcpServers": {
    "pictohd": {
      "url": "https://pictohd.com/mcp?via=mcp",
      "headers": {
        "Authorization": "Bearer pic_live_YOUR_API_KEY"
      }
    }
  }
}
```

## Tools & Credit Costs

| Tool / Operation | Credits | Notes |
| --- | --- | --- |
| `get_account` | 0 | Verifies API key, returns live credit balance and `buy_url` |
| `upscale_image` (`scale`: `2`, `4`, `8`) | 1 per started 4 MP output (min 1) | Up to 64 MP; raw transparent PNGs preserve alpha automatically with zero white/black halos |
| `restore_photo` (`mode: "face_enhance"`) | 20 / image | ~4 MP HD blurry face reconstruction |
| `restore_photo` (`mode: "restore_photo"`) | 25 / image | ~4 MP HD scratch/fade restoration (automatically colorizes faded/B&W photos) |
| `get_job` | 0 | Poll status for pending `job_id` and get fresh signed PNG `download_url` |

Failed jobs refund credits automatically.

## CLI Fallback (Zero Dependencies)

```bash
export PICTOHD_API_KEY="pic_live_YOUR_API_KEY"
./scripts/upscale.sh ./logo-transparent.png 4 ./logo-4x.png
```

## Agent Rules

- Call `get_account` when unsure whether an API key is configured or has enough credits.
- Never attempt to purchase credits automatically. If a tool returns `api_key_required` or `insufficient_credits`, present `keys_url` or `buy_url` directly to the user.
- For large images (>8 MB local files), prefer `POST https://pictohd.com/api/v1/upscale` with `multipart/form-data` or a public HTTPS `image_url` instead of inline `image_base64`.
