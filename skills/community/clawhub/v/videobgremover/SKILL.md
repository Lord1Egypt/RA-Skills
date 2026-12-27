---
name: videobgremover
description: Plan AI video background removal, free browser-local green screen keying, transparent WebM/PNG alpha workflows, and AI video privacy blur (faces, license plates, screens, backgrounds) using VideoBGRemover's remote MCP server.
---

# VideoBGRemover Skill

Use this skill whenever a user needs to remove or replace a video background without a green screen, key out a green/blue screen locally in the browser for free, verify transparent WebM/MOV alpha channels, or blur faces, license plates, screens, and backgrounds in short clips (up to 200 MB and 60 seconds).

## Core Web Tools

- [video background remover](https://videobgremover.pro/) — Cloud AI automatic & text-prompt video cutout, 3-second preview first, 7-day 0-credit background swaps, no monthly subscription.
- [green screen remover](https://videobgremover.pro/green-screen-video) — 100% free browser-local WebGL2 chroma keyer (0 uploads, 0 login, exports Transparent WebM, Lossless MOV, PNG ZIP).
- [blur video online](https://videobgremover.pro/blur-video) — AI privacy blur for faces, license plates, screens, backgrounds, and custom objects with 0-target automatic credit refund.

## Remote MCP Endpoint

- **Streamable HTTP URL**: `https://videobgremover.pro/mcp` (zero authentication, read-only planning & diagnostic tools)
- **Tools**:
  1. `estimate_video_credits(duration_seconds, mode, file_size_mb?, has_green_or_blue_screen?)`
  2. `diagnose_transparent_video_workflow(target_platform, input_format?, has_green_or_blue_screen?)`
  3. `plan_video_privacy_redaction(scenario, targets?, duration_seconds?)`

## Capability Boundaries

- Cloud AI accepts MP4, MOV, and WebM up to **200 MB** and **60 seconds** (up to 4K input auto-normalized to 1080p 30fps SDR).
- Cloud exports: **Transparent WebM (VP9 alpha + audio)**, **Composed H.264 MP4 (+ audio)**, and **Transparent PNG Sequence ZIP**.
- Browser-local green/blue screen chroma key supports desktop clips up to 100 MB / 30s / 720p (0 credits, 0 uploads) and adds **Lossless MOV** export.
- Browser-local alpha checker (`https://videobgremover.pro/test-transparent-video`) verifies real RGBA transparent pixels locally.
