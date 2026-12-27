---
name: hooklab-youtube-retention
description: Audit YouTube, Reels, and TikTok scripts locally for 5-second hook punch, intro fluff, pacing, pattern interrupts, and CTA placement with a 0-100 Retention Score.
---

# HookLab — YouTube & Short-Form Video Retention Script Auditor

Fix the first 30 seconds before you hit record. HookLab runs a zero-dependency Python 3 retention analyzer (`scripts/yt_retention_audit.py`) locally on any `.txt` or `.md` video script to detect slow `"Hey guys, welcome back"` intros, weak hooks, bloated sentences, and missing pattern interrupts.

## When to Use This Skill
- Auditing YouTube long-form scripts, YouTube Shorts, Instagram Reels, or TikTok scripts before filming.
- Improving average view duration (AVD) and preventing 30-second viewer drop-off.
- Estimating exact spoken video runtime and adding visual B-roll/open-loop beats.

## Workflow
1. Run the deterministic script auditor on the script file:
   ```bash
   python scripts/yt_retention_audit.py <script.txt> --wpm 155
   ```
2. Review the **0–100 Retention Score**, `estimated_duration_sec`, `avg_sentence_words`, `pattern_interrupts_count`, and findings (`YT-001` through `YT-006`).
3. Deliver a Creator Edit Pack:
   - **3 High-Curiosity 5-Second Hook Rewrites** (zero greetings, immediate stakes).
   - **Pacing Trim:** Split sentences over 20 words into punchy spoken beats.
   - **Pattern-Interrupt Cues:** Insert `[B-ROLL]`, `[ZOOM]`, or open-loop transitions every 30–45 seconds plus a strong end-screen bridge.
