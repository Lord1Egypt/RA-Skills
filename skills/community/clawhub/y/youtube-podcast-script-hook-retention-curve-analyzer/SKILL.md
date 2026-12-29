---
name: youtube-podcast-script-hook-retention-curve-analyzer
description: Zero-dependency offline YouTube and podcast script, 30-second hook, pacing, and retention-curve analyzer. Audits video and audio scripts against 6 deterministic audience-retention rules (RET-001 to RET-006) catching weak intro filler, missing pattern interrupts, long monologue walls, missing open loops, filler/AI-slop density, and premature outro drop-off signals. Estimates spoken runtime, models retention curves, and exports Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# YouTube & Podcast Script, Hook & Retention Curve Analyzer

A production-grade, 100% offline, zero-dependency script doctor for YouTube creators, podcasters, scriptwriters, and AI content pipelines. Analyzes draft scripts before filming or voiceover generation—scoring your critical first 30 seconds, measuring pattern-interrupt cadence, catching filler/AI-slop bloat, and predicting your audience retention curve with zero external API keys.

## When to Use This Skill

- Before recording any YouTube long-form video, podcast episode, or explainer script to prevent first-30-second viewer drop-offs.
- To audit AI-drafted scripts for robotic filler (`"let's dive right in"`, `"delve into"`, `"in today's video"`) and flat monologue pacing.
- To estimate exact spoken runtime (`mm:ss` at configurable WPM) and verify pattern-interrupt density every 30–45 seconds.

## Audience Retention Rule Matrix (RET-001 to RET-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `RET-001` | First-30-Second Hook Strength | Critical | Generic intro filler (`"hey guys welcome back"`, `"like and subscribe"`, `"in today's video"`) or missing curiosity/stakes/question in the opening 75 words. |
| `RET-002` | Pattern Interrupt & Visual Cue Cadence | High | Fewer than 1 visual/audio reset (`[B-ROLL]`, `[CUT]`, `[GRAPHIC]`, `[SFX]`, or `##` chapter marker) per ~120 words. |
| `RET-003` | Monologue Wall-of-Text Risk | High | Average sentence length `> 24` words or uninterrupted paragraph `> 110` words without a pacing reset. |
| `RET-004` | Open Loops & Curiosity Bridges | Medium | Long scripts (`> 200` words) lacking forward-tease curiosity bridges (`"in a second"`, `"coming up"`, `"here's the twist"`, `"the real reason"`). |
| `RET-005` | Filler & AI-Slop Phrase Density | Medium | Repeated filler or robotic AI phrases (`"basically"`, `"actually"`, `"delve into"`, `"game-changer"`, `"let's dive right in"`). |
| `RET-006` | Outro Drop-Off Signal & CTA Bridge | Medium | Premature sign-off phrases (`"that's it for today"`, `"thanks for watching"`) that trigger early viewer exit, or missing next-video CTA bridge. |

## CLI Usage

### 1. Scaffold a High-Retention Demo Script
```bash
python3 app.py init-demo --out ./script_audit/demo_script.md
```

### 2. Analyze a YouTube or Podcast Script (0-100 Retention Score)
```bash
python3 app.py analyze \
  --script ./script_audit/demo_script.md \
  --wpm 150 \
  --out ./script_audit/report.json \
  --md ./script_audit/report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Execution:** Unreleased scripts and creator content stay strictly on your machine—zero network calls, zero LLM API keys, and zero telemetry.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
