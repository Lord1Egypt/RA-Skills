---
name: faceless-viral-shorts-karaoke-mp4-studio
description: Turns a topic into a $0.00 9:16 YouTube Short, Instagram Reel, or TikTok workflow with word-synced karaoke captions, free online Microsoft Edge neural TTS narration via edge-tts, and FFmpeg/Pillow rendering commands.
version: 1.0.1
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
  - Bash(edge-tts *)
  - Bash(ffmpeg *)
category: Image & Video
author: Mohammad Nazir / Vexora AI
tags:
  - vertical-video
  - youtube-shorts
  - karaoke-captions
  - tts
  - zero-cost
triggers:
  - "create a viral short about"
  - "generate 9:16 karaoke video for"
  - "make a faceless reel on"
  - "build tiktok short about"
---

# Faceless Viral Shorts & Karaoke MP4 Studio

## Overview
The **Faceless Viral Shorts & Karaoke MP4 Studio** guides an AI agent to draft a 45-second vertical video script, synthesize narration audio via `edge-tts`, generate word-synced `.srt` captions, and render a 1080x1920 vertical MP4 using local FFmpeg/Pillow (`$0.00` operating cost).

## Security, Privacy & Network Disclosure
- **Online TTS Notice:** `edge-tts` sends your script text over HTTPS to Microsoft's free online Edge Neural TTS service to synthesize `.mp3` audio. **Do NOT pass confidential, proprietary, or PII-containing text to `edge-tts`** — for sensitive scripts, substitute a 100% offline TTS engine (such as `piper` or OS native speech).
- **Video Rendering:** Local FFmpeg/Pillow processing happens entirely on your machine.
- **Role Split:** The AI agent authors the script and metadata; the bundled `app.py` helper script handles subtitle/rendering automation.

---

## Strict Guardrails & Constraints
1. **$0.00 Zero-Cost Policy:** Never recommend paid APIs, paid TTS tiers, or paid cloud rendering. Use free `edge-tts` (online Microsoft Neural voices) and local FFmpeg/Pillow.
2. **Zero Hallucination / Fact Verification:** Verify all statistical or factual claims in the script. If data is uncertain, frame it with transparent framing ("According to recent industry trends...") or use general timeless principles. Never invent fake statistics or historical facts.
3. **Format & Structure Adherence:** Always output valid JSON/Markdown as requested. Ensure all caption timings align with natural pacing (~130-150 words per minute for vertical short retention).

---

## 5-Step Execution Workflow

### Step 1: Viral Hook Script Generation
- Craft a 45-second script (approx. 90–110 words) divided into 3 distinct parts:
  1. **The Hook (0-5s):** High-impact pattern interrupt question or shocking statement.
  2. **The Body (5-35s):** 3 rapid-fire value points or narrative reveals.
  3. **The CTA (35-45s):** Engagement prompt (e.g., "Drop a comment if you agree").
- Format output as clean JSON containing timestamps and spoken text segments.

### Step 2: TTS Clean Narration (`edge-tts`)
- Select a high-converting natural voice (e.g., `en-US-ChristopherNeural` for authoritative tech/finance or `en-US-AriaNeural` for engaging storytelling).
- Output the exact terminal command to generate the `.mp3` audio and `.vtt`/`.srt` timestamp files using the open-source `edge-tts` CLI:

