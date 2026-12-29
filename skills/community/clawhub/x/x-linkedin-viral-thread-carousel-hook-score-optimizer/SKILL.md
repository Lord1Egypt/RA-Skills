---
name: x-linkedin-viral-thread-carousel-hook-score-optimizer
description: Zero-dependency offline X (Twitter) thread, LinkedIn post, and PDF carousel hook-score optimizer and algorithm-reach auditor. Audits social drafts against 6 deterministic reach and readability rules (SOC-001 to SOC-006) catching weak above-the-fold hooks, reach-killing outbound links in main posts, 280-char overflows, hashtag spam, AI-cliché phrasing, and missing CTAs, plus mobile-ready LinkedIn carousel formatting with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# X & LinkedIn Viral Thread, Carousel & Hook-Score Optimizer

A production-grade, 100% offline, zero-dependency social growth editor for founders, creators, ghostwriters, and developer advocates. Audits X (Twitter) threads and LinkedIn posts before publishing—catching algorithm-suppressing outbound links, weak above-the-fold hooks, 280-character tweet overflows, hashtag spam, and robotic AI clichés (`SOC-001` to `SOC-006`)—and formats punchy mobile-ready LinkedIn PDF carousels locally.

## When to Use This Skill

- Before publishing founder build-in-public threads on X or thought-leadership posts on LinkedIn.
- To verify your first 210 characters ("See More" fold) earn the click without corporate fluff (`"I'm thrilled to announce..."`).
- To turn technical notes or blog posts into crisp, mobile-readable 6–10 slide LinkedIn carousel outlines (`<= 35` words per slide).

## Social Algorithm & Hook Rule Matrix (SOC-001 to SOC-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `SOC-001` | Above-the-Fold Hook Strength (`210 chars`) | Critical | Corporate fluff (`"thrilled to announce"`, `"excited to share"`) or missing number/contrast/curiosity hook in the first 210 characters. |
| `SOC-002` | Reach-Killing Outbound Link in Main Post | High | External `http://` or `https://` URL inside Tweet 1 or LinkedIn main body (algorithms throttle outbound links; place in reply/comment). |
| `SOC-003` | Character Cap (`280` on X) & Line-Break Pacing | High | Any X thread item exceeding `280` characters or dense paragraphs exceeding `55` words without whitespace breaks. |
| `SOC-004` | Hashtag Spam Guard | Medium | More than `2` hashtags on X or more than `3` hashtags on LinkedIn. |
| `SOC-005` | Robotic AI-Cliché Filter | Medium | Overused AI buzzwords (`"delve"`, `"tapestry"`, `"in today's fast-paced world"`, `"game-changer"`, `"unleash"`). |
| `SOC-006` | Missing Engagement CTA | Medium | Final tweet or post closing lacks a clear bookmark, reply question, or follow CTA. |

## CLI Usage

### 1. Scaffold a High-Reach Demo Thread & Carousel Input
```bash
python3 app.py init-demo --out ./social_kit
```

### 2. Audit an X Thread or LinkedIn Post (0-100 Viral Hook Score)
```bash
python3 app.py audit-post \
  --input ./social_kit/thread.json \
  --out ./social_kit/report.json \
  --md ./social_kit/report.md
```

### 3. Format Mobile-Ready LinkedIn Carousel Slides
```bash
python3 app.py format-carousel --input ./social_kit/thread.json --out ./social_kit/carousel_slides.md
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Editing:** Never connects to X/LinkedIn APIs, never requests OAuth tokens, and keeps unpublished drafts strictly local.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
