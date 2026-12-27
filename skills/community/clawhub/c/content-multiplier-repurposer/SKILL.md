---
name: content-multiplier-repurposer
description: Turn one blog post, transcript, or launch brief into 5 platform-ready assets (X thread, LinkedIn post, 60s Shorts/Reels script, email newsletter, and SEO metadata) with deterministic readability, speaking-time, and AI-slop checks.
---

# ContentMultiplier — 1-to-5 Channel Repurposing Engine

Stop rewriting the same idea five times. **ContentMultiplier** measures your source content's exact readability, speaking duration, hook strength, and AI-slop cliches using a local zero-dependency Python engine, then transforms it into 5 publish-ready channel assets.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Repurpose a single blog post, YouTube transcript, podcast notes, or product launch into a **5-channel distribution pack**.
- Audit a draft for **Flesch readability**, **60-second Reels/Shorts pacing (145 wpm)**, **LinkedIn above-the-fold hook length (<= 210 chars)**, and **AI-slop cliches** (`"delve into"`, `"in today's fast-paced"`).

---

## Step 1: Analyze Source Content Deterministically

Always run the bundled zero-dependency Python analyzer first:

```bash
python scripts/content_metrics.py --file ./draft.md
```

Or for inline text:

```bash
python scripts/content_metrics.py --text "Paste source content here..."
```

Review `flesch_readability_score`, `hook_score`, `ai_slop_phrases_found`, and `channel_targets`.

---

## Step 2: Eliminate AI-Slop & Strengthen the Hook

- Remove every phrase flagged in `ai_slop_phrases_found`.
- Keep sentences short and human (target `12–18` words/sentence for social channels).
- Lead every platform variant with a concrete number, lesson, or contrarian hook.

---

## Step 3: Deliver the 5-Channel Publishing Pack

Output all 5 ready-to-publish assets strictly respecting each platform's limits:
1. **X (Twitter) Thread:** Numbered posts (`1/N` to `N/N`), **every post strictly under 270 characters**, ending with a crisp takeaway CTA.
2. **LinkedIn Post:** Punchy hook under **210 characters** above the fold, skimmable short lines, total under **3,000 characters**, 3–5 relevant hashtags.
3. **60-Second YouTube Shorts / Instagram Reels Script:** **130–155 spoken words** (~55–60s at 145 wpm) with `[0:00 Hook]`, `[0:08 Core Insight]`, `[0:45 Takeaway CTA]`.
4. **Email Newsletter Digest:** 3 high-open-rate **Subject Lines (<= 50 chars)**, Preview Text (`<= 90 chars`), and a scannable 2-minute body.
5. **SEO Metadata Pack:** Title Tag (`50–60 chars`), Meta Description (`140–160 chars`), and 5 target long-tail keywords.
