---
name: short-form-subtitle-pacing-b-roll-shotlist-generator
description: Zero-dependency offline YouTube Shorts, Instagram Reels, and TikTok subtitle (.srt), pacing audit, and B-Roll shotlist generator. Converts spoken scripts into mobile-safe 3-5 word SubRip (.srt) captions with exact millisecond timecodes, builds a scene-by-scene B-Roll and visual-cut shotlist, and audits scripts against 5 short-form pacing rules (SHRT-001 to SHRT-005) with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Short-Form Subtitle, Pacing & B-Roll Shotlist Generator

A production-grade, 100% offline, zero-dependency short-form video production toolkit for YouTube Shorts, Instagram Reels, and TikTok creators. Converts any spoken script into editor-ready SubRip (`captions.srt`) subtitles sized for vertical 9:16 screens, generates a timecoded B-Roll & visual-cut `shotlist.md` for CapCut/Premiere/DaVinci Resolve, and audits pacing against 5 short-form retention rules (`SHRT-001` to `SHRT-005`).

## When to Use This Skill

- Before editing a 30–60 second YouTube Short, Reel, or TikTok to generate perfectly timed mobile captions (`captions.srt`) and B-Roll cut cues.
- To verify your first 3 seconds pack a strong visual/verbal hook and your total spoken runtime stays under the 60-second Shorts ceiling.
- As part of an automated faceless-video or creator-studio pipeline with zero external API dependencies.

## Short-Form Pacing Rule Matrix (SHRT-001 to SHRT-005)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `SHRT-001` | First-3-Second Scroll-Stop Hook | Critical | Opening ~10 words contain slow greetings (`"hey guys"`, `"welcome back"`) or lack a bold number, question, or tension trigger. |
| `SHRT-002` | 60-Second Shorts Runtime Ceiling | High | Spoken runtime exceeds `60` seconds at target WPM (or is too brief at `< 12` seconds). |
| `SHRT-003` | Mobile-Safe Subtitle Width (`<= 28 chars`) | Medium | Subtitle chunks exceeding `28` characters per line (wraps awkwardly on vertical 9:16 mobile screens). |
| `SHRT-004` | Rapid Visual Cut Cadence (`<= 4.0s`) | High | Average shot duration exceeds `4.0` seconds without a B-Roll, zoom, or text-card reset. |
| `SHRT-005` | Loopable / Actionable Ending | Medium | Closing line lacks a strong CTA, question, or seamless loop cue. |

## CLI Usage

### 1. Scaffold a High-Energy 40-Second Demo Shorts Script
```bash
python3 app.py init-demo --out ./shorts_pack/script.txt
```

### 2. Generate `captions.srt`, `shotlist.md` & Pacing Audit
```bash
python3 app.py build-pack \
  --script ./shorts_pack/script.txt \
  --out-dir ./shorts_pack/output \
  --wpm 165
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Production:** Never uploads scripts or media metadata to external servers—zero network calls, zero API keys, and zero telemetry.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
