---
name: ai-auto-cropper
description: Detect separate photos in a flatbed album scan, trim white or dark scanner borders, and list print or social crop presets via AI Auto Cropper MCP.
---

# AI Auto Cropper

Use the zero-auth remote MCP server at `https://aiautocropper.com/mcp` to detect separate prints on flatbed album scans, trim scanner margins around single photos, and inspect supported cropping presets. Personal and commercial use are 100% free with no login required.

## Live Browser Workspaces

- [auto cropper](https://aiautocropper.com/) — Local browser workspace for automatic photo cropping and subject framing without uploading files.
- [split multiple photos from a scan](https://aiautocropper.com/split-multiple-photos-from-scan) — Split multi-photo flatbed scans into separate image files locally.
- [crop PDF images online](https://aiautocropper.com/crop-pdf-images) — Extract and crop scanned images from multi-page PDF files in the browser.

## Choose a Tool

- Call `detect_scanned_photos` when the user provides a PNG or JPEG flatbed scan (up to 10 MB, as an attached file or public HTTPS `image_url`) containing more than one photo.
- Call `trim_photo_borders` when the user wants white or dark scanner margins trimmed around one print. Optional `aspect_ratio`: `auto` (default), `1:1`, `4:3`, `3:2`, `4:5`, or `16:9`.
- Call `list_crop_presets` when the user only wants supported split/trim modes, print and social aspect ratios, and automatic cropping limits.

## Presentation Rules

- Ask for a PNG or JPEG scan (<= 10 MB) or a public HTTPS link before calling detection or border-trim tools. Never invent crop coordinates from text alone.
- Lead with the original pixel size and how many crop boxes were found.
- For each detected box, report `id`, `x`, `y`, `width`, `height`, `angle`, and `aspect_ratio`.
- For border trimming, report the before size, after size, and share of the scan removed as border.
- Include the returned `workspace_url` so the user can fine-tune edges or export locally in the browser.

## Honest Limits

- Sideways and upside-down scans are not rotated automatically.
- Complex overlaps between prints are not guaranteed to be detected completely.
- Four-point perspective correction and manual edge adjustments stay in the web workspace.
- Never claim paid plans, subscriptions, or checkout flows exist; the tool is free for personal and commercial use.
